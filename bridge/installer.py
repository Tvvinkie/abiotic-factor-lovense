"""Installs UE4SS (Abiotic Factor build) + the LovenseDamage mod. Used by app.py; run directly for the self-test."""
import io, json, os, re, shutil, sys, urllib.request, winreg, zipfile

import lovense_bridge

DEFAULT_URL = "https://127-0-0-1.lovense.club:30010/command"
UE4SS_RELEASES = "https://api.github.com/repos/igromanru/AF-UE4SS/releases/latest"
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOD_SRC = os.path.join(HERE, "mods", "LovenseDamage")


def steam_libraries():
    steam = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"), "SteamPath")[0]
    with open(os.path.join(steam, "steamapps", "libraryfolders.vdf"), encoding="utf-8") as f:
        return [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', f.read())] or [steam]


def find_win64():
    for lib in steam_libraries():
        w = os.path.join(lib, "steamapps", "common", "AbioticFactor", "AbioticFactor", "Binaries", "Win64")
        if os.path.isfile(os.path.join(w, "AbioticFactor-Win64-Shipping.exe")):
            return w
    raise FileNotFoundError("Abiotic Factor not found in any Steam library. Install it from Steam first.")


def pick_asset(assets):
    return next(a["browser_download_url"] for a in assets
                if a["name"].endswith(".zip") and "abiotic" in a["name"].lower() and "debug" not in a["name"].lower())


def install_ue4ss(win64):
    if os.path.isfile(os.path.join(win64, "ue4ss", "UE4SS.dll")):
        return "already installed"
    with urllib.request.urlopen(UE4SS_RELEASES, timeout=30) as r:
        release = json.load(r)
    url = pick_asset(release["assets"])
    with urllib.request.urlopen(url, timeout=120) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(win64)
    return f"installed {release['tag_name']}"


def enable_in_mods_txt(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if re.search(r"^LovenseDamage\s*:", text, re.M):
        return text
    # Keybinds must stay last, so insert before it.
    return re.sub(r"^(; Built-in keybinds)", "LovenseDamage : 1\n\n\\1", text, count=1, flags=re.M) \
        if "; Built-in keybinds" in text else text.rstrip("\n") + "\nLovenseDamage : 1\n"


def install_mod(win64):
    mods = os.path.join(win64, "ue4ss", "Mods")
    shutil.copytree(MOD_SRC, os.path.join(mods, "LovenseDamage"), dirs_exist_ok=True)
    mods_txt = os.path.join(mods, "mods.txt")
    if os.path.isfile(mods_txt):
        text = enable_in_mods_txt(mods_txt)
        with open(mods_txt, "w", encoding="utf-8") as f:
            f.write(text)


def selftest():
    base = "A : 1\n\n; Built-in keybinds, do not move up!\nKeybinds : 1\n"
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "mods.txt")
        open(p, "w").write(base)
        out = enable_in_mods_txt(p)
        assert out.index("LovenseDamage : 1") < out.index("Keybinds : 1"), out
        open(p, "w").write(out)
        assert enable_in_mods_txt(p) == out  # idempotent
    assert pick_asset([{"name": "x_Debug.Symbols.zip", "browser_download_url": "d"},
                       {"name": "UE4SS_Abiotic_Factor.zip", "browser_download_url": "ok"}]) == "ok"
    lovense_bridge.selftest()


if __name__ == "__main__":
    selftest()
