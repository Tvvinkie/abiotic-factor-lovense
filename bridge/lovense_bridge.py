"""Reads the hit counter written by the LovenseDamage mod and sets Lovense vibration.

Each hit adds STEP intensity (0-20); intensity fades by DECAY_PER_SEC.
Usage: python lovense_bridge.py http://<ip>:<port>/command   (IP/port from Lovense Remote > Game Mode)
       python lovense_bridge.py --selftest
"""
import json, os, sys, time, urllib.request

SIGNAL = os.path.join(os.environ.get("TEMP", "."), "af_lovense.txt")
STEP, DECAY_PER_SEC, MAX, TICK = 5, 2.0, 20, 0.1


def next_level(level, new_hits, dt):
    return min(MAX, max(0.0, level - DECAY_PER_SEC * dt) + new_hits * STEP)


def read_hits():
    try:
        with open(SIGNAL) as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return None


def send(url, level):
    body = json.dumps({"command": "Function", "action": f"Vibrate:{level}", "timeSec": 0, "apiVer": 1}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json", "X-platform": "AbioticFactor"})
    try:
        urllib.request.urlopen(req, timeout=2).read()
    except OSError as e:
        print(f"Lovense request failed: {e}")


def main(url):
    last_hits = read_hits() or 0  # ignore hits from before the bridge started
    level, sent = 0.0, None
    print(f"Watching {SIGNAL}, sending to {url}. Ctrl+C to stop.")
    try:
        while True:
            hits = read_hits()
            new = 0
            if hits is not None:
                new = max(0, hits - last_hits)  # counter resets to 0 when the game restarts
                last_hits = hits
            level = next_level(level, new, TICK)
            if round(level) != sent:
                sent = round(level)
                send(url, sent)
            time.sleep(TICK)
    except KeyboardInterrupt:
        send(url, 0)


def selftest():
    assert next_level(0, 1, 0.1) == STEP
    assert next_level(MAX, 3, 0) == MAX
    assert next_level(1, 0, 10) == 0
    assert next_level(10, 0, 1) == 10 - DECAY_PER_SEC
    print("ok")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    selftest() if sys.argv[1] == "--selftest" else main(sys.argv[1])
