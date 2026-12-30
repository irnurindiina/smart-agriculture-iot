"""End-to-end check of the running containers. Uses only the standard library.

Start with:  docker compose --profile sim up -d --build --wait
Then run:    python scripts/smoke_test.py
"""

import json
import sys
import time
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        BASE + path, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.load(response)


def wait_for(description, check, seconds=30):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if check():
                print("PASS", description)
                return
        except OSError:
            pass  # backend is still starting
        time.sleep(1)
    sys.exit(f"FAIL {description}")


def reports(field, value):
    return call("/api/latest")["reading"][field] == value


wait_for("backend is healthy", lambda: call("/api/health")["mqtt_connected"])
wait_for("sensor reading reaches the API", lambda: call("/api/latest")["online"])
call("/api/pump", {"mode": "ON"})
wait_for("pump ON command reaches the device", lambda: reports("pump", "ON"))
call("/api/pump", {"mode": "OFF"})
wait_for("pump OFF command reaches the device", lambda: reports("pump", "OFF"))
call("/api/pump", {"mode": "AUTO"})
wait_for("device returns to AUTO", lambda: reports("mode", "AUTO"))
