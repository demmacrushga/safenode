"""Sends invented readings. After 20 seconds, Room B starts to heat up."""
import json
import os
import random
import time
import urllib.request


def send(reading):
    req = urllib.request.Request("http://127.0.0.1:8000/reading", json.dumps(reading).encode(),
                                 {"Content-Type": "application/json",
                                  "X-SafeNode-Key": os.environ.get("SAFENODE_KEY", "")})
    urllib.request.urlopen(req, timeout=3).close()


for second in range(0, 60, 2):
    for zone in ("Floor 1 - Room A", "Floor 1 - Room B"):
        heating = zone.endswith("B") and second > 20
        temp = 29 + random.random() + ((second - 20) * 1.5 if heating else 0)
        send({"zone": zone, "temp_c": round(temp, 1),
              "temp_rise_c": round(max(0, temp - 30), 1) if heating else 0,
              "smoke_raw": random.randint(300, 450), "call_point": False})
    print("sent readings at", second, "s")
    time.sleep(2)
