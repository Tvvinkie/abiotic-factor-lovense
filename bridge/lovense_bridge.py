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


HINT = "Open Lovense Remote and turn on Game Mode; the bridge keeps retrying."
_failing = False


def post(url, payload):
    req = urllib.request.Request(url, json.dumps(payload).encode(),
                                 {"Content-Type": "application/json", "X-platform": "AbioticFactor"})
    # Windows takes ~2s to refuse a closed localhost port, so a short timeout hides the real error.
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)


def send(url, level):
    """Returns True if Lovense Remote accepted the command. Reports failures once, not every tick."""
    global _failing
    try:
        post(url, {"command": "Function", "action": f"Vibrate:{level}", "timeSec": 0, "apiVer": 1})
    except (OSError, ValueError) as e:
        if not _failing:
            print(f"Can't reach Lovense Remote ({e}). {HINT}")
        _failing = True
        return False
    if _failing:
        print("Lovense Remote reconnected.")
    _failing = False
    return True


def check(url):
    global _failing
    try:
        toys = post(url, {"command": "GetToys"}).get("data", {}).get("toys")
    except (OSError, ValueError) as e:
        print(f"Can't reach Lovense Remote ({e}). {HINT}")
        _failing = True
        return
    print("Lovense toy connected." if toys not in (None, "{}") else "Lovense Remote found, but no toy is connected.")


def main(url):
    last_hits = read_hits() or 0  # ignore hits from before the bridge started
    level, sent = 0.0, None
    print(f"Watching {SIGNAL}, sending to {url}. Ctrl+C to stop.")
    check(url)
    try:
        while True:
            hits = read_hits()
            new = 0
            if hits is not None:
                new = max(0, hits - last_hits)  # counter resets to 0 when the game restarts
                last_hits = hits
            level = next_level(level, new, TICK)
            if round(level) != sent and send(url, round(level)):  # retry next tick if it failed
                sent = round(level)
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
