"""Abiotic Factor x Lovense: installs everything, then shows what's working, an intensity slider and a live meter.

Run with --selftest to check the logic without opening a window.
"""
import os, subprocess, sys, threading, tkinter as tk
from tkinter import ttk

import installer
import lovense_bridge as lb

URL = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "--selftest" else installer.DEFAULT_URL  # override for fake_lovense.py
GAME_EXE = "AbioticFactor-Win64-Shipping.exe"
OK, BAD, WAIT = ("✔", "#1a7f37"), ("✖", "#cf222e"), ("…", "#9a6700")
ROWS = [("game", "Abiotic Factor"), ("ue4ss", "UE4SS"), ("mod", "Lovense mod"), ("hook", "In game"), ("lovense", "Lovense")]


def hook_state(running, log):
    if not running:
        return WAIT, "Not running. Start Abiotic Factor from Steam."
    if "[LovenseDamage] hook failed" in log:
        return BAD, "Damage hook failed. A game update may have renamed it."
    if "[LovenseDamage] hooked ProcessDamage" in log:
        return OK, "Working: taking damage will vibrate."
    if "Starting Lua mod 'LovenseDamage'" in log:
        return WAIT, "Running. Load into a world to activate."
    return WAIT, "Waiting for the mod to load…"


def game_running():  # CSV output, because the table format cuts names at 25 characters
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {GAME_EXE}", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return GAME_EXE in out


class App:
    def __init__(self, root):
        self.root, self.win64 = root, None
        self.state = {"scale": 1.0, "level": 0, "hits": 0}
        self.status = {key: (WAIT, "Checking…") for key, _ in ROWS}
        self.stop = threading.Event()
        self.bridge, self.test_text = None, ""

        root.title("Abiotic Factor × Lovense")
        root.resizable(False, False)
        f = ttk.Frame(root, padding=16)
        f.grid()
        ttk.Label(f, text="Abiotic Factor × Lovense", font=("Segoe UI", 14, "bold")).grid(columnspan=4, sticky="w")

        self.icons, self.msgs = {}, {}
        for i, (key, name) in enumerate(ROWS, start=1):
            self.icons[key] = tk.Label(f, font=("Segoe UI", 12, "bold"), width=2)
            self.icons[key].grid(row=i, column=0, pady=2)
            ttk.Label(f, text=name, width=14).grid(row=i, column=1, sticky="w")
            self.msgs[key] = ttk.Label(f, wraplength=340)
            self.msgs[key].grid(row=i, column=2, columnspan=2, sticky="w")

        ttk.Separator(f).grid(row=10, columnspan=4, sticky="ew", pady=10)
        ttk.Label(f, text="Intensity").grid(row=11, column=1, sticky="w")
        self.pct = ttk.Label(f, text="100%")
        scale = ttk.Scale(f, from_=0, to=200, length=280, command=self.set_scale)
        scale.set(100)  # passing value= at creation is applied before to=, so it lands wrong
        scale.grid(row=11, column=2, sticky="w")
        self.pct.grid(row=11, column=3, sticky="w", padx=(8, 0))

        ttk.Label(f, text="Vibration now").grid(row=12, column=1, sticky="w", pady=6)
        self.meter = ttk.Progressbar(f, maximum=lb.MAX, length=280)
        self.meter.grid(row=12, column=2, sticky="w")
        self.level = ttk.Label(f, text=f"0/{lb.MAX}")
        self.level.grid(row=12, column=3, sticky="w", padx=(8, 0))

        self.hits = ttk.Label(f, text="Hits this session: 0")
        self.hits.grid(row=13, column=1, columnspan=2, sticky="w")
        self.test_msg = ttk.Label(f, wraplength=340)
        ttk.Button(f, text="Test vibration", command=self.test).grid(row=14, column=1, sticky="w", pady=(10, 0))
        self.test_msg.grid(row=14, column=2, sticky="w", pady=(10, 0))

        root.protocol("WM_DELETE_WINDOW", self.close)
        threading.Thread(target=self.setup, daemon=True).start()
        self.refresh()

    def set_scale(self, v):
        self.state["scale"] = float(v) / 100
        self.pct.config(text=f"{round(float(v))}%")

    def setup(self):
        steps = [("game", "Found", lambda: setattr(self, "win64", installer.find_win64())),
                 ("ue4ss", "", lambda: installer.install_ue4ss(self.win64).capitalize()),
                 ("mod", "Installed", lambda: installer.install_mod(self.win64))]
        for key, done, step in steps:
            self.status[key] = (WAIT, "Installing…" if key != "game" else "Looking in Steam…")
            try:
                self.status[key] = (OK, step() or done)
            except Exception as e:  # show the reason in the window instead of crashing
                self.status[key] = (BAD, str(e))
                return
        self.bridge = threading.Thread(target=lb.run, args=(URL, self.state, self.stop, lambda m: None), daemon=True)
        self.bridge.start()
        while not self.stop.wait(2):
            try:
                with open(os.path.join(self.win64, "ue4ss", "UE4SS.log"), encoding="utf-8", errors="replace") as log:
                    text = log.read()
            except OSError:
                text = ""
            self.status["hook"] = hook_state(game_running(), text)
            connected, msg = lb.check(URL)
            self.status["lovense"] = (OK if connected else BAD, msg)

    def test(self):
        def go():
            connected, msg = lb.check(URL)
            if not connected:
                self.test_text = msg
            elif lb.send(URL, max(1, min(lb.MAX, round(lb.MAX * self.state["scale"]))), sec=1):
                self.test_text = "Sent: you should feel a 1-second buzz."
            else:
                self.test_text = "Lovense Remote didn't accept the command."
        self.test_text = "Testing…"
        threading.Thread(target=go, daemon=True).start()

    def refresh(self):
        for key, ((icon, color), msg) in self.status.items():
            self.icons[key].config(text=icon, fg=color)
            self.msgs[key].config(text=msg)
        self.meter.config(value=self.state["level"])
        self.level.config(text=f"{self.state['level']}/{lb.MAX}")
        self.hits.config(text=f"Hits this session: {self.state['hits']}")
        self.test_msg.config(text=self.test_text)  # Tk widgets may only be touched from this thread
        self.root.after(200, self.refresh)

    def close(self):
        self.stop.set()
        if self.bridge:
            self.bridge.join(6)  # lets the bridge send its final "stop vibrating"
        self.root.destroy()


def selftest():
    installer.selftest()
    assert hook_state(False, "[LovenseDamage] hooked ProcessDamage")[0] == WAIT
    assert hook_state(True, "[LovenseDamage] hooked ProcessDamage")[0] == OK
    assert hook_state(True, "[LovenseDamage] hook failed: x")[0] == BAD
    assert "world" in hook_state(True, "Starting Lua mod 'LovenseDamage'")[1]


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # crisp text on scaled displays
        root = tk.Tk()
        App(root)
        root.mainloop()
