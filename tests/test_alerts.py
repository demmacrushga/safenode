import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from alerts import Notifier  # noqa: E402


class AlertTests(unittest.TestCase):
    def make(self, token="t", chat="c"):
        sent = []
        n = Notifier(token, chat, sender=lambda t, c, text: sent.append(text))
        return n, sent

    def wait(self):
        time.sleep(0.1)

    def test_disabled_without_credentials(self):
        n, sent = self.make(token="", chat="")
        self.assertFalse(n.notify("Room A", "FIRE", "smoke"))
        self.wait()
        self.assertEqual(sent, [])

    def test_fire_sends_once_then_repeat_is_blocked(self):
        n, sent = self.make()
        self.assertTrue(n.notify("Room A", "FIRE", "smoke", 61.2, old_status="NORMAL"))
        self.assertFalse(n.notify("Room A", "FIRE", "smoke", 62.0, old_status="NORMAL"))
        self.wait()
        self.assertEqual(len(sent), 1)
        self.assertIn("Room A", sent[0])

    def test_no_alert_when_status_unchanged_or_normal(self):
        n, sent = self.make()
        self.assertFalse(n.notify("Room A", "FIRE", "x", old_status="FIRE"))
        self.assertFalse(n.notify("Room A", "NORMAL", "ok", old_status="FIRE"))
        self.assertFalse(n.notify("Room A", "OFFLINE", "none", old_status="NORMAL"))
        self.wait()
        self.assertEqual(sent, [])

    def test_different_zones_alert_separately(self):
        n, sent = self.make()
        self.assertTrue(n.notify("Room A", "FIRE", "x"))
        self.assertTrue(n.notify("Room B", "FIRE", "x"))

    def test_failing_sender_does_not_break_notify(self):
        def boom(*a):
            raise RuntimeError("network down")
        n = Notifier("t", "c", sender=boom)
        self.assertTrue(n.notify("Room A", "FIRE", "x"))  # thread dies quietly
        self.wait()


if __name__ == "__main__":
    unittest.main()
