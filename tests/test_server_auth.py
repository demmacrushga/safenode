import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
import server  # noqa: E402


def post(port, key=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["X-SafeNode-Key"] = key
    body = json.dumps({"zone": "T", "temp_c": 30, "temp_rise_c": 0,
                       "smoke_raw": 300, "call_point": False}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/reading", body, headers)
    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code


class KeyTests(unittest.TestCase):
    def test_key_ok(self):
        self.assertTrue(server.key_ok(None, ""))          # no key required
        self.assertTrue(server.key_ok("abc", "abc"))
        self.assertFalse(server.key_ok("abd", "abc"))
        self.assertFalse(server.key_ok(None, "abc"))

    def test_network_needs_key(self):
        self.assertTrue(server.host_is_safe("127.0.0.1", ""))
        self.assertFalse(server.host_is_safe("0.0.0.0", ""))
        self.assertTrue(server.host_is_safe("0.0.0.0", "secret"))

    def test_server_rejects_wrong_key(self):
        server.API_KEY = "secret"
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            port = httpd.server_address[1]
            self.assertEqual(post(port), 401)
            self.assertEqual(post(port, "wrong"), 401)
            self.assertEqual(post(port, "secret"), 200)
        finally:
            httpd.shutdown()
            server.API_KEY = ""


if __name__ == "__main__":
    unittest.main()
