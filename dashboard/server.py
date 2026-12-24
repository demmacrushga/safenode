"""Small local dashboard using only the Python standard library."""
import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from alerts import Notifier
from rules import evaluate

OFFLINE_AFTER_S = 10
PAGE = Path(__file__).with_name("index.html")
zones = {}
notifier = Notifier()  # Telegram alerts; off unless the two env vars are set
HOST = os.environ.get("SAFENODE_HOST", "127.0.0.1")
PORT = 8000
API_KEY = os.environ.get("SAFENODE_KEY", "")  # shared secret the node must send


def key_ok(provided, expected):
    """True when no key is required, or the node sent the right one."""
    return not expected or hmac.compare_digest(provided or "", expected)


def host_is_safe(host, key):
    """Only listen beyond this computer when a key is required."""
    return host in ("127.0.0.1", "localhost") or bool(key)


def update(data):
    zone = str(data["zone"])[:40]
    status, reason = evaluate(data.get("temp_c"), data.get("temp_rise_c", 0),
                              data.get("smoke_raw"), data.get("call_point", False))
    old = zones.get(zone)
    # A fire alarm stays on until the server is restarted.
    if old and old["status"] == "FIRE":
        status, reason = "FIRE", old["reason"]
    notifier.notify(zone, status, reason, data.get("temp_c"),
                    old["status"] if old else None)
    zones[zone] = {"status": status, "reason": reason, "temp_c": data.get("temp_c"),
                   "smoke_raw": data.get("smoke_raw"), "seen": time.time()}


def snapshot():
    result = {}
    for name, z in list(zones.items()):
        item = dict(z)
        if item["status"] != "FIRE" and time.time() - item["seen"] > OFFLINE_AFTER_S:
            item["status"], item["reason"] = "OFFLINE", "no recent readings"
        result[name] = item
    return result


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/state":
            self.reply(200, json.dumps(snapshot()).encode())
        else:
            self.reply(404, b"{}")

    def do_POST(self):
        if self.path != "/reading" or self.headers.get("Content-Type") != "application/json":
            return self.reply(404, b"{}")
        if not key_ok(self.headers.get("X-SafeNode-Key"), API_KEY):
            return self.reply(401, b"{}")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 4096:
                raise ValueError("bad size")
            update(json.loads(self.rfile.read(length)))
        except (ValueError, KeyError, TypeError):
            return self.reply(400, b"{}")
        self.reply(200, b"{}")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    if not host_is_safe(HOST, API_KEY):
        sys.exit("Refusing to listen on the network without a key. Set SAFENODE_KEY first.")
    print(f"Dashboard on http://{HOST}:{PORT} (Ctrl+C to stop)")
    if HOST not in ("127.0.0.1", "localhost"):
        print("Listening on the network: only use a trusted Wi-Fi network.")
    print("Telegram alerts:", "ON" if notifier.enabled else "off (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
