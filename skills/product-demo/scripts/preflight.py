#!/usr/bin/env python3
"""Say what this machine lacks to render, export and test the pages of product-demo. It installs nothing.

    python3 -B preflight.py              # the browser driver, its browser, the system libraries it needs, the encoder
    python3 -B preflight.py --libs DIR   # and whether the missing libraries sit in DIR (extracted by hand)

Checks, in order: Python; the package `playwright`; a Chromium it installed (the headless shell first); on Linux,
the shared libraries that browser needs, read with ldd, each missing one named with the Debian or Ubuntu package that
carries it; whether libraries are found only through LD_LIBRARY_PATH (which must then be exported for every run); a
real launch of the browser on a blank page with the network off; the encoder (ffmpeg, ffprobe), the encoders the
renderers use (H.264, VP9, GIF, AAC) and the two loudness filters of a film. Each line is ok or missing, with the exact command the operator runs.
Exit 0 when everything is there, 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

# The library a Chromium needs, and the Debian or Ubuntu package that holds it (names differ on other systems).
PACKAGES = {
    "libatk-1.0.so.0": "libatk1.0-0", "libatk-bridge-2.0.so.0": "libatk-bridge2.0-0", "libatspi.so.0": "libatspi2.0-0",
    "libXdamage.so.1": "libxdamage1", "libXcomposite.so.1": "libxcomposite1", "libXrandr.so.2": "libxrandr2", "libXfixes.so.3": "libxfixes3",
    "libXext.so.6": "libxext6", "libX11.so.6": "libx11-6", "libxcb.so.1": "libxcb1", "libxkbcommon.so.0": "libxkbcommon0",
    "libgbm.so.1": "libgbm1", "libdrm.so.2": "libdrm2", "libnss3.so": "libnss3", "libnssutil3.so": "libnss3", "libsmime3.so": "libnss3",
    "libnspr4.so": "libnspr4", "libasound.so.2": "libasound2", "libcups.so.2": "libcups2", "libdbus-1.so.3": "libdbus-1-3",
    "libpango-1.0.so.0": "libpango-1.0-0", "libcairo.so.2": "libcairo2", "libexpat.so.1": "libexpat1", "libglib-2.0.so.0": "libglib2.0-0",
    "libgobject-2.0.so.0": "libglib2.0-0", "libgio-2.0.so.0": "libglib2.0-0", "libudev.so.1": "libudev1", "libxshmfence.so.1": "libxshmfence1",
}
OK, NO = "ok      ", "missing "


def browsers_root() -> Path:
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env and env != "0":
        return Path(env)
    home = Path.home()
    return {"Darwin": home / "Library/Caches/ms-playwright", "Windows": home / "AppData/Local/ms-playwright"}.get(platform.system(), home / ".cache/ms-playwright")


def binaries(root: Path) -> list:
    found = []
    for pat in ("chromium_headless_shell-*/*/chrome-headless-shell", "chromium_headless_shell-*/*/headless_shell", "chromium-*/chrome-linux*/chrome",
                "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium", "chromium-*/chrome-win*/chrome.exe"):
        found += sorted(root.glob(pat))
    return found


def missing_libs(binary: Path, env: dict) -> list:
    try:
        r = subprocess.run(["ldd", str(binary)], capture_output=True, text=True, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return sorted({line.split("=>")[0].strip() for line in r.stdout.splitlines() if "not found" in line})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--libs", metavar="DIR", help="a folder of shared libraries extracted by hand, to test as LD_LIBRARY_PATH")
    a = ap.parse_args()
    bad = 0

    def say(good: bool, what: str, fix: str = "") -> None:
        nonlocal bad
        bad += 0 if good else 1
        print((OK if good else NO) + what + ("" if good or not fix else f"\n         fix: {fix}"))

    say(sys.version_info >= (3, 9), f"python {platform.python_version()}", "use Python 3.9 or later")
    try:
        import playwright  # noqa: F401
        have_pw = True
    except ImportError:
        have_pw = False
    say(have_pw, "the package playwright (the headless browser driver)", "pip install playwright   (then: python3 -m playwright install chromium)")
    root = browsers_root()
    bins = binaries(root) if have_pw else []
    say(bool(bins), f"a Chromium installed by playwright, under {root}", "python3 -m playwright install chromium")
    linux = platform.system() == "Linux" and shutil.which("ldd") is not None
    if bins and linux:
        here = dict(os.environ)
        if a.libs:
            here["LD_LIBRARY_PATH"] = os.pathsep.join(x for x in (str(Path(a.libs).expanduser().resolve()), here.get("LD_LIBRARY_PATH", "")) if x)
        bare = {k: x for k, x in here.items() if k != "LD_LIBRARY_PATH"}
        for b in bins[:1]:
            now, without = missing_libs(b, here), missing_libs(b, bare)
            only = [x for x in without if x not in now]
            if only:
                print(f"note    {len(only)} librar{'y is' if len(only) == 1 else 'ies are'} found only through LD_LIBRARY_PATH ({here.get('LD_LIBRARY_PATH')}): "
                      f"{', '.join(only)}.\n         Export it in every shell that renders, exports or tests:  export LD_LIBRARY_PATH={here.get('LD_LIBRARY_PATH')}")
            pk = sorted({PACKAGES.get(x, "?") for x in now})
            say(not now, f"the system libraries of {b.name}" + (f": {', '.join(now)} not found" if now else ""),
                (f"sudo apt-get install -y {' '.join(p for p in pk if p != '?')}   or: sudo python3 -m playwright install-deps chromium\n"
                 f"         without root: mkdir -p ~/pw-libs && cd ~/pw-libs && apt-get download {' '.join(p for p in pk if p != '?')} && for f in *.deb; do dpkg -x \"$f\" x; done\n"
                 f"                       then: export LD_LIBRARY_PATH=$(dirname $(find ~/pw-libs/x -name '{now[0]}' | head -1))   and run this again with --libs that folder") if now else "")
    if bins and have_pw:
        try:
            r = subprocess.run([sys.executable, "-c", "from playwright.sync_api import sync_playwright\n"
                                "with sync_playwright() as p:\n b = p.chromium.launch(); c = b.new_context(offline=True); g = c.new_page(); g.set_content('<p>ok</p>'); print(g.inner_text('p')); b.close()"],
                               capture_output=True, text=True, timeout=90, env=dict(os.environ, **({"LD_LIBRARY_PATH": os.pathsep.join(x for x in (str(Path(a.libs).expanduser().resolve()), os.environ.get("LD_LIBRARY_PATH", "")) if x)} if a.libs else {})))
            lines = [x.strip() for x in r.stderr.splitlines() if x.strip()]
            hit = [x for x in lines if any(k in x for k in ("shared object", "shared libraries", "missing dependencies", "Executable doesn't exist"))]
            fine, why = r.returncode == 0 and r.stdout.strip() == "ok", ((hit or lines or [""])[0])[:200]
        except subprocess.TimeoutExpired:
            fine, why = False, "the launch did not answer in 90 s"
        say(fine, "the browser starts headless, with the network off" + ("" if fine else f": {why}"), "fix the lines above, then run this again")
    ff, fp = shutil.which("ffmpeg"), shutil.which("ffprobe")
    say(bool(ff), "ffmpeg (the encoder of render_clip.py and render_film.py)", "install ffmpeg from the system's packages (apt-get install ffmpeg, brew install ffmpeg); without it render_clip.py leaves the frames and prints the commands, and render_film.py stops")
    say(bool(fp), "ffprobe (reads what was rendered)", "it comes with ffmpeg")
    if ff:
        try:
            enc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.TimeoutExpired):
            enc = ""
        for name, what in (("libx264", "H.264 for the MP4"), ("libvpx-vp9", "VP9 for the WebM, and for the all-intra ambient video of a film"), (" gif ", "GIF"), (" aac ", "AAC for the sound of a film")):
            say(name in enc, f"the encoder {name.strip()} ({what})", "an ffmpeg build with it (the system's full ffmpeg package)")
        try:
            flt = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.TimeoutExpired):
            flt = ""
        for name, what in ((" loudnorm ", "normalises the music of a film to -16 LUFS"), (" ebur128 ", "measures the loudness of what was rendered")):
            say(name in flt, f"the filter {name.strip()} ({what})", "an ffmpeg build with it (the system's full ffmpeg package)")
    print(f"\n{'everything is here' if not bad else f'{bad} thing(s) missing'}: nothing was installed by this script")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
