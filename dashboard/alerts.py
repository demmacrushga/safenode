"""Telegram alerts for SafeNode (standard library only).

Alerts are an EXTRA notification. They never control, delay or silence the
alarm: the siren is driven by the node's fixed rules, and a failed or slow
Telegram message must never affect it.

Setup (once):
  1. In Telegram, message @BotFather, send /newbot, copy the bot token.
  2. Open a chat with your new bot (or add it to a group) and send any message.
  3. Visit https://api.telegram.org/bot<TOKEN>/getUpdates and copy "chat":{"id":...}
  4. Set the two values as environment variables (never put them in code or Git):
       export TELEGRAM_BOT_TOKEN="123456:ABC..."
       export TELEGRAM_CHAT_ID="123456789"
"""
import json
import os
import threading
import time
import urllib.request

REPEAT_AFTER_S = 600   # do not repeat the same alert for a zone within 10 minutes
TIMEOUT_S = 8
ALERT_STATUSES = ("FIRE", "FAULT")


def _post(token, chat_id, text):
    """Send one message. Returns True on success; never raises."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return resp.status == 200
    except Exception as exc:  # network down, bad token, Telegram outage...
        # Log the error type only: the exception text can contain the token URL.
        print(f"[alerts] Telegram send failed: {type(exc).__name__}")
        return False


class Notifier:
    def __init__(self, token=None, chat_id=None, sender=_post):
        self.token = token if token is not None else os.environ.get("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id if chat_id is not None else os.environ.get("TELEGRAM_CHAT_ID")
        self.sender = sender
        self.last_sent = {}          # (zone, status) -> time
        self.lock = threading.Lock()

    @property
    def enabled(self):
        return bool(self.token and self.chat_id)

    def should_send(self, zone, status, old_status, now=None):
        """True when a zone newly enters FIRE/FAULT and was not alerted recently."""
        if status not in ALERT_STATUSES or status == old_status:
            return False
        now = time.time() if now is None else now
        with self.lock:
            last = self.last_sent.get((zone, status))
            if last is not None and now - last < REPEAT_AFTER_S:
                return False
            self.last_sent[(zone, status)] = now
        return True

    def notify(self, zone, status, reason, temp_c=None, old_status=None):
        """Queue an alert in a background thread so the dashboard never waits."""
        if not self.enabled or not self.should_send(zone, status, old_status):
            return False
        head = "FIRE ALERT" if status == "FIRE" else "Sensor fault"
        lines = [f"SafeNode: {head}", f"Zone: {zone}", f"Reason: {reason}"]
        if temp_c is not None:
            lines.append(f"Temperature: {temp_c} C")
        lines.append(time.strftime("Time: %Y-%m-%d %H:%M:%S"))
        if status == "FIRE":
            lines.append("Go to the zone and call the fire service (192 / 112).")
        text = "\n".join(lines)
        threading.Thread(target=self.sender, args=(self.token, self.chat_id, text),
                         daemon=True).start()
        return True
