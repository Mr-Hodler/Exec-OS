#!/usr/bin/env python3
"""Turn a page built by build_demo.py into files a marketing team can post.

    python3 -B render_clip.py product-clip-<slug>.html out-folder                        # a clip: MP4, WebM, GIF, poster
    python3 -B render_clip.py product-demo-<slug>.html out-folder --scenario <id>        # one scenario of a demonstration
    python3 -B render_clip.py product-proto-<slug>.html out-folder --flow <id> --variant <id>   # one walkthrough of one variant of a prototype
    python3 -B render_clip.py page.html out-folder --from 2 --to 9 --fps 30 --size 1080 --formats mp4,gif,poster
    python3 -B render_clip.py page.html out-folder --after footage.mp4                   # join a file of footage after the clip
    python3 -B render_clip.py page.html out-folder --register clips.json                 # and write the clip's row in the register

It opens the page in a headless browser with the network off, hides the controls, asks the page for the frame at each
time through the one interface the page offers (window.productDemo: ready, duration, seek, chrome; scenario for a
demonstration, flow for a prototype), and captures every
frame at the pixel size of the aspect: 1920x1080 (16:9), 1080x1080 (1:1), 1080x1350 (4:5), 1080x1920 (9:16), scaled by
--size, which is the short side. The page computes each frame from the time alone, so two runs give the same frames:
the digest printed at the end is the proof. Then it encodes with the encoder found on this machine (ffmpeg): an MP4
(H.264, yuv420p, faststart), a WebM (VP9), a GIF with a palette computed from the clip and a size cap, and a poster PNG
taken at the result. With no encoder it leaves the numbered frames and prints the exact commands to run.

This is the only script of the skill that needs something beyond the standard library: a headless browser driver
(the Python package `playwright` with its Chromium). It is imported when the script runs, the script says in one line
what is missing and how the operator installs it, and it never installs anything itself.

What it refuses: a page that is not a file on disk, or is a symbolic link, or was not built by build_demo.py; a
walkthrough that a variant declares not applicable; an output
folder, a frames folder or an output file that is a symbolic link; a frames folder that already holds something; any
request the page makes beyond itself. Nothing is passed through a shell: every command is a list of arguments, and the
encoder's exit code is checked. Footage joined with --before or --after is tagged as a rendering on its face unless
--footage-kind recording says it is a real recording the owner supplied.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

FRAME = {"16:9": (960, 540), "1:1": (540, 540), "4:5": (540, 675), "9:16": (540, 960)}      # the page's own frame, short side 540
FORMATS = ("mp4", "webm", "gif", "poster")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)
FOOTAGE = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
MAX_PAGE, MAX_FRAMES = 14_000_000, 5400
RENDERING = {"en": "Rendering", "it": "Rendering", "de": "Rendering", "fr": "Rendu", "es": "Render", "pt": "Render"}
MISSING = ("render_clip needs a headless browser driver, the Python package 'playwright' with its Chromium, and it is not here. "
           "The operator installs it (pip install playwright, then: python3 -m playwright install chromium). Nothing was installed.")


def safe(s, n: int = 200) -> str:
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "…"


def stop(msg: str) -> None:
    sys.exit(safe(msg, 600))


def run(cmd: list[str], what: str) -> None:
    """One command, as a list of arguments, never through a shell. Its exit code decides."""
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.TimeoutExpired) as e:
        stop(f"{what}: the encoder could not be run ({e})")
    if r.returncode != 0:
        stop(f"{what}: the encoder stopped with code {r.returncode}. {safe((r.stderr or r.stdout).strip()[-400:], 400)}")


def fresh(p: Path, what: str) -> Path:
    if p.is_symlink():
        stop(f"{what} is a symbolic link: nothing written ({p})")
    return p


def footage(paths: list[str]) -> list[Path]:
    out = []
    for x in paths:
        p = Path(x).expanduser()
        if "://" in x or p.is_symlink() or not p.is_file() or p.suffix.lower() not in FOOTAGE:
            stop(f"footage to join is a video file on disk ({', '.join(FOOTAGE)}), not a link and not an address: {x}")
        out.append(p.resolve())
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", help="the page build_demo.py wrote: a file on disk")
    ap.add_argument("out", help="the folder to write into")
    ap.add_argument("--scenario", metavar="ID", help="a demonstration: the scenario to render (default: the first)")
    ap.add_argument("--flow", metavar="ID", help="a prototype: the walkthrough to render (default: the first one the variant has)")
    ap.add_argument("--variant", metavar="ID", help="a prototype: the variant whose walkthrough is rendered (default: the first)")
    ap.add_argument("--from", dest="start", type=float, metavar="S", help="start, in seconds (default 0)")
    ap.add_argument("--to", dest="end", type=float, metavar="S", help="end, in seconds (default: the duration)")
    ap.add_argument("--aspect", choices=tuple(FRAME), help="a demonstration or a prototype: the aspect of the frame (default 16:9; 9:16 for a prototype in a phone frame). A clip carries its own")
    ap.add_argument("--fps", type=int, default=30, help="frames per second, 10 to 60 (default 30)")
    ap.add_argument("--size", type=int, default=1080, help="the short side in pixels, even, 360 to 2160 (default 1080)")
    ap.add_argument("--formats", default="mp4,webm,gif,poster", help="a list among: " + ", ".join(FORMATS))
    ap.add_argument("--name", help="the base name of the files (default: the page's name, and the scenario's)")
    ap.add_argument("--gif-max-mb", type=float, default=8.0, help="the size cap of the GIF in MB (default 8): it is made smaller until it fits")
    ap.add_argument("--keep-frames", action="store_true", help="keep the numbered frames after encoding")
    ap.add_argument("--before", action="append", default=[], metavar="FILE", help="a file of footage joined before the clip (may repeat)")
    ap.add_argument("--after", action="append", default=[], metavar="FILE", help="a file of footage joined after the clip (may repeat)")
    ap.add_argument("--footage-kind", choices=("rendering", "recording"), default="rendering",
                    help="what the joined footage is: a rendering (generated, tagged on its face) or a real recording the owner supplied")
    ap.add_argument("--register", metavar="FILE", help="a clip: write or replace its row in this clips.json")
    a = ap.parse_args()

    # ---- what is asked, checked before anything opens
    formats = [f.strip() for f in a.formats.split(",") if f.strip()]
    if not formats or any(f not in FORMATS for f in formats):
        stop("--formats is a list among: " + ", ".join(FORMATS))
    if not 10 <= a.fps <= 60 or not 360 <= a.size <= 2160 or a.size % 2:
        stop("--fps is 10 to 60, --size is an even number from 360 to 2160")
    if any(x is not None and not ID.fullmatch(x) for x in (a.scenario, a.flow, a.variant)):
        stop("--scenario, --flow and --variant are plain ids: letters, digits, dot, hyphen, underscore")
    if "://" in a.page:
        stop("the page is a file on disk, not an address: nothing is fetched")
    page = Path(a.page).expanduser()
    if page.is_symlink() or not page.is_file() or page.suffix.lower() not in (".html", ".htm"):
        stop(f"the page is a file on disk ending in .html, and not a symbolic link: {a.page}")
    if page.stat().st_size > MAX_PAGE:
        stop("the page is larger than a page of this engine can be")
    m = DATA.search(page.read_text(encoding="utf-8", errors="replace"))
    try:
        data = json.loads(m.group(1)) if m else None
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict) or data.get("mode") not in ("clip", "demonstration", "prototype"):
        stop("this is not a clip, a demonstration or a prototype built by build_demo.py: nothing rendered")
    clip, proto = data["mode"] == "clip", data["mode"] == "prototype"
    if (a.flow or a.variant) and not proto:
        stop("--flow and --variant choose a walkthrough of a prototype: this page is not one")
    if a.scenario and proto:
        stop("a prototype has walkthroughs, not scenarios: choose one with --flow, and its variant with --variant")
    if clip and (a.scenario or (a.aspect and a.aspect != data.get("aspect"))):
        stop("a clip carries its own aspect and has no scenario: build the clip again for another aspect, one per channel")
    if a.register and not clip:
        stop("--register records a clip: a scenario of a demonstration is not a clip of a feature")
    aspect = data.get("aspect") if clip else (a.aspect or ("9:16" if proto and data.get("frame") == "phone" else "16:9"))
    if aspect not in FRAME:
        stop("the page names no known aspect")
    base = FRAME[aspect]
    dpr = a.size / 540
    W, H = round(base[0] * dpr), round(base[1] * dpr)
    W, H = W + W % 2, H + H % 2
    before, after = footage(a.before), footage(a.after)
    name = a.name or (page.stem + "".join(f"-{x}" for x in (a.scenario, a.variant, a.flow) if x))
    if not NAME.fullmatch(name):
        stop("--name is a plain file name: letters, digits, dot, hyphen, underscore")
    out = fresh(Path(a.out).expanduser(), "the output folder")
    out.mkdir(parents=True, exist_ok=True)
    frames = fresh(out / f"{name}-frames", "the frames folder")
    if frames.exists() and (not frames.is_dir() or any(frames.iterdir())):
        stop(f"the frames folder already holds something, and this script overwrites nothing it did not make: {frames}")
    targets = {f: fresh(out / (f"{name}-poster.png" if f == "poster" else f"{name}.{f}"), "an output file") for f in formats}
    reg = fresh(Path(a.register).expanduser(), "the register") if a.register else None

    try:
        from playwright.sync_api import sync_playwright, Error as BrowserError
    except ImportError:
        stop(MISSING)

    # ---- the frames
    frames.mkdir(exist_ok=True)
    url, asked, said, digest, n = page.resolve().as_uri(), [], [], hashlib.sha256(), 0
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except BrowserError as e:
            stop(MISSING + f" ({safe(str(e).splitlines()[0], 160)})")
        ctx = browser.new_context(viewport={"width": base[0], "height": base[1]}, device_scale_factor=dpr, offline=True, accept_downloads=False,
                                  service_workers="block", reduced_motion="no-preference")

        def gate(route):                                   # the page may load itself, and nothing else
            if route.request.url == url:
                route.continue_()
            else:
                asked.append(route.request.url)
                route.abort()
        ctx.route("**/*", gate)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: said.append(str(e)))
        pg.on("console", lambda msg: said.append(msg.text) if msg.type == "error" else None)
        try:
            pg.goto(url)
            pg.wait_for_function("() => window.productDemo && window.productDemo.ready === true", timeout=15000)
        except BrowserError:
            stop("the page did not answer as a page built by build_demo.py: nothing rendered")
        if proto:                                          # one walkthrough of one variant: the page lays its timeline out, the renderer steps it
            if not pg.evaluate("([f, v]) => window.productDemo.flow(f, v)", [a.flow, a.variant]):
                ids, vs = pg.evaluate("() => [Array.from(window.productDemo.flows), Array.from(window.productDemo.variants)]")
                stop(f"no walkthrough to render for --flow {a.flow} --variant {a.variant}: the page holds the walkthroughs {', '.join(safe(i, 40) for i in ids) or 'none'} "
                     f"and the variants {', '.join(safe(i, 40) for i in vs) or 'none'}, and a walkthrough declared not applicable on a variant cannot be played there")
        elif not clip:
            ids = pg.evaluate("() => Array.from(window.productDemo.scenarios)")
            want = a.scenario or (ids[0] if ids else None)
            if want is None or not pg.evaluate("(id) => window.productDemo.scenario(id)", want):
                stop(f"no scenario called {a.scenario}: the page holds {', '.join(safe(i, 40) for i in ids) or 'none'}")
        pg.evaluate("() => window.productDemo.chrome(false)")
        dur = float(pg.evaluate("() => window.productDemo.duration"))
        t0, t1 = (a.start if a.start is not None else 0.0), (a.end if a.end is not None else dur)
        if not 0 <= t0 < t1 <= dur + 1e-6:
            stop(f"--from and --to lie inside the clip, in order: 0 to {dur:g} s")
        count = max(1, round((t1 - t0) * a.fps))
        if count > MAX_FRAMES:
            stop(f"{count} frames is more than {MAX_FRAMES}: render a part of it with --from and --to")
        pg.evaluate("(t) => window.productDemo.seek(t)", t0)
        pg.screenshot(type="png", animations="disabled")       # one frame drawn and thrown away: every run starts from the same painted page
        for i in range(count):
            pg.evaluate("(t) => window.productDemo.seek(t)", t0 + i / a.fps)
            b = pg.screenshot(type="png", animations="disabled")
            (frames / f"f_{i:05d}.png").write_bytes(b)
            digest.update(b)
            n += 1
        poster = min(max(float(pg.evaluate("() => window.productDemo.poster")), t0), t1)
        if "poster" in targets:
            pg.evaluate("(t) => window.productDemo.seek(t)", poster)
            targets["poster"].write_bytes(pg.screenshot(type="png", animations="disabled"))
        tag = None
        if (before or after) and a.footage_kind == "rendering":   # the tag a rendering carries on its face, drawn here from the script's own words
            lang = data.get("lang") if isinstance(data.get("lang"), str) else "en"
            tp = ctx.new_page()
            tp.set_viewport_size({"width": 400, "height": 100})
            tp.set_content("<body style='margin:0;background:transparent'><span id='t' style='display:inline-block;padding:6px 12px;border-radius:5px;background:rgba(0,0,0,.74);"
                           "color:#fff;font:600 15px/20px ui-monospace,Menlo,Consolas,monospace;letter-spacing:.1em;text-transform:uppercase'></span></body>")
            tp.evaluate("(w) => { document.getElementById('t').textContent = w; }", RENDERING.get(lang[:2], RENDERING["en"]))
            tag = frames / "tag.png"
            tag.write_bytes(tp.locator("#t").screenshot(type="png", omit_background=True))
        browser.close()
    if asked or said:
        stop(f"the page asked for {len(asked)} thing(s) beyond itself and raised {len(said)} error(s): a page of this engine does neither. "
             f"Nothing encoded; the frames are in {frames}. First: {safe((asked + said)[0], 200)}")
    print(f"frames  {n} at {W}x{H}, {a.fps} per second, {t0:g} to {t1:g} s of {dur:g}, sha256 {digest.hexdigest()[:16]}")

    # ---- the files
    made, todo = [], []
    ff = shutil.which("ffmpeg")
    head = [ff or "ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    src = ["-framerate", str(a.fps), "-i", str(frames / "f_%05d.png")]
    fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={a.fps},format=yuv420p"
    joined = bool(before or after)

    pieces = [("footage", x) for x in before] + [("clip", None)] + [("footage", x) for x in after]

    def video(codec: list[str], target: Path) -> list[str]:
        if not joined:
            return head + src + ["-vf", f"scale={W}:{H}:flags=lanczos,format=yuv420p"] + codec + ["-an", str(target)]
        ins, chain, labels = [], [], []
        for k, (kind, f) in enumerate(pieces):              # every piece is brought to the size and the rate of the clip
            ins += src if kind == "clip" else ["-i", str(f)]
            chain.append(f"[{k}:v]{fit}[v{k}]")
            labels.append(f"[v{k}]")
        if tag is not None:                                 # every piece of joined footage wears the tag on its face; the clip has its own stamp
            worn = [k for k, (kind, _) in enumerate(pieces) if kind == "footage"]
            ins += ["-i", str(tag)]
            chain.append(f"[{len(pieces)}:v]split={len(worn)}" + "".join(f"[g{k}]" for k in worn))
            for k in worn:
                chain.append(f"[v{k}][g{k}]overlay=x=W*0.03:y=H-h-H*0.03,format=yuv420p[t{k}]")
                labels[k] = f"[t{k}]"
        chain.append("".join(labels) + f"concat=n={len(pieces)}:v=1:a=0[out]")
        return head + ins + ["-filter_complex", ";".join(chain), "-map", "[out]"] + codec + ["-an", str(target)]

    plan = []
    if "mp4" in targets:
        plan.append(("mp4", [video(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "slow", "-crf", "18", "-movflags", "+faststart"], targets["mp4"])]))
    if "webm" in targets:
        plan.append(("webm", [video(["-c:v", "libvpx-vp9", "-pix_fmt", "yuv420p", "-b:v", "0", "-crf", "32", "-row-mt", "1"], targets["webm"])]))

    def gif(width: int, rate: int) -> list[list[str]]:
        pal, f = str(frames / "palette.png"), f"fps={rate},scale={width}:-2:flags=lanczos"
        return [head + src + ["-vf", f"{f},palettegen=stats_mode=diff", pal],
                head + src + ["-i", pal, "-lavfi", f"{f}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", "-loop", "0", str(targets["gif"])]]
    steps = [(w, r) for w, r in ((min(W, 540), min(a.fps, 15)), (min(W, 432), 12), (min(W, 360), 10), (min(W, 288), 10))]
    if ff is None:
        for kind, cmds in plan + ([("gif", gif(*steps[0]))] if "gif" in targets else []):
            todo += cmds
        print("no encoder on this machine (ffmpeg was not found): the numbered frames are kept. Run, where an encoder is:")
        for c in todo:
            print("  " + shlex.join(c))
    else:
        for kind, cmds in plan:
            for c in cmds:
                run(c, kind)
            made.append(targets[kind])
        if "gif" in targets:
            for w, r in steps:
                for c in gif(w, r):
                    run(c, "gif")
                if targets["gif"].stat().st_size <= a.gif_max_mb * 1e6:
                    break
            size = targets["gif"].stat().st_size
            print(f"gif     {w} px wide at {r} per second" + ("" if size <= a.gif_max_mb * 1e6 else f": still over the cap of {a.gif_max_mb:g} MB at the smallest setting, shorten it with --from and --to"))
            made.append(targets["gif"])
    if "poster" in targets:
        made.append(targets["poster"])
    for f in made:
        print(f"wrote   {f.name}  {f.stat().st_size} bytes")
    if ff is not None and not a.keep_frames:                 # the frames are this script's own working files
        shutil.rmtree(frames)
    elif ff is not None:
        for x in ("palette.png", "tag.png"):
            (frames / x).unlink(missing_ok=True)

    # ---- the register: one row per clip and aspect, written here so that it says what was rendered, from what, and when
    if reg is not None:
        try:
            book = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {"clips": []}
        except (ValueError, OSError):
            stop(f"the register is not valid JSON, and it is not overwritten: {reg}")
        if not isinstance(book, dict) or not isinstance(book.get("clips"), list):
            stop(f"the register does not hold a list of clips, and it is not overwritten: {reg}")
        f, theme = data.get("feature", {}), data.get("theme") if isinstance(data.get("theme"), dict) else {}
        sources = [{"kind": x.get("kind"), "source": x.get("source"), "date": x.get("captured")} for x in data.get("assets", []) if isinstance(x, dict)]
        if "source" in theme:
            sources.append({"kind": "design tokens", "source": theme["source"], "date": theme.get("checked")})
        row = {"feature": f.get("id"), "title": f.get("title"), "state": f.get("state"), "release": f.get("release"), "refs": f.get("refs", []),
               "read": {"source": f.get("source"), "on": f.get("read_on")}, "sources": sources, "fidelity": data.get("fidelity", "wireframe"),
               "rendered": datetime.date.today().isoformat(), "aspect": aspect, "seconds": round(t1 - t0, 2), "page": page.name,
               "files": sorted(x.name for x in made), "frames_sha256": digest.hexdigest()}
        book["clips"] = [r for r in book["clips"] if not (isinstance(r, dict) and r.get("feature") == row["feature"] and r.get("aspect") == aspect)] + [row]
        reg.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"register {reg.name}: row for {safe(row['feature'], 40)} {aspect}, state {safe(row['state'], 20)}")


if __name__ == "__main__":
    main()
