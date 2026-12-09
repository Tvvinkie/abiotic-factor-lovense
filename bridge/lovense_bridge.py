"""Reads the hit counter written by the LovenseDamage mod and sets Lovense vibration.

Each hit adds STEP intensity (0-20); intensity fades by DECAY_PER_SEC.
Usage: python lovense_bridge.py http://<ip>:<port>/command   (IP/port from Lovense Remote > Game Mode)
       python lovense_bridge.py --selftest
"""
import json, os, sys, threading, urllib.request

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


HINT = "Open Lovense Remote and turn on Game Mode."


def post(url, payload):
    req = urllib.request.Request(url, json.dumps(payload).encode(),
                                 {"Content-Type": "application/json", "X-platform": "AbioticFactor"})
    # Windows takes ~2s to refuse a closed localhost port, so a short timeout hides the real error.
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)


def send(url, level, sec=0):
    """Returns True if Lovense Remote accepted the command."""
    try:
        post(url, {"command": "Function", "action": f"Vibrate:{level}", "timeSec": sec, "apiVer": 1})
        return True
    except (OSError, ValueError):
        return False


def check(url):
    """Returns (toy_connected, message)."""
    try:
        toys = post(url, {"command": "GetToys"}).get("data", {}).get("toys")
    except (OSError, ValueError):
        return False, f"Can't reach Lovense Remote. {HINT}"
    if toys in (None, "{}"):
        return False, "Lovense Remote found, but no toy is connected."
    return True, "Lovense toy connected."


def run(url, state, stop, log=print):
    """Bridge loop. Reads state["scale"] (0-2); writes state["level"] (0-20) and state["hits"]."""
    last_hits = read_hits() or 0  # ignore hits from before the bridge started
    level, sent, failing = 0.0, None, False
    state.setdefault("hits", 0)
    while not stop.is_set():
        hits = read_hits()
        new = 0
        if hits is not None:
            new = max(0, hits - last_hits)  # counter resets to 0 when the game restarts
            last_hits = hits
        state["hits"] += new
        level = next_level(level, new, TICK)
        out = min(MAX, round(level * state.get("scale", 1.0)))  # the toy tops out at MAX
        state["level"] = out
        if out != sent:
            ok = send(url, out)
            if ok:
                sent = out  # on failure, retry next tick
            if ok == failing:  # log only when reachability changes
                log("Lovense Remote reconnected." if ok else f"Can't reach Lovense Remote. {HINT}")
                failing = not ok
        stop.wait(TICK)
    send(url, 0)


def main(url):
    print(f"Watching {SIGNAL}, sending to {url}. Ctrl+C to stop.")
    print(check(url)[1])
    stop = threading.Event()
    try:
        run(url, {}, stop)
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
