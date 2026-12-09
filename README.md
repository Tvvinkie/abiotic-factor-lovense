<img src="assets/icon.svg" width="64" height="64" alt="">

# ABIOTIC FACTOR MOD

Created in [T3 Code](https://t3.codes).

## Lovense damage link

Taking damage in game makes your Lovense toy vibrate. Each hit adds intensity, up to the maximum, and it fades about 2 levels per second.

**One-click install**

Download `AbioticLovense.exe` from the [Releases](../../releases) page and run it. It finds Abiotic Factor through Steam and installs UE4SS and the mod. The window then shows a checklist of what's working (game, UE4SS, mod, damage hook in game, Lovense toy), an intensity slider, a live vibration meter and a **Test vibration** button. Keep it open while you play. Run it again any time you want to play; it skips anything already installed.

No toy yet? Run `python bridge/fake_lovense.py`, then start the app with `AbioticLovense.exe http://127.0.0.1:20999/command`. The fake toy prints every command it receives.

Windows may show a SmartScreen warning because the exe isn't signed. Click **More info → Run anyway**.

**Manual setup**

1. Install the Abiotic Factor build of UE4SS ([AF-UE4SS](https://github.com/igromanru/AF-UE4SS/releases)); stock UE4SS v4 crashes this game at startup.
2. Copy `mods/LovenseDamage` into `AbioticFactor/Binaries/Win64/ue4ss/Mods/`.
3. In Lovense Remote, open **Discover → Game Mode**, turn it on, and note the IP and HTTP port.
4. Start the bridge (Python 3, no extra packages):
   - Lovense Remote on the same Windows PC: `python bridge/lovense_bridge.py https://127-0-0-1.lovense.club:30010/command`
   - Lovense Remote on a phone: `python bridge/lovense_bridge.py https://<ip-with-dashes>.lovense.club:30010/command` (e.g. `192-168-1-20`)
5. Start the game. The UE4SS console should print `[LovenseDamage] hooked ProcessDamage`.

To tune the feel, change `STEP` and `DECAY_PER_SEC` at the top of `bridge/lovense_bridge.py`. Ctrl+C stops the bridge and the toy.

If the console prints `hook failed`, a game update renamed the function. Find the new name in the UE4SS Live View and update `HOOK` in `main.lua`.

**Building the exe**

```
pip install pyinstaller
pyinstaller --onefile --windowed --name AbioticLovense --paths bridge --add-data "mods;mods" bridge/app.py
```
