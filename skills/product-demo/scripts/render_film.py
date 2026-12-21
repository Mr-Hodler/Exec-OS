#!/usr/bin/env python3
"""Check and render a film: one audience, one sentence to leave, 30 to 90 seconds, and a 15 second clip per USP.

    python3 -B render_film.py product-film-<slug>.json --outline outline.md        # the outline to approve, and its digest
    python3 -B render_film.py product-film-<slug>.json --check-only --brief brief.docx   # every check, nothing rendered
    python3 -B render_film.py product-film-<slug>.json out-folder --brief brief.docx     # the films, the clips, the kit
    python3 -B render_film.py data.json out-folder --film <id> --aspect 9:16 --lang it   # a part of what the brief names
    python3 -B render_film.py data.json out-folder --register clips.json                 # and the rows of the register
    python3 -B render_film.py data.json out-folder --replace                             # over an earlier render, said aloud
    python3 -B render_film.py --selftest [folder]                                        # a two-scene fixture, every check

The fifth mode of product-demo. It is built on the engine: it imports scripts/build_demo.py and reads the data with the
same reader (closed key lists, the scan for secrets and addresses), the same feature object with its state, source and
date, the same wireframe blocks for the interface, and the engine's own table for the words that say what is real. The
stamp of a scene follows the state of the features it shows and has no key. Nothing here is a second engine.

What it does, in order: reads the data file (`mode` film); checks it against the outline rules (the hook is a pain of the
audience, scenes ordered by the rank of the pain they answer, at most one scene with no pain, a scene with an unreleased
feature carries the stamp or leaves); refuses to go on unless the outline is approved and unchanged since (its digest);
checks every feature state was read within 7 days; builds one page per film, language and format, each scene laid out
from the LAYOUT dictionary; opens it in a headless browser with the network off and audits it (boxes where the
dictionary says, no text outside its box, eight words per line at most, token colours only, embedded fonts only, the
brand name as the brand system writes it, no currency figure where the brief says no prices, the stamp where a state
requires it); re-encodes ambient video all-intra and proves it with the encoder's own probe; steps the page frame by
frame through window.productFilm.seek(t); encodes an MP4 per film and per clip, music faded and normalised to -16 LUFS
and measured again on the file; cuts each clip from the frames of its film, its ending taken from the moment the logo is
complete; writes a contact sheet of 20 frames per format and language, the approved outline, and kit.json.

Formats and languages are the brief's, never more: --aspect and --lang only narrow them.

It needs what scripts/render_clip.py needs: the Python package `playwright` with its Chromium, and ffmpeg with ffprobe.
scripts/preflight.py says what is missing; nothing here installs anything. Every command is a list of arguments, never a
shell line. It refuses a symbolic link as an input, an asset or an output, an asset outside its folder, and any request
the page makes beyond itself and its working folder. It overwrites nothing silently: a file of an earlier render, an
earlier outline file or the kit of another outline stops the run unless --replace is given, and then it says what it
replaces. A run of another part of the same outline (--film, --lang, --aspect) adds its files to the kit that is there.
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_demo as engine  # noqa: E402  the engine: its reader, its feature object, its blocks, its own words

safe = engine.safe
FRAME = {"16:9": (960, 540), "1:1": (540, 540), "4:5": (540, 675), "9:16": (540, 960)}      # the page's own frame, short side 540, as in render_clip.py
PIECES = ("film", "clip")
DO_NOT_SHOW = ("prices", "names", "group", "real data", "unreleased features")
ENV_KINDS = ("photo", "rendering", "recording")           # a real image, a generated one, real footage the owner supplied
FILM_FRAMES = ("desktop", "phone", "panel")
VIDEO_EXT, AUDIO_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v"), (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")
FRESH_DAYS = 7                                             # a feature state older than this is read again before a render
FILM_S, CLIP_S, SCENES = (30, 90), (6, 30), (3, 12)        # a film and a clip in seconds; the scenes of a film
WORD_STEP, WORD_RISE, TEXT_IN, MEDIA_IN, MEDIA_RISE, EXIT, READ = .16, .28, .25, .15, .5, .25, 1.0
LINE_WORDS, SENTENCE_WORDS, LOGO_HOLD = 8, 18, 1.5
LUFS, LUFS_TOL, SHEET = -16.0, 1.0, 20
MAX_FONT, MAX_VIDEO, MAX_AUDIO, MAX_BRIEF = 1_500_000, 400_000_000, 80_000_000, 4_000_000
ROLES = ("paper", "ink", "accent", "surface", "accent_ink", "muted", "line")
FAMILY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 -]{0,59}")
DASH = re.compile("[\u2013\u2014]")
# An amount of money: a currency sign or code beside a number. Searched in every text and in the text of the frames when the brief says no prices.
MONEY = re.compile(r"(?:[$€£¥₣]\s?\d|\d[\d.,'’ ]*\s?(?:[$€£¥₣]|(?:CHF|EUR|USD|GBP|JPY|CAD|AUD|SEK|NOK|DKK|PLN|euros?|dollars?|franchi|franken|francs?|pounds?|sterline)\b)"
                   r"|\b(?:CHF|EUR|USD|GBP|JPY|CAD|AUD|SEK|NOK|DKK|PLN|Fr\.)\s?\d)", re.I)
# The closing line that credits generated environment images, once. These words are the engine's, never the data's.
GENERATED = {"en": "Images generated", "it": "Immagini generate", "de": "Bilder generiert", "fr": "Images générées", "es": "Imágenes generadas", "pt": "Imagens geradas"}
LANG_NAMES = {"en": ("en", "english", "inglese", "englisch", "anglais"), "it": ("it", "italian", "italiano", "italienisch", "italien"),
              "de": ("de", "german", "deutsch", "tedesco", "allemand"), "fr": ("fr", "french", "francese", "französisch", "français", "francais"),
              "es": ("es", "spanish", "spagnolo", "spanisch", "espagnol", "español"), "pt": ("pt", "portuguese", "portoghese", "portugiesisch", "portugais", "português")}
BRIEF_READ = ("Audience", "Sentence to leave", "Pain", "Offer", "Formats", "Languages", "Duration", "CTA", "Do not show", "Status")
MISSING = ("render_film needs a headless browser driver, the Python package 'playwright' with its Chromium, and it is not here. "
           "Run scripts/preflight.py: it says what is missing and how the operator installs it. Nothing was installed.")

# The layout of every scene, per format: boxes in percent of the frame (x, y, w, h), type in px of the base frame (largest, smallest).
# 16:9 puts the caption left and the interface right; the taller formats put the caption on top and the interface below it,
# recomposed for the frame and never the 16:9 picture made smaller. 9:16 keeps its top 8 percent and its bottom 9 percent
# clear of a platform's own controls. No box lies over another, and the stamp has its own strip above the interface.
LAYOUT = {
    "16:9": {"caption": (6, 12, 36, 76), "media": (46, 13, 48.5, 76), "solo": (12, 20, 76, 60), "say": (42, 24), "ui": 14,
             "logo": (15, 22, 70, 28), "line": (15, 54, 70, 14), "contact": (15, 70, 70, 8), "credit": (15, 90, 70, 5), "mark": 56, "small": 13},
    "1:1": {"caption": (7, 6, 86, 24), "media": (7, 36, 86, 58), "solo": (9, 20, 82, 60), "say": (36, 22), "ui": 14,
            "logo": (9, 22, 82, 26), "line": (9, 52, 82, 16), "contact": (9, 70, 82, 8), "credit": (9, 90, 82, 5), "mark": 46, "small": 13},
    "4:5": {"caption": (7, 5, 86, 22), "media": (7, 32, 86, 62), "solo": (9, 22, 82, 56), "say": (36, 22), "ui": 14,
            "logo": (9, 24, 82, 24), "line": (9, 51, 82, 15), "contact": (9, 68, 82, 7), "credit": (9, 90, 82, 4), "mark": 46, "small": 13},
    "9:16": {"caption": (8, 8, 84, 20), "media": (6, 33, 88, 58), "solo": (8, 26, 84, 44), "say": (36, 22), "ui": 15,
             "logo": (8, 28, 84, 18), "line": (8, 49, 84, 14), "contact": (8, 65, 84, 6), "credit": (8, 86, 84, 4), "mark": 46, "small": 13},
}
STAMP_STRIP = 28                                           # px of the base frame kept above the interface for the stamp: its height and a gap


def stop(msg: str) -> None:
    sys.exit(safe(msg, 700))


def run(cmd: list, what: str, quiet: bool = False):
    """One command, as a list of arguments, never through a shell. Its exit code decides."""
    try:
        r = subprocess.run([str(c) for c in cmd], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=3600)
    except (OSError, subprocess.TimeoutExpired) as e:
        stop(f"{what}: the encoder could not be run ({e})")
    if r.returncode != 0 and not quiet:
        stop(f"{what}: the encoder stopped with code {r.returncode}. {safe((r.stderr or r.stdout).strip()[-400:], 400)}")
    return r


def fresh(p: Path, what: str) -> Path:
    if p.is_symlink():
        stop(f"{what} is a symbolic link: nothing read and nothing written ({p})")
    return p


def words_of(lang: str) -> dict:
    """The engine's own table of the words that say what is real, read from the engine's page: one table, never a copy."""
    m = re.search(r"var OWN = (\{.*?\n\});", engine.PAGE, re.S)
    if not m:
        stop("the engine's own words were not found in build_demo.py: render_film.py and build_demo.py go together")
    table = json.loads(re.sub(r"(?m)^(\s*)([a-z]{2}):", r'\1"\2":', m.group(1)))
    return table.get(lang[:2], {})


def stamp_of(states: list) -> str | None:
    """The stamp of a scene, from the states of the features it shows, by the engine's rule for a clip."""
    if any(s == "planned" for s in states):
        return "Concept"
    if any(s in ("in build", "merged") for s in states):
        return "Coming soon"
    return None


# ---------------------------------------------------------------- the data

def lang_text(v, d: dict, k: str, w: str, langs: list, n: int = 180, need: bool = True) -> dict:
    """A text per language: exactly the languages of the brief, each one a text. Returns it, or nothing."""
    if k not in d:
        if need:
            v.err(w, f"'{k}' is required: one text per language of the brief ({', '.join(langs) or 'none'})")
        return {}
    x = d[k]
    if not isinstance(x, dict) or any(not isinstance(t, str) or not t.strip() or len(t) > n for t in x.values()):
        v.err(w, f"'{k}' maps each language of the brief to a text of at most {n} characters")
        return {}
    extra, lack = sorted(set(x) - set(langs)), [g for g in langs if g not in x]
    if extra:
        v.err(w, f"'{k}' carries {', '.join(safe(e, 8) for e in extra)}: not a language of the brief. Languages come from the brief, never all by default")
    if lack:
        v.err(w, f"'{k}' has no text in {', '.join(lack)}: the brief asks for it")
    return x


def check_sentence(v, text: str, w: str, lang: str) -> int:
    """One sentence per scene, short enough to be read as it arrives. Returns its words."""
    n = len(text.split())
    if n > SENTENCE_WORDS:
        v.err(w, f"the text in {lang} is {n} words: one sentence of at most {SENTENCE_WORDS}, at most {LINE_WORDS} to a line")
    if re.search(r"[.!?]\s+\S", text):
        v.err(w, f"the text in {lang} holds more than one sentence: one sentence per scene")
    return n


def misspelt(text: str, names: list) -> list:
    """Every place where a name of the brand system is written in another way: another case, a space, a hyphen."""
    out = []
    for name in names:
        key = re.sub(r"[\s._-]+", "", name)
        if len(key) < 3:
            continue
        pat = re.compile(r"[\s._-]?".join(re.escape(ch) for ch in key), re.I)
        for m in pat.finditer(text):
            a, b = m.start(), m.end()
            if (a and text[a - 1].isalnum()) or (b < len(text) and text[b].isalnum()):
                continue
            if m.group(0) != name:
                out.append(m.group(0))
    return out


def block_texts(blocks) -> list:
    out = []
    for b in blocks if isinstance(blocks, list) else []:
        if not isinstance(b, dict):
            continue
        out += [b[k] for k in ("title", "text", "sub", "label", "value", "placeholder", "action") if isinstance(b.get(k), str)]
        out += [x for x in b.get("items", []) if isinstance(x, str)] if isinstance(b.get("items"), list) else []
        for r in b.get("rows", []) if isinstance(b.get("rows"), list) else []:
            out += [r[k] for k in ("title", "sub", "amount") if isinstance(r, dict) and isinstance(r.get(k), str)]
        out += block_texts(b.get("blocks"))
    return out


def check_interface(v, itf, w: str, screens: dict, seconds: float) -> dict:
    """The interface of a scene: a screen rebuilt from tokens, a cursor with a path, a slow camera, typed text.
    Every time is in seconds from the start of the scene. Returns the frames it uses."""
    if not v.obj(itf, w, ("screen",), ("steps", "portrait")):
        return {}
    use = {}
    if v.ref(itf, "screen", w, screens, "screen"):
        use["main"] = screens[itf["screen"]]
    stages = [("main", itf.get("screen"), itf.get("steps", []), w)]
    if "portrait" in itf and v.obj(itf["portrait"], w + ".portrait", ("screen",), ("steps",)):
        p = itf["portrait"]
        if v.ref(p, "screen", w + ".portrait", screens, "screen"):
            use["portrait"] = screens[p["screen"]]
            if use["portrait"].get("frame") == "desktop":
                v.err(w + ".portrait", "the stage for 9:16 is recomposed for a tall frame: a 'panel' or a 'phone', never the desktop screen again")
        stages.append(("portrait", p.get("screen"), p.get("steps", itf.get("steps", [])), w + ".portrait"))
    first, last = MEDIA_IN + MEDIA_RISE, seconds - EXIT
    for name, sid, steps, sw in stages:
        scr = screens.get(sid) if isinstance(sid, str) else None
        known = scr.get("_ids", {}) if isinstance(scr, dict) else {}
        if not isinstance(steps, list) or len(steps) > 24:
            v.err(sw, "'steps' is a list of at most 24 steps")
            continue
        prev, busy, cur_end, cams, settled, seen_cursor = -1.0, [], 0.0, [], first, False
        for i, st in enumerate(steps):
            x = f"{sw}.steps[{i}]"
            if not v.obj(st, x, ("t",), ("cursor", "patch", "camera", "type")) or not v.num(st, "t", x, 0, 60):
                continue
            t = st["t"]
            if t <= prev or t < first - 1e-9 or t > last + 1e-9:
                v.err(x, f"'t' is in seconds from the start of the scene, ascending, between {first:g} (the interface has arrived) and {last:g} (it leaves)")
            prev = t
            c = st.get("cursor")
            if c is not None and v.obj(c, x + ".cursor", (), ("to", "click", "over", "hidden")):
                v.flag(c, "click", x + ".cursor")
                v.flag(c, "hidden", x + ".cursor")
                if ("to" in c) == (c.get("hidden") is True):
                    v.err(x + ".cursor", "goes 'to' a target, or is 'hidden': one of the two")
                if "to" in c:
                    to = c["to"]
                    if isinstance(to, str):
                        if to not in known:
                            v.err(x + ".cursor", f"'to': there is no block called {safe(to, 40)} on the {name} stage")
                    elif not (isinstance(to, dict) and set(to) == {"x", "y"} and all(isinstance(to[k], (int, float)) and not isinstance(to[k], bool) and 0 <= to[k] <= 100 for k in to)):
                        v.err(x + ".cursor", "'to' is the id of a block, or a point 'x' and 'y' in percent of the interface, inside it")
                    if c.get("click") is True and not isinstance(to, str):
                        v.err(x + ".cursor", "a click lands on a named block: a click on a bare point shows nothing the product does")
                    over = c["over"] if v.num(c, "over", x + ".cursor", .2 if not seen_cursor else .4, 1.5) else (.7 if seen_cursor else .2)
                    if seen_cursor and t < cur_end + .2 - 1e-9:
                        v.err(x + ".cursor", f"the cursor rests 0.2 s before it travels again: the last move ends at {cur_end:g}")
                    end = t + over + (.45 if c.get("click") is True else 0)
                    if seen_cursor:
                        busy.append((t, t + over, "the cursor travels"))
                    cur_end, seen_cursor, settled = end, True, max(settled, end)
                elif c.get("hidden") is True:
                    seen_cursor = False
            ty = st.get("type")
            if ty is not None and v.obj(ty, x + ".type", ("into", "text"), ("over",)):
                if not (isinstance(ty.get("into"), str) and isinstance(known.get(ty["into"]), dict) and known[ty["into"]].get("type") == "input"):
                    v.err(x + ".type", "'into' is the id of an input block on this stage")
                if v.text(ty, "text", x + ".type", 40):
                    over = ty["over"] if v.num(ty, "over", x + ".type", .3, 4) else max(.4, round(len(ty["text"]) * .06, 2))
                    busy.append((t, t + over, "text is typed"))
                    settled = max(settled, t + over)
            for pt, pw in v.rows(st, "patch", x, 1, 6):
                if not v.obj(pt, pw, ("id", "set")) or not isinstance(pt.get("set"), dict) or not pt["set"]:
                    v.err(pw, "'set' holds what changes on the block: 'hidden', a text it already carries, 'on' for a toggle, 'active' for tabs or chips")
                    continue
                b = known.get(pt.get("id")) if isinstance(pt.get("id"), str) else None
                if b is None:
                    v.err(pw, f"'id': there is no block called {safe(pt.get('id'), 40)} on the {name} stage")
                    continue
                for k, val in pt["set"].items():
                    good = ((k == "hidden" and isinstance(val, bool)) or (k == "on" and b["type"] == "toggle" and isinstance(val, bool))
                            or (k == "active" and b["type"] in ("tabs", "chips") and isinstance(val, int) and not isinstance(val, bool) and 0 <= val < 6)
                            or (k in ("title", "text", "sub", "label", "value", "action") and (k in b or (k == "value" and b["type"] == "input"))
                                and isinstance(val, str) and 0 < len(val) <= 180))
                    if not good:
                        v.err(pw, f"'set.{safe(k, 20)}' cannot be changed on a {b['type']} block: 'hidden', a text the block already carries, 'on', 'active'")
                settled = max(settled, t + .2)
            cm = st.get("camera")
            if cm is not None and v.obj(cm, x + ".camera", ("zoom",), ("to", "over")):
                v.num(cm, "zoom", x + ".camera", 1, 1.6)
                over = cm["over"] if v.num(cm, "over", x + ".camera", .8, 4) else 1.0
                if "to" in cm and not (isinstance(cm["to"], str) and cm["to"] in known):
                    v.err(x + ".camera", "'to' is the id of a block on this stage")
                if cams and t < cams[-1][1] - 1e-9:
                    v.err(x + ".camera", f"the camera is still moving until {cams[-1][1]:g}: one move at a time")
                cams.append((t, t + over, cm.get("zoom")))
                settled = max(settled, t + over)
        for a, b, _ in cams:
            for c0, c1, what in busy:
                if a < c1 - 1e-9 and c0 < b - 1e-9:
                    v.err(sw, f"the camera moves from {a:g} to {b:g} while {what} ({c0:g} to {c1:g}): never both at once")
        if len(cams) > max(1, int(seconds // 3)):
            v.err(sw, f"{len(cams)} camera moves in {seconds:g} s: at most one every 3 seconds, a slow camera")
        if cams and any(isinstance(z, (int, float)) and z > 1 for _, _, z in cams) and cams[-1][2] != 1:
            v.err(sw, "the last camera move returns to zoom 1, so that the result is seen whole")
        if settled > last - READ + 1e-9:
            v.err(sw, f"the result is held for at least {READ:g} s before the scene leaves: the last motion ends at {settled:g}, the scene leaves at {last:g}")
    return use


def read_film(d, today: datetime.date, tiny: bool = False, gate: bool = True):
    """Validate a film's data with the engine's reader. Returns the reader and the plan: per film its scenes with their
    times, stamps and clips. `gate` holds the two things a draft may lack: an approved brief and an approved outline."""
    v, plan = engine.V(), {"films": {}, "langs": [], "formats": [], "digest": ""}
    if not isinstance(d, dict):
        v.err("data", "must be an object")
        return v, plan
    engine.scan(d, v)
    if d.get("mode") != "film":
        v.err("data", "'mode' is film: the four pages of the engine are built by build_demo.py")
        return v, plan
    v.obj(d, "data", ("mode", "product", "generated", "audience", "brand", "brief", "features", "usps", "scenes", "films"),
          ("screens", "environments", "batches", "music", "end", "outline"))

    def dashes(x, path):
        if isinstance(x, dict):
            for k, y in x.items():
                dashes(y, f"{path}.{safe(k, 40)}")
        elif isinstance(x, list):
            for i, y in enumerate(x):
                dashes(y, f"{path}[{i}]")
        elif isinstance(x, str) and DASH.search(x):
            v.err(path, "holds an em dash or an en dash: never, in data, page or reply")
    dashes(d, "data")
    if v.obj(d.get("product"), "product", ("name",), ("line",)):
        v.text(d["product"], "name", "product", 60)
        v.text(d["product"], "line", "product", 140)
    if not (isinstance(d.get("generated"), str) and engine.DAY.fullmatch(d["generated"])):
        v.err("data", "'generated' is the day the data was written: YYYY-MM-DD")
    elif d["generated"] > today.isoformat():
        v.err("data", "'generated' is later than today")
    if not v.enum(d, "audience", "data", engine.AUDIENCES) and "audience" not in d:
        v.err("data", f"'audience' is required: who watches ({', '.join(engine.AUDIENCES)})")

    # ---- the brand: its name as the brand system writes it, its tokens, its fonts as files
    br, names = d.get("brand"), []
    if v.obj(br, "brand", ("name", "colors", "fonts", "source", "checked"), ("names", "radius", "logo")):
        v.text(br, "name", "brand", 60)
        names = [br["name"]] if isinstance(br.get("name"), str) and br["name"].strip() else []
        names += v.texts(br, "names", "brand", 1, 8, 60)
        v.sourced(br, "brand", need=True)
        v.num(br, "radius", "brand", 0, 20, whole=True)
        if v.obj(br.get("colors"), "brand.colors", ROLES[:4], ROLES[4:]):
            for k, c in br["colors"].items():
                if not (isinstance(c, str) and engine.HEX.fullmatch(c)):
                    v.err("brand.colors", f"'{safe(k, 20)}' is a colour of the brand system written as #rrggbb")
        if v.obj(br.get("fonts"), "brand.fonts", ("text",), ("display",)):
            for k, f in br["fonts"].items():
                if v.obj(f, f"brand.fonts.{k}", ("family", "file")):
                    if not (isinstance(f.get("family"), str) and FAMILY.fullmatch(f["family"])):
                        v.err(f"brand.fonts.{k}", "'family' is the name of one typeface: letters, digits, spaces, hyphens")
                    if not (isinstance(f.get("file"), str) and engine.ASSET_FILE.fullmatch(f["file"]) and ".." not in f["file"]):
                        v.err(f"brand.fonts.{k}", "'file' is the font file in the assets folder: a film embeds every font it uses")
        if "logo" in br and v.obj(br["logo"], "brand.logo", ("file",)):
            if not (isinstance(br["logo"].get("file"), str) and engine.ASSET_FILE.fullmatch(br["logo"]["file"]) and ".." not in br["logo"]["file"]):
                v.err("brand.logo", "'file' is the mark as a PNG or a WebP in the assets folder")

    # ---- the brief: what the campaign brief says, copied by name
    bf, langs, formats, no_show, forbidden, dur = d.get("brief"), [], [], [], [], {}
    if v.obj(bf, "brief", ("file", "status", "read_on", "channel", "formats", "languages", "duration", "do_not_show"), ("forbidden",)):
        v.text(bf, "file", "brief", 120)
        v.text(bf, "channel", "brief", 180)
        if v.enum(bf, "status", "brief", ("draft", "approved")) and bf["status"] != "approved" and gate:
            v.err("brief", "the brief is draft: an outline may be written from it, nothing is rendered until its owner approved it")
        if not (isinstance(bf.get("read_on"), str) and engine.DAY.fullmatch(bf["read_on"])):
            v.err("brief", "'read_on' is the day the brief was read: YYYY-MM-DD")
        lg = bf.get("languages")
        if not isinstance(lg, list) or not 1 <= len(lg) <= 6 or any(not isinstance(x, str) or not engine.LANG.fullmatch(x) for x in lg) or len(set(lg)) != len(lg):
            v.err("brief", "'languages' is the list of the languages the brief names, as codes (en, it): 1 to 6, each once")
        else:
            langs = list(lg)
        for f, w in v.rows(bf, "formats", "brief", 1, 8):
            if v.obj(f, w, ("piece", "aspect")) and v.enum(f, "piece", w, PIECES) and v.enum(f, "aspect", w, engine.ASPECTS):
                if (f["piece"], f["aspect"]) in formats:
                    v.err(w, "this piece and aspect is named twice")
                formats.append((f["piece"], f["aspect"]))
        if formats and not any(p == "film" for p, _ in formats):
            v.err("brief", "'formats' names no film: a clip of one feature alone is the Clip mode")
        if v.obj(bf.get("duration"), "brief.duration", ("film",), ("clip",)):
            lo = 4 if tiny else FILM_S[0]
            if v.num(bf["duration"], "film", "brief.duration", lo, FILM_S[1]):
                dur["film"] = bf["duration"]["film"]
            if v.num(bf["duration"], "clip", "brief.duration", *CLIP_S):
                dur["clip"] = bf["duration"]["clip"]
            if any(p == "clip" for p, _ in formats) and "clip" not in bf["duration"]:
                v.err("brief.duration", "'clip' is required when the formats name a clip: 15 as a rule")
        ns = bf.get("do_not_show")
        if not isinstance(ns, list) or any(x not in DO_NOT_SHOW for x in ns) or len(set(ns)) != len(ns):
            v.err("brief", f"'do_not_show' is a list among: {', '.join(DO_NOT_SHOW)} (an empty list when the owner said nothing is barred)")
        else:
            no_show = ns
        forbidden = v.texts(bf, "forbidden", "brief", 1, 24, 60)
        if any(k in no_show for k in ("names", "group")) and not forbidden:
            v.err("brief", "'do_not_show' bars names or the group: 'forbidden' lists the exact names, so that every text and every frame is searched for them")
    plan["langs"], plan["formats"] = langs, formats

    # ---- features, exactly as a clip carries one, each read within 7 days
    rows = v.rows(d, "features", "data", 1, 12)
    for f, w in rows:
        sub = engine.V()
        engine.check_feature(f, sub, d.get("generated"))
        for p in sub.P:
            v.err(w, p.split(": ", 1)[-1])
        if isinstance(f, dict) and isinstance(f.get("read_on"), str) and engine.DAY.fullmatch(f["read_on"]):
            try:
                age = (today - datetime.date.fromisoformat(f["read_on"])).days
            except ValueError:
                v.err(w, "'read_on' is not a day of the calendar")
                continue
            if age > FRESH_DAYS:
                v.err(w, f"the state was read on {f['read_on']}, {age} days before this render: a state older than {FRESH_DAYS} days is read again at its source")
            elif age < 0:
                v.err(w, "'read_on' is later than today")
    features = v.ids(rows, "feature")
    rows = v.rows(d, "usps", "data", 1, 8)
    for u, w in rows:
        if v.obj(u, w, ("id", "text", "source", "checked")):
            v.text(u, "text", w, 180)
            v.sourced(u, w, need=True)
    usps = v.ids(rows, "USP")
    rows = v.rows(d, "batches", "data", 1, 12)
    for b, w in rows:
        if v.obj(b, w, ("id", "service", "date", "what", "credits", "approved_by", "approved_on"), ("unit",)):
            for k, n in (("service", 80), ("what", 180), ("approved_by", 80), ("unit", 20)):
                v.text(b, k, w, n)
            v.num(b, "credits", w, 0, 1e7)
            for k in ("date", "approved_on"):
                if not (isinstance(b.get(k), str) and engine.DAY.fullmatch(b[k])):
                    v.err(w, f"'{k}' is a day: YYYY-MM-DD")
            if isinstance(b.get("date"), str) and isinstance(b.get("approved_on"), str) and b["approved_on"] > b["date"]:
                v.err(w, "the owner's yes comes before the batch is generated: 'approved_on' is not after 'date'")
    batches = v.ids(rows, "batch")

    # ---- screens rebuilt from tokens, with the engine's blocks; environments; music
    rows = v.rows(d, "screens", "data", 1, 24)
    for s, w in rows:
        if v.obj(s, w, ("id", "frame", "blocks")):
            v.enum(s, "frame", w, FILM_FRAMES)
            known = engine.check_blocks(s.get("blocks"), v, w)

            def bare(blocks, w=w):
                for b in blocks if isinstance(blocks, list) else []:
                    if isinstance(b, dict) and b.get("type") in ("image", "modal"):
                        v.err(w, f"a {b['type']} block is not drawn in a film: the interface is rebuilt from the product's tokens, block by block")
                    if isinstance(b, dict):
                        bare(b.get("blocks"))
            bare(s.get("blocks"))
            s["_ids"] = known
    screens = v.ids(rows, "screen")
    rows = v.rows(d, "environments", "data", 1, 12)
    for e, w in rows:
        if v.obj(e, w, ("id", "file", "kind", "source", "captured"), ("batch", "alt")):
            if not (isinstance(e.get("file"), str) and engine.ASSET_FILE.fullmatch(e["file"]) and ".." not in e["file"]):
                v.err(w, "'file' is the name of one file inside the assets folder")
            v.enum(e, "kind", w, ENV_KINDS)
            v.text(e, "source", w, 180)
            v.text(e, "alt", w, 140)
            if not (isinstance(e.get("captured"), str) and engine.MONTH.fullmatch(e["captured"])):
                v.err(w, "'captured' is the date the image was taken or generated: YYYY-MM or YYYY-MM-DD")
            video = isinstance(e.get("file"), str) and e["file"].lower().endswith(VIDEO_EXT)
            if e.get("kind") == "recording" and not video:
                v.err(w, "a recording is footage: a still image is a photo or a rendering")
            if e.get("kind") == "photo" and video:
                v.err(w, "footage is a recording the owner supplied, or a rendering")
            if e.get("kind") == "rendering":
                if not v.ref(e, "batch", w, batches, "batch") and "batch" not in e:
                    v.err(w, "a generated image names its 'batch': the service, the cost, and the owner's yes for that batch")
            elif "batch" in e:
                v.err(w, "only a rendering comes from a batch of a media generation service")
    envs = v.ids(rows, "environment")
    mu = d.get("music")
    if mu is not None and v.obj(mu, "music", ("file", "title", "licence", "source", "checked"), ("fade_in", "fade_out", "batch")):
        if not (isinstance(mu.get("file"), str) and engine.ASSET_FILE.fullmatch(mu["file"]) and mu["file"].lower().endswith(AUDIO_EXT)):
            v.err("music", f"'file' is one audio file in the assets folder ({', '.join(AUDIO_EXT)})")
        v.text(mu, "title", "music", 120)
        v.text(mu, "licence", "music", 180)
        v.sourced(mu, "music", need=True)
        v.num(mu, "fade_in", "music", 0, 5)
        v.num(mu, "fade_out", "music", .5, 8)
        v.ref(mu, "batch", "music", batches, "batch")
    en = d.get("end", {})
    logo_s, end_s = 1.6, 4.0
    if v.obj(en, "end", (), ("logo_seconds", "seconds")):
        logo_s = en["logo_seconds"] if v.num(en, "logo_seconds", "end", .8, 3) else logo_s
        end_s = en["seconds"] if v.num(en, "seconds", "end", 2.5, 8) else end_s
        if end_s - logo_s < LOGO_HOLD - 1e-9:
            v.err("end", f"the closing is {end_s:g} s and the logo takes {logo_s:g} s: the complete logo is held for at least {LOGO_HOLD:g} s, so that no cut ends before it")

    # ---- the scene library
    rows = v.rows(d, "scenes", "data", 2, 24)
    for s, w in rows:
        if not v.obj(s, w, ("id", "seconds", "sees"), ("text", "usp", "features", "interface", "environment", "source", "checked", "basis")):
            continue
        v.num(s, "seconds", w, 2, 20)
        v.text(s, "sees", w, 180)
        v.ref(s, "usp", w, usps, "USP")
        v.ref(s, "environment", w, envs, "environment")
        s["_figure_ok"] = v.sourced(s, w)
        fl = s.get("features", [])
        if not isinstance(fl, list) or len(fl) > 6 or any(not isinstance(x, str) or x not in features for x in fl) or len(set(fl)) != len(fl):
            v.err(w, "'features' is the list of the ids of the features this scene shows, each one in 'features'")
            fl = []
        s["_states"] = [features[x].get("state") for x in fl]
        if "interface" in s and "environment" in s:
            v.err(w, "a scene shows an interface or an environment beside its sentence, never one over the other")
        if "interface" in s:
            s["_use"] = check_interface(v, s["interface"], w + ".interface", screens, s["seconds"] if isinstance(s.get("seconds"), (int, float)) else 0)
            if not fl:
                v.err(w, "a scene that shows an interface names the features on it: their state decides the stamp")
        if "text" in s:
            s["_text"] = lang_text(v, s, "text", w, langs)
    scenes = v.ids(rows, "scene")

    # ---- the films: one per audience, scenes in the order of what that audience values
    lo_scenes = 2 if tiny else SCENES[0]
    rows = v.rows(d, "films", "data", 1, 6)
    for f, w in rows:
        if not v.obj(f, w, ("id", "audience", "sentence", "pains", "scenes", "cta", "contact")):
            continue
        if v.obj(f.get("audience"), w + ".audience", ("name", "icp")):
            v.text(f["audience"], "name", w + ".audience", 80)
            v.text(f["audience"], "icp", w + ".audience", 40)
        sentence = lang_text(v, f, "sentence", w, langs, 200)
        cta = lang_text(v, f, "cta", w, langs, 90)
        for g, t in cta.items():
            if len(t.split()) > 12:
                v.err(w, f"'cta' in {g} is one line of at most 12 words")
        v.text(f, "contact", w, 60)
        prow = v.rows(f, "pains", w, 1, 5)
        for p, pw in prow:
            if v.obj(p, pw, ("id", "rank", "text", "source", "checked")):
                v.num(p, "rank", pw, 1, 5, whole=True)
                v.text(p, "text", pw, 200)
                v.sourced(p, pw, need=True)
        pains = v.ids(prow, "pain")
        seq, seen, last_rank, bare_scenes, t = [], set(), 0, 0, 0.0
        srow = v.rows(f, "scenes", w, lo_scenes, SCENES[1])
        for i, (e, ew) in enumerate(srow):
            if not v.obj(e, ew, ("scene",), ("pain", "text")) or not v.ref(e, "scene", ew, scenes, "scene"):
                continue
            s = scenes[e["scene"]]
            if e["scene"] in seen:
                v.err(ew, "this scene is already in the film")
            seen.add(e["scene"])
            text = lang_text(v, e, "text", ew, langs) if "text" in e else s.get("_text", {})
            if not text:
                v.err(ew, "the scene has no sentence: 'text' on the scene, or here for this audience")
            secs = s["seconds"] if isinstance(s.get("seconds"), (int, float)) and not isinstance(s.get("seconds"), bool) else 0
            for g, tx in text.items():
                n = check_sentence(v, tx, ew, g)
                need = TEXT_IN + n * WORD_STEP + WORD_RISE + READ + EXIT
                if secs and secs < need - 1e-9:
                    v.err(ew, f"the sentence in {g} is {n} words and arrives word by word: the scene needs {need:.1f} s to let it be read, it has {secs:g}")
                if engine.FIGURE.search(tx) and not s.get("_figure_ok"):
                    v.err(ew, f"the text in {g} holds a figure with no source: add 'source' and 'checked' on the scene, or 'basis' estimate or simulated")
            rank = None
            if v.ref(e, "pain", ew, pains, "pain"):
                rank = pains[e["pain"]].get("rank")
                if isinstance(rank, int) and rank < last_rank:
                    v.err(ew, f"answers the pain ranked {rank} after a pain ranked {last_rank}: scenes go in the order of what this audience values, not in the order of the product")
                last_rank = rank if isinstance(rank, int) else last_rank
            elif "pain" not in e:
                bare_scenes += 1
                if i == 0:
                    v.err(ew, "the first scene is the hook: it names the pain of this audience")
            if i > 0 and "usp" not in s:
                v.err(ew, "every scene after the hook names the USP it shows ('usp' on the scene)")
            word = stamp_of(s.get("_states", []))
            if word and "unreleased features" in no_show:
                v.err(ew, f"shows a feature that is not released ({word}) and the brief bars features not released: the scene leaves the film")
            if "9:16" in [a for _, a in formats] and isinstance(s.get("_use"), dict) and s["_use"].get("main", {}).get("frame") == "desktop" and "portrait" not in s["_use"]:
                v.err(ew, "a desktop screen in 9:16 needs its own stage, recomposed for the tall frame ('interface.portrait'): the 16:9 stage is never scaled down")
            seq.append({"id": e["scene"], "t0": round(t, 4), "t1": round(t + secs, 4), "seconds": secs, "usp": s.get("usp"), "pain": e.get("pain"), "rank": rank,
                        "text": text, "stamp": word, "features": list(s.get("features", [])) if isinstance(s.get("features"), list) else [], "sees": s.get("sees")})
            t += secs
        if bare_scenes > 1:
            v.err(w, f"{bare_scenes} scenes answer no pain: at most one scene of a film may stand without a pain")
        total = t + end_s
        if "film" in dur and abs(total - dur["film"]) > 2:
            v.err(w, f"the film is {total:g} s ({t:g} of scenes, {end_s:g} of closing) and the brief asks for {dur['film']:g}: within 2 s of it")
        if not tiny and not FILM_S[0] <= total <= FILM_S[1]:
            v.err(w, f"a film is {FILM_S[0]} to {FILM_S[1]} seconds: this one is {total:g}")
        clips = {}
        if any(p == "clip" for p, _ in formats):
            for u in [x for x in dict.fromkeys(sc["usp"] for sc in seq) if x]:
                ids = [sc["id"] for sc in seq if sc["usp"] == u]
                secs = sum(sc["seconds"] for sc in seq if sc["usp"] == u) + (end_s - logo_s)
                clips[u] = {"scenes": ids, "seconds": round(secs, 4)}
                if "clip" in dur and secs > dur["clip"] + .5:
                    v.err(w, f"the clip of USP {u} is {secs:g} s ({', '.join(ids)}, then the closing from the complete logo) and the brief asks for {dur['clip']:g}: "
                             "shorten its scenes, the closing is never cut")
                if secs < CLIP_S[0]:
                    v.err(w, f"the clip of USP {u} is {secs:g} s: a clip is {CLIP_S[0]} to {CLIP_S[1]} seconds")
        gen = sorted({scenes[sc["id"]]["environment"] for sc in seq if isinstance(scenes[sc["id"]].get("environment"), str)
                      and isinstance(envs.get(scenes[sc["id"]]["environment"]), dict) and envs[scenes[sc["id"]]["environment"]].get("kind") == "rendering"})
        if isinstance(f.get("id"), str):
            plan["films"][f["id"]] = {"scenes": seq, "end": {"t0": round(t, 4), "t1": round(total, 4)}, "duration": round(total, 4), "logo_at": round(t + logo_s, 4),
                                      "logo_seconds": logo_s, "clips": clips, "generated": gen, "sentence": sentence, "cta": cta, "contact": f.get("contact"),
                                      "audience": f.get("audience") if isinstance(f.get("audience"), dict) else {}, "pains": pains}
    v.ids(rows, "film")
    people = [fp["audience"].get("name") for fp in plan["films"].values()]
    if len(set(people)) != len(people):
        v.err("films", "two films name the same audience: one film per audience, and one audience per film")

    # ---- words: the names of the brand system, what the brief bars
    shown = [("product.name", d["product"].get("name"))] if isinstance(d.get("product"), dict) else []
    for sid, s in scenes.items():
        shown += [(f"scene {sid}, text in {g}", t) for g, t in s.get("_text", {}).items()]
    for fid, fp in plan["films"].items():
        shown += [(f"film {fid}, scene {sc['id']}, text in {g}", t) for sc in fp["scenes"] for g, t in sc["text"].items()]
        shown += [(f"film {fid}, cta in {g}", t) for g, t in fp["cta"].items()] + [(f"film {fid}, contact", fp["contact"])]
    for sid, s in screens.items():
        shown += [(f"screen {sid}", t) for t in block_texts(s.get("blocks"))]
    for s in scenes.values():
        for st in (s.get("interface", {}).get("steps", []) if isinstance(s.get("interface"), dict) else []):
            if isinstance(st, dict):
                shown += [(f"scene {s.get('id')}, typed text", st["type"]["text"])] if isinstance(st.get("type"), dict) and isinstance(st["type"].get("text"), str) else []
                shown += [(f"scene {s.get('id')}, a patch", val) for pt in st.get("patch", []) if isinstance(pt, dict) and isinstance(pt.get("set"), dict)
                          for val in pt["set"].values() if isinstance(val, str)] if isinstance(st.get("patch"), list) else []
    for where, t in shown:
        if not isinstance(t, str):
            continue
        for bad in misspelt(t, names):
            v.err(where, f"writes '{safe(bad, 60)}': the brand system writes '{safe(names[0] if len(names) == 1 else ' / '.join(names), 80)}'")
        if "prices" in no_show and MONEY.search(t):
            v.err(where, f"holds an amount of money ('{safe(MONEY.search(t).group(0), 30)}') and the brief bars prices")
        for x in forbidden:
            if x.casefold() in t.casefold():
                v.err(where, f"holds '{safe(x, 60)}', which the brief bars")
    plan["names"], plan["no_show"], plan["forbidden"] = names, no_show, forbidden

    # ---- the gate: the outline, approved by the owner, unchanged since
    plan["digest"] = hashlib.sha256(json.dumps(outline_of(d, plan), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    o = d.get("outline")
    if o is None:
        if gate:
            v.err("outline", "the outline is not approved: print it with --outline, show it to the owner, and record the yes ('approved_by', 'approved_on', 'digest'). No render starts before that")
    elif v.obj(o, "outline", ("approved_by", "approved_on", "digest")):
        v.text(o, "approved_by", "outline", 80)
        if not (isinstance(o.get("approved_on"), str) and engine.DAY.fullmatch(o["approved_on"])) or o["approved_on"] > today.isoformat():
            v.err("outline", "'approved_on' is the day the owner said yes: YYYY-MM-DD, not after today")
        dg = o.get("digest")
        if gate and not (isinstance(dg, str) and len(dg) >= 16 and plan["digest"].startswith(dg)):
            v.err("outline", f"the outline changed after it was approved (approved {safe(dg, 16)}, now {plan['digest'][:16]}): show it again and record the new yes")
    for x in list(screens.values()) + list(scenes.values()):
        for k in [k for k in x if k.startswith("_")]:
            x.setdefault("\0", {})[k] = x.pop(k)               # what the reader learned is kept apart from the data
    return v, plan


def learned(x: dict, k: str, default=None):
    return x.get("\0", {}).get(k, default)


def outline_of(d: dict, plan: dict) -> dict:
    """What the owner approves, and nothing else: a change to any of it changes the digest. The date a state was read is
    not in it (reading it again is not a new outline); the state is (a new state moves a stamp)."""
    states = {f.get("id"): f.get("state") for f in d.get("features", []) if isinstance(f, dict)}
    return {"brief": {k: d.get("brief", {}).get(k) for k in ("file", "formats", "languages", "duration", "do_not_show")} if isinstance(d.get("brief"), dict) else {},
            "films": [{"id": fid, "audience": fp["audience"], "sentence": fp["sentence"], "cta": fp["cta"], "contact": fp["contact"],
                       "pains": sorted([p.get("id"), p.get("rank"), p.get("text")] for p in fp["pains"].values()),
                       "scenes": [[sc["id"], sc["seconds"], sc["sees"], sc["text"], sc["usp"], sc["pain"], sorted([x, states.get(x)] for x in sc["features"]), sc["stamp"]] for sc in fp["scenes"]],
                       "closing": [fp["end"]["t1"] - fp["end"]["t0"], fp["logo_seconds"]], "generated images": bool(fp["generated"])} for fid, fp in sorted(plan["films"].items())],
            "usps": sorted([u.get("id"), u.get("text")] for u in d.get("usps", []) if isinstance(u, dict))}


def stage_of(scene: dict, aspect: str) -> str | None:
    """Which stage a scene uses in a format: its own, or the one recomposed for the tall frame."""
    use = learned(scene, "_use")
    if not isinstance(use, dict) or not use:
        return None
    return "portrait" if aspect == "9:16" and "portrait" in use else "main"


def outline_md(d: dict, plan: dict) -> str:
    """The outline as one table per film, in the words of the data. This is what the owner reads and approves."""
    cell = lambda s: safe(str(s if s is not None else ""), 220).replace("|", "/").replace("\n", " ")
    feats = {f["id"]: f for f in d["features"]}
    usps = {u["id"]: u for u in d["usps"]}
    scenes = {s["id"]: s for s in d["scenes"]}
    bf, L = d["brief"], [f"# Outline: {cell(d['product']['name'])}", ""]
    L += [f"Brief: {cell(bf['file'])}, status {bf['status']}, read on {bf['read_on']}. Channel: {cell(bf['channel'])}.",
          f"Formats: {', '.join(p + ' ' + a for p, a in plan['formats'])}. Languages: {', '.join(plan['langs'])}. "
          f"Duration: film {bf['duration']['film']:g} s" + (f", clip {bf['duration']['clip']:g} s" if 'clip' in bf['duration'] else "") + ".",
          f"Do not show: {', '.join(plan['no_show']) or 'nothing barred'}" + (f" ({', '.join(cell(x) for x in plan['forbidden'])})" if plan["forbidden"] else "") + ".", ""]
    for fid, fp in plan["films"].items():
        L += [f"## Film {cell(fid)}: {cell(fp['audience'].get('name'))} ({cell(fp['audience'].get('icp'))})", ""]
        L += [f"Sentence to leave ({g}): {cell(t)}" for g, t in fp["sentence"].items()]
        L += [f"Pain {p['rank']} ({cell(p['id'])}): {cell(p['text'])} [{cell(p['source'])}, {p['checked']}]" for p in sorted(fp["pains"].values(), key=lambda p: p["rank"])]
        L += [f"Closing: logo, then ({g}) {cell(t)}, {cell(fp['contact'])}" for g, t in fp["cta"].items()]
        L += [f"Total: {fp['duration']:g} s. Generated environment images: {'yes, credited once on the closing' if fp['generated'] else 'none'}.", "",
              "| # | Seconds | What is seen | On-screen text | USP shown | Pain answered | Feature, state, read on, source | Stamp |", "|---|---|---|---|---|---|---|---|"]
        for i, sc in enumerate(fp["scenes"], 1):
            fs = "; ".join(f"{cell(x)}: {feats[x]['state']}{', ' + cell(feats[x]['release']) if 'release' in feats[x] else ''}, {feats[x]['read_on']}, {cell(feats[x]['source'])}" for x in sc["features"])
            L.append(f"| {i} {cell(sc['id'])} | {sc['t0']:g} to {sc['t1']:g} | {cell(sc['sees'])} | {' / '.join(g + ': ' + cell(t) for g, t in sc['text'].items())} | "
                     f"{cell(usps[sc['usp']]['text']) if sc['usp'] else 'none (the hook)'} | {cell(fp['pains'][sc['pain']]['text']) + ' (rank ' + str(sc['rank']) + ')' if sc['pain'] else 'none'} | "
                     f"{fs or 'no feature shown'} | {sc['stamp'] or ('none, released' if sc['features'] else 'none')} |")
        L += ["", "Layout, per scene and per format (boxes in percent of the frame: x, y, width, height):", "",
              "| Scene | Format | Caption | Beside it | Stage |", "|---|---|---|---|---|"]
        for sc in fp["scenes"]:
            s = scenes[sc["id"]]
            for a in dict.fromkeys(a for _, a in plan["formats"]):
                media = "interface" if "interface" in s else "environment" if "environment" in s else None
                st = stage_of(s, a)
                frame = learned(s, "_use", {}).get(st, {}).get("frame") if st else None
                L.append(f"| {cell(sc['id'])} | {a} | {', '.join(f'{x:g}' for x in LAYOUT[a]['caption' if media else 'solo'])} | "
                         f"{media + ' at ' + ', '.join(f'{x:g}' for x in LAYOUT[a]['media']) if media else 'nothing: the sentence alone'} | "
                         f"{(frame + (', recomposed for the tall frame' if st == 'portrait' else '')) if frame else 'none'} |")
        if fp["clips"]:
            L += ["", "Clips, one per USP, cut from this film, each ending on the closing from the complete logo:", ""]
            L += [f"- {cell(u)} ({cell(usps[u]['text'])}): scenes {', '.join(c['scenes'])}, {c['seconds']:g} s" for u, c in fp["clips"].items()]
        L.append("")
    o = d.get("outline")
    L += [f"Digest of this outline: {plan['digest']}",
          f"Approved by {cell(o['approved_by'])} on {o['approved_on']}." if isinstance(o, dict) and plan["digest"].startswith(str(o.get("digest")))
          else "Not approved yet: the owner's yes is recorded in the data as 'outline' (approved_by, approved_on, digest). No render starts before that.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- the brief, read by name

def read_brief(path: Path) -> dict:
    """The fields of a campaign brief, by name: a .docx whose body is one two-column table, or the same table in Markdown."""
    fresh(path, "the brief")
    if not path.is_file() or path.stat().st_size > MAX_BRIEF:
        stop(f"the brief is a file on disk under {MAX_BRIEF // 1_000_000} MB: {path}")
    rows = []
    if path.suffix.lower() == ".docx":
        try:
            with zipfile.ZipFile(path) as z:
                info = z.getinfo("word/document.xml")
                if info.file_size > MAX_BRIEF * 4:
                    stop("the brief's document is larger than a one-page brief can be")
                raw = z.read(info)
        except (zipfile.BadZipFile, KeyError, OSError):
            stop(f"the brief is not a readable .docx: {path}")
        if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:       # no declaration, so no entity to expand and nothing external to fetch: the standard parser is then safe
            stop("the brief declares a document type or entities: it is not read")
        W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        try:
            root = ElementTree.fromstring(raw)
        except ElementTree.ParseError:
            stop(f"the brief is not a readable .docx: {path}")

        def para(p):
            return "".join(x.text or "" if x.tag == W + "t" else "\n" if x.tag in (W + "br", W + "cr") else "\t" if x.tag == W + "tab" else "" for x in p.iter())
        for tr in root.iter(W + "tr"):
            cells = ["\n".join(para(p) for p in tc.iter(W + "p")).strip() for tc in tr.findall(W + "tc")]
            if len(cells) >= 2:
                rows.append((cells[0], cells[1]))
    elif path.suffix.lower() in (".md", ".txt"):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip().startswith("|"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 2 and not set(cells[0]) <= set("-: "):
                    rows.append((cells[0].strip("`* "), re.sub(r"<br\s*/?>", "\n", cells[1])))
    else:
        stop("the brief is read from a .docx, or from the same two-column table exported as .md")
    return {k: val for k, val in rows}


def per_audience(value: str, names: list) -> dict:
    """A field of a brief with several audiences holds one `audience: value` line per audience. One value serves them all."""
    out = {}
    for line in value.splitlines():
        for n in names:
            m = re.match(re.escape(n) + r"\s*(?:\([^)]*\))?\s*:\s*(.+)", line.strip(), re.I)
            if m:
                out[n] = m.group(1).strip()
    return out or {n: value.strip() for n in names}


def brief_pieces(value: str, number: str | None = None) -> list:
    out, piece = [], None
    for seg in re.split(r"[,;\n]", value):
        seg = re.sub(r"^[^:]{1,60}:\s", "", seg.strip()) if re.match(r"^[^:]{1,60}:\s", seg.strip()) and not re.match(r"^\s*\d", seg) else seg
        piece = "film" if re.search(r"\bfilms?\b", seg, re.I) else "clip" if re.search(r"\bclips?\b", seg, re.I) else piece
        if number:
            out += [(piece, float(x)) for x in re.findall(number, seg, re.I) if piece]
        else:
            out += [(piece, a) for a in re.findall(r"(?<![\d:])(16:9|1:1|4:5|9:16)(?![\d:])", seg) if piece]
    return out


def brief_langs(value: str, mine: list) -> list:
    """The languages a brief names: a list of codes (it, de), or names in prose (Italian, tedesco). In prose a two-letter
    word is a word, never a code, except the code of a language this engine has no name for and the data carries."""
    tokens = re.findall(r"[^\W\d_]+", value.casefold())
    if tokens and all(len(t) <= 3 for t in tokens):
        return sorted({g for g in list(LANG_NAMES) + list(mine) if g.split("-")[0] in tokens})
    return sorted({g for g, ns in LANG_NAMES.items() if set(tokens) & set(ns[1:])} | {g for g in mine if g.split("-")[0] not in LANG_NAMES and g.split("-")[0] in tokens})


# What a brief bars, in the words an owner writes it in: English, Italian, German, French, Spanish.
BARRED = (("prices", r"\bpric(?:es?|ing)\b|\bprezz[oi]\b|\bpreise?\b|\bprix\b|\bprecios?\b"), ("names", r"\bnames?\b|\bnom[ei]\b|\bnamen\b|\bnoms?\b|\bnombres?\b"),
          ("group", r"\bgroup\b|\bgruppo\b|\bgruppe\b|\bgroupe\b|\bgrupo\b"), ("real data", r"\breal\b[^,;.\n]{0,30}\bdata\b|\bdati\b[^,;.\n]{0,30}\breali\b|\bechten?\b[^,;.\n]{0,30}\bdaten\b|\bdonnées\b[^,;.\n]{0,30}\bréelles\b|\bdatos\b[^,;.\n]{0,30}\breales\b"),
          ("unreleased features", r"not released|unreleased|non rilasciat|nicht veröffentlicht|non publié|no publicad"))


def check_brief(d: dict, plan: dict, fields: dict, v, gate: bool = True) -> None:
    """The data against the brief it says it serves. A field read by name and not found is a broken hand-off.
    An outline may be written from a draft brief; anything else needs it approved."""
    lack = [k for k in BRIEF_READ if k not in fields]
    if lack:
        v.err("brief file", f"has no field named {', '.join(lack)}: the film reads these by name, a renamed or merged field is a broken hand-off")
        return
    if gate and fields["Status"].strip().lower() != "approved":
        v.err("brief file", f"'Status' is {safe(fields['Status'], 20)}: a film is made from an approved brief")
    names = [fp["audience"].get("name", "") for fp in plan["films"].values()]
    sent = per_audience(fields["Sentence to leave"], names)
    norm = lambda s: re.sub(r"\s+", " ", s).strip(" .").casefold()
    for fid, fp in plan["films"].items():
        a = fp["audience"]
        if norm(a.get("name", "")) not in norm(fields["Audience"]) or norm(a.get("icp", "")) not in norm(fields["Audience"]):
            v.err("brief file", f"'Audience' does not name {safe(a.get('name'), 60)} with {safe(a.get('icp'), 20)}: film {fid} is for an audience of the brief, one film per audience")
        if norm(sent.get(a.get("name", ""), "")) not in [norm(t) for t in fp["sentence"].values()]:
            v.err("brief file", f"'Sentence to leave' for {safe(a.get('name'), 60)} is not the sentence of film {fid} in any of its languages: it is copied, not rewritten")
    said = brief_langs(fields["Languages"], plan["langs"])
    if said != sorted(plan["langs"]):
        v.err("brief file", f"'Languages' names {', '.join(said) or 'none this engine knows by name: write its code'} and the data {', '.join(sorted(plan['langs']))}: only the languages of the brief are rendered")
    said = sorted(set(brief_pieces(fields["Formats"])))
    if said != sorted(set(plan["formats"])):
        v.err("brief file", f"'Formats' names {', '.join(p + ' ' + a for p, a in said) or 'no film or clip with an aspect'} and the data "
                            f"{', '.join(p + ' ' + a for p, a in sorted(set(plan['formats'])))}: only the formats of the brief are rendered")
    said = dict(brief_pieces(fields["Duration"], r"(\d{1,3})\s*(?:s\b|sec|seconds?)"))
    mine = d["brief"]["duration"]
    if any(k in said and k in mine and said[k] != mine[k] for k in PIECES) or "film" not in said:
        v.err("brief file", f"'Duration' gives {', '.join(f'{k} {x:g} s' for k, x in said.items()) or 'no length for the film'} and the data "
                            f"{', '.join(f'{k} {x:g} s' for k, x in mine.items())}")
    low = fields["Do not show"].casefold()
    said = [k for k, pat in BARRED if re.search(pat, low)]
    lack = [k for k in said if k not in plan["no_show"]]
    if lack:
        v.err("brief file", f"'Do not show' bars {', '.join(lack)} and the data's 'do_not_show' does not")


# ---------------------------------------------------------------- the assets: fonts, images, footage, music

def one_file(folder: Path, name: str, what: str, cap: int, P: list):
    """One file of the assets folder, opened without following a link, inside the folder, under its cap."""
    p = folder / name
    try:
        if p.is_symlink() or p.resolve().parent != folder.resolve():
            P.append(f"{what}: the file is a symbolic link, or lies outside the assets folder: {safe(name)}")
            return None
        st = p.stat()
        if not p.is_file() or st.st_size > cap:
            P.append(f"{what}: {safe(name)} is not a regular file, or is over {cap // 1000} KB")
            return None
    except OSError as e:
        P.append(f"{what}: no such file in the assets folder, or it cannot be read: {safe(name)} ({safe(e.strerror or e)})")
        return None
    return p


def font_kind(b: bytes):
    return {b"wOF2": ("font/woff2", "woff2"), b"wOFF": ("font/woff", "woff"), b"OTTO": ("font/otf", "opentype"), b"\x00\x01\x00\x00": ("font/ttf", "truetype"),
            b"true": ("font/ttf", "truetype")}.get(b[:4])


def read_media(d: dict, folder: Path) -> tuple:
    """Everything the page embeds or the encoder reads, each file checked by its own bytes. Returns it with the problems."""
    A, P = {"fonts": {}, "logo": None, "images": {}, "videos": {}, "music": None}, []
    if folder.is_symlink() or not folder.is_dir():
        return A, [f"assets: the assets folder is missing, is not a folder, or is a symbolic link: {safe(folder)}. A film embeds its fonts, so it always has one"]
    for k, f in d["brand"]["fonts"].items():
        p = one_file(folder, f["file"], f"brand.fonts.{k}", MAX_FONT, P)
        if p:
            b = p.read_bytes()
            kind = font_kind(b)
            if not kind:
                P.append(f"brand.fonts.{k}: {safe(f['file'])} is not a WOFF2, a WOFF, a TrueType or an OpenType font by its own bytes")
            else:
                A["fonts"][k] = {"family": f["family"], "uri": f"data:{kind[0]};base64," + base64.b64encode(b).decode("ascii"), "format": kind[1]}
    images = {("logo", "brand.logo"): d["brand"]["logo"]["file"]} if "logo" in d["brand"] else {}
    for e in d.get("environments", []):
        if e["file"].lower().endswith(VIDEO_EXT):
            p = one_file(folder, e["file"], f"environment {e['id']}", MAX_VIDEO, P)
            if p:
                A["videos"][e["id"]] = p
        else:
            images[(e["id"], f"environment {e['id']}")] = e["file"]
    for (i, what), name in images.items():
        p = one_file(folder, name, what, engine.MAX_ASSET, P)
        if not p:
            continue
        b = p.read_bytes()
        info = engine.image_size(b)
        if info is None or not (1 <= info[1] <= engine.MAX_SIDE and 1 <= info[2] <= engine.MAX_SIDE):
            P.append(f"{what}: {safe(name)} is not a PNG, a JPEG or a WebP by its own bytes: an SVG or any other file is refused whatever its name")
            continue
        uri = {"uri": f"data:{info[0]};base64," + base64.b64encode(b).decode("ascii"), "w": info[1], "h": info[2]}
        if i == "logo":
            A["logo"] = uri
        else:
            A["images"][i] = uri
    if "music" in d:
        A["music"] = one_file(folder, d["music"]["file"], "music", MAX_AUDIO, P)
    return A, P


def keyframes(path: Path) -> tuple:
    """(frames, keyframes) of the first video stream, as the encoder's own probe counts them."""
    fp = shutil.which("ffprobe")
    if not fp:
        stop("ffprobe was not found: it comes with ffmpeg, and it is how a video is proven all-intra. Run scripts/preflight.py")
    r = run([fp, "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=flags", "-of", "csv=p=0", path], "the probe of a video")
    flags = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    return len(flags), sum(1 for x in flags if x.startswith("K"))


def intra_problem(path: Path) -> str | None:
    """A video the page seeks must be all-intra: every frame a keyframe, so that a seek lands on the exact frame."""
    n, k = keyframes(path)
    if n == 0:
        return f"{path.name}: no video frame could be read"
    if k != n:
        return f"{path.name}: {k} keyframe(s) in {n} frames. A video without dense keyframes cannot be sought to an exact frame: it is re-encoded all-intra before the page plays it"
    return None


def to_intra(src: Path, dst: Path, fps: int, w: int, h: int) -> None:
    """Re-encode footage all-intra (VP9, every frame a keyframe), at the rate of the film and the size of its pane."""
    run([shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-an",
         "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1",
         "-c:v", "libvpx-vp9", "-g", "1", "-keyint_min", "1", "-b:v", "0", "-crf", "18", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1", "-pix_fmt", "yuv420p", dst], "the all-intra encode of ambient video")


def check_cut(ranges: list, fps: int, logo_at: float, duration: float) -> str | None:
    """A clip ends on the closing, taken from the moment the logo is complete and held: never cut before it."""
    if not ranges:
        return "the cut holds no frame"
    a, b = ranges[-1]
    total = round(duration * fps)
    if b < total:
        return f"the cut ends at {b / fps:.2f} s and the film at {duration:g}: a clip keeps the closing to its last frame"
    if a / fps < logo_at - 1e-9:
        return f"the ending is taken from {a / fps:.2f} s and the logo is complete at {logo_at:g}: a clip takes its ending from the complete logo"
    if (b - a) / fps < LOGO_HOLD - 1.0 / fps - 1e-9:
        return f"the complete logo is held for {(b - a) / fps:.2f} s: at least {LOGO_HOLD:g}"
    for x, y in ranges[:-1]:
        if y > round(logo_at * fps) and x < a:
            return f"the cut runs through the logo while it is still drawing ({x / fps:.2f} to {y / fps:.2f} s)"
    return None


def loudness(path: Path) -> float | None:
    """Integrated loudness of a file's audio in LUFS, measured by the encoder's EBU R128 scanner."""
    r = run([shutil.which("ffmpeg"), "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=framelog=verbose", "-f", "null", "-"], "the loudness measure", quiet=True)
    m = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", r.stderr)
    return float(m[-1]) if m else None


def audio_args(music: Path, seconds: float, fade_in: float, fade_out: float) -> list:
    """Music for one file: trimmed, faded in and out, then normalised to -16 LUFS in two passes (measured, then applied)."""
    fade_out = min(fade_out, seconds / 3)
    chain = f"atrim=0:{seconds:.4f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d={fade_in:.3f},afade=t=out:st={seconds - fade_out:.4f}:d={fade_out:.3f}"
    norm = f"loudnorm=I={LUFS:g}:TP=-1.5:LRA=11"
    r = run([shutil.which("ffmpeg"), "-hide_banner", "-nostats", "-stream_loop", "-1", "-i", music, "-vn", "-af", f"{chain},{norm}:print_format=json", "-t", f"{seconds:.4f}", "-f", "null", "-"],
            "the first loudness pass")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if m:
        try:
            x = json.loads(m.group(0))
            if all(k in x for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")) and "inf" not in str(x.values()):
                norm += f":measured_I={x['input_i']}:measured_TP={x['input_tp']}:measured_LRA={x['input_lra']}:measured_thresh={x['input_thresh']}:offset={x['target_offset']}:linear=true"
        except ValueError:
            pass
    return ["-stream_loop", "-1", "-i", str(music)], f"[1:a]{chain},{norm},aresample=48000[a]"


# ---------------------------------------------------------------- the page

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:var(--paper);overflow:hidden}
body{font-family:"__TEXT__";font-weight:400;font-synthesis:none;color:var(--ink);-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;font-size:12px;line-height:1.3}
#frame{position:relative;overflow:hidden;background:var(--paper)}
.scene{position:absolute;left:0;top:0;width:100%;height:100%;display:none;background:var(--paper)}
[hidden]{display:none!important}
.cap,.media,.eb{position:absolute}
.cap{display:flex;align-items:center}
.a-16x9 .cap.solo,.eb{justify-content:center;text-align:center}
.cap.solo{text-align:center}
.cap.solo .say{margin:0 auto}
.say{font-family:"__DISPLAY__";line-height:1.14;letter-spacing:-.012em;width:100%}
.w,.lt{display:inline-block;white-space:pre}
.media{border-radius:var(--radius);overflow:hidden}
.media.env{border-radius:calc(var(--radius) + 4px);background:var(--surface)}
.media.env img,.media.env video{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;display:block}
.cam{position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:50% 50%}
.dev{position:absolute;background:var(--surface);border:1px solid rgba(var(--ink-c),.16);overflow:hidden;display:flex;flex-direction:column}
.dev.desktop,.dev.panel{left:0;top:0;width:100%;height:100%;border-radius:var(--radius)}
.dev.phone{top:0;bottom:0;left:0;right:0;margin:auto;height:100%;aspect-ratio:9/18.5;max-width:100%;border-radius:26px;border:1.5px solid rgba(var(--ink-c),.3)}
.chrome{flex:none;height:1.9em;display:flex;align-items:center;gap:.42em;padding:0 .85em;font-size:var(--ui);border-bottom:1px solid rgba(var(--ink-c),.12)}
.chrome i{width:.6em;height:.6em;border-radius:50%;background:rgba(var(--ink-c),.2)}
.scr{flex:1;min-height:0;padding:1.2em 1.3em;display:flex;flex-direction:column;gap:.85em;font-size:var(--ui)}
.dev.phone .scr{padding:2em 1.1em 1.1em}
.b{position:relative;flex:none;min-width:0;color:var(--ink)}
.b small,.b .ph{color:var(--muted)}
.b small{display:block;font-size:.84em}
.b b{font-weight:400;font-size:1.08em}
.b.t-accent,.b.t-accent b{color:var(--accent)}
.b.t-dim{opacity:.55}
.bar{display:flex;align-items:center;gap:.7em;padding-bottom:.7em;border-bottom:1px solid rgba(var(--ink-c),.12)}
.bar b{flex:1;font-size:1.16em}
.bar em{font-style:normal;color:var(--accent)}
.bk{width:7px;height:7px;border-left:1.5px solid var(--ink);border-bottom:1.5px solid var(--ink);transform:rotate(45deg);margin:0 2px 0 3px}
.ttl b{display:block;font-family:"__DISPLAY__";font-size:1.5em;line-height:1.15}
.bars i{display:block;height:.6em;margin:.42em 0;border-radius:4px;background:rgba(var(--ink-c),.12)}
.bars i:last-child{width:62%}
.list{border:1px solid rgba(var(--ink-c),.12);border-radius:var(--radius)}
.row{display:flex;align-items:center;gap:.75em;padding:.6em .85em}
.row + .row{border-top:1px solid rgba(var(--ink-c),.1)}
.row .av{flex:none;width:1.7em;height:1.7em;border-radius:50%;background:rgba(var(--ink-c),.14)}
.row .rt{flex:1;min-width:0}
.row em{font-style:normal}
.row.t-accent em{color:var(--accent)}
.row.t-dim{opacity:.55}
.card{border:1px solid rgba(var(--ink-c),.14);border-radius:var(--radius);padding:.85em 1em;display:flex;flex-direction:column;gap:.6em}
.btn{align-self:flex-start;min-width:6em;min-height:2.2em;padding:.45em 1.2em;border-radius:var(--radius);text-align:center}
.btn.primary{background:var(--accent);color:var(--accent-ink)}
.btn.ghost{border:1px solid rgba(var(--ink-c),.3)}
.chips{display:flex;gap:.5em;flex-wrap:wrap}
.chips span{min-width:2.8em;min-height:1.7em;padding:.25em .85em;border-radius:99px;border:1px solid rgba(var(--ink-c),.2)}
.chips span.on{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.chips.tabs{gap:1.2em;border-bottom:1px solid rgba(var(--ink-c),.12)}
.chips.tabs span{border:0;border-radius:0;padding:.25em 0 .5em;color:var(--muted)}
.chips.tabs span.on{background:none;color:var(--ink);border-bottom:2px solid var(--accent)}
.inp .fld{display:block;min-height:2.3em;margin-top:.25em;padding:.5em .85em;border:1px solid rgba(var(--ink-c),.24);border-radius:var(--radius)}
.tog{display:flex;align-items:center;justify-content:space-between;gap:10px}
.sw{flex:none;width:30px;height:17px;border-radius:9px;background:rgba(var(--ink-c),.2);position:relative}
.sw:after{content:"";position:absolute;left:2px;top:2px;width:13px;height:13px;border-radius:50%;background:var(--surface)}
.sw.on{background:var(--accent)}
.sw.on:after{left:15px}
.fig b{display:block;font-family:"__DISPLAY__";font-size:2em;line-height:1.1}
.plot{display:flex;align-items:flex-end;gap:.35em;height:4.6em;margin-top:.4em}
.plot i{flex:1;min-height:2px;border-radius:2px 2px 0 0;background:rgba(var(--ink-c),.2)}
.plot i:last-child{background:var(--accent)}
.plot svg{width:100%;height:100%;overflow:visible}
.plot polyline{fill:none;stroke:var(--accent);stroke-width:2;vector-effect:non-scaling-stroke}
.toast{align-self:flex-start;padding:.5em 1em;border-radius:var(--radius);background:var(--ink);color:var(--paper)}
.cur{position:absolute;left:0;top:0;z-index:5;pointer-events:none;opacity:0}
.cur svg{display:block;width:16px;height:22px;overflow:visible}
.cur polygon{fill:var(--ink);stroke:var(--paper);stroke-width:1.2}
.cur.touch{width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;background:rgba(var(--ink-c),.55);border:1.5px solid var(--paper)}
.rip{position:absolute;left:0;top:0;z-index:4;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;border:1.5px solid var(--accent);opacity:0;pointer-events:none}
/* The stamp of a feature that is not released. It is drawn by the engine on every frame of the scene, never faded, never moved by the data. */
.stp{position:absolute;z-index:9;display:inline-flex;align-items:center;height:22px;padding:0 9px;border:1.5px solid var(--ink);border-radius:4px;background:var(--paper);color:var(--ink);
font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;white-space:nowrap}
.stp.concept{border-style:dashed}
.eb{display:flex;align-items:center}
.eb p{max-width:100%}
.logo p{display:flex;align-items:center;gap:.3em;white-space:nowrap;max-width:none;font-family:"__DISPLAY__";letter-spacing:-.02em;line-height:1.1}
.logo img{display:block;height:1.25em;width:auto;flex:none}
.wm{display:inline-block;white-space:nowrap}
.contact,.credit{color:var(--muted)}
"""

JS = r"""
(function(){
"use strict";
var P = JSON.parse(document.getElementById("plan").textContent), frame = document.getElementById("frame");
var scenes = [].slice.call(document.querySelectorAll(".scene")), state = {t: 0, logo: 0, lost: []}, FIT = [], keep = [];
function clamp(x){ return x < 0 ? 0 : x > 1 ? 1 : x; }
function inout(x){ x = clamp(x); return x < .5 ? 4*x*x*x : 1 - Math.pow(-2*x + 2, 3)/2; }
function out(x){ x = clamp(x); return 1 - Math.pow(1 - x, 3); }
function all(e, q){ return [].slice.call(e.querySelectorAll(q)); }
function lines(say){ var tops = {}, most = 0, n = 0; all(say, ".w").forEach(function(w){ var k = w.offsetTop; tops[k] = (tops[k] || 0) + 1; }); Object.keys(tops).forEach(function(k){ n++; most = Math.max(most, tops[k]); }); return [n, most]; }
/* Type that fits its box: the largest size, from the format's largest to its smallest, at which the sentence stays inside
   the box with at most P.line_words words on a line (the measure is narrowed before the type is made smaller). Where
   none fits, the smallest is kept and the audit says so. */
function fit(){
  scenes.forEach(function(sc, i){
    sc.style.display = "block"; sc.style.visibility = "hidden";
    all(sc, "[data-fit]").forEach(function(box){
      var say = box.firstElementChild, mm = box.getAttribute("data-fit").split(",").map(Number), size, ok = false, ln = [0, 0], cap = say.classList.contains("say"), ws = cap ? [100, 88, 76, 64, 52] : [0], k;
      for (size = mm[0]; size >= mm[1] && !ok; size -= 1){
        say.style.fontSize = size + "px";
        for (k = 0; k < ws.length && !ok; k++){
          if (cap) say.style.width = ws[k] + "%"; ln = lines(say);
          ok = say.offsetHeight <= box.clientHeight && say.scrollWidth <= box.clientWidth && ln[1] <= P.line_words;
        }
      }
      size = ok ? size + 1 : mm[1];
      if (!ok){ say.style.fontSize = size + "px"; if (cap) say.style.width = "100%"; ln = lines(say); }
      FIT.push({scene: P.scenes[i].id, what: box.className, size: size, lines: ln[0], words: ln[1], over: !ok});
    });
    all(sc, "[data-id]").forEach(function(b){ var t = {}; all(b, "[data-k]").forEach(function(e){ if (e.closest("[data-id]") === b) t[e.getAttribute("data-k")] = [e, e.textContent, e.className]; });
      keep.push({scene: i, el: b, hidden: b.hidden, texts: t, kids: all(b, ".sw, .chips span").map(function(e){ return [e, e.className]; })}); });
    sc.style.visibility = ""; sc.style.display = "none";
  });
}
function block(sc, id){ return sc.querySelector('.dev [data-id="' + id + '"]'); }
function centre(sc, cam, to){
  var dev = sc.querySelector(".dev"), c = cam.getBoundingClientRect(), r, e;
  if (typeof to === "string"){ e = block(sc, to); if (!e || !e.getClientRects().length) return null; r = e.getBoundingClientRect(); return [r.left - c.left + r.width/2, r.top - c.top + r.height/2]; }
  r = dev.getBoundingClientRect(); return [r.left - c.left + r.width*to.x/100, r.top - c.top + r.height*to.y/100];
}
function video(v, u){
  var tt = Math.max(0, Math.min((Math.floor(u*P.fps + 1e-6) + .5)/P.fps, (v.duration || 0) - .5/P.fps));
  return new Promise(function(res){
    if (Math.abs(v.currentTime - tt) < 1e-5 && v.readyState >= 2 && !v.seeking){ res(); return; }
    v.addEventListener("seeked", function h(){ v.removeEventListener("seeked", h); res(); }); v.currentTime = tt;
  });
}
function drawScene(sc, i, S, u, L, jobs){
  var exit = clamp((L - u)/P.exit), ws = all(sc, ".w"), media = sc.querySelector(".media"), k, p;
  for (k = 0; k < ws.length; k++){ p = out((u - P.text_in - k*P.word_step)/P.word_rise); ws[k].style.opacity = (p*exit).toFixed(4); ws[k].style.transform = "translateY(" + ((1 - p)*.35).toFixed(4) + "em)"; }
  if (media){ p = out((u - P.media_in)/P.media_rise); media.style.opacity = (p*exit).toFixed(4); media.style.transform = "translateY(" + ((1 - p)*10).toFixed(3) + "px)"; }
  all(sc, "video").forEach(function(v){ jobs.push(video(v, u)); });
  var cam = sc.querySelector(".cam"); if (!cam) return;
  cam.style.transform = "none";
  keep.forEach(function(b){ if (b.scene !== i) return; b.el.hidden = b.hidden; Object.keys(b.texts).forEach(function(key){ b.texts[key][0].textContent = b.texts[key][1]; b.texts[key][0].className = b.texts[key][2]; });
    b.kids.forEach(function(x){ x[0].className = x[1]; }); });
  var steps = S.steps || [], cur = sc.querySelector(".cur"), rip = sc.querySelector(".rip"), seen = [], z = 1, o = null, here = null;
  steps.forEach(function(st){
    if (st.t > u + 1e-9) return;
    (st.patch || []).forEach(function(pt){ var b = block(sc, pt.id), e; if (!b) return;
      Object.keys(pt.set).forEach(function(key){ var val = pt.set[key];
        if (key === "hidden") b.hidden = val;
        else if (key === "on"){ e = b.querySelector(".sw"); if (e) e.className = "sw" + (val ? " on" : ""); }
        else if (key === "active") all(b, "span").forEach(function(s, n){ s.className = n === val ? "on" : ""; });
        else { e = b.querySelector('[data-k="' + key + '"]'); if (e){ e.textContent = val; e.className = e.className.replace("ph", ""); } } }); });
    if (st.type){ var f = block(sc, st.type.into), e2 = f && f.querySelector('[data-k="value"]'); if (e2){ e2.textContent = st.type.text.slice(0, Math.floor(clamp((u - st.t)/st.type.over)*st.type.text.length + 1e-6)); e2.className = ""; } }
    if (st.cursor) seen.push(st);
  });
  /* the camera: one eased move at a time, around its target, so that the target stays where the eye is */
  var mid = [cam.clientWidth/2, cam.clientHeight/2], zc = mid;
  steps.forEach(function(st){ if (!st.camera || st.t > u + 1e-9) return; var q = inout((u - st.t)/st.camera.over), tc = st.camera.to ? (centre(sc, cam, st.camera.to) || mid) : mid;
    if (st.camera.zoom > 1 || z === 1) zc = [zc[0] + (tc[0] - zc[0])*q, zc[1] + (tc[1] - zc[1])*q];
    z = z + (st.camera.zoom - z)*q; });
  /* the cursor: it appears at rest where it is first sent, then travels, eased, and a click ripples once it has arrived */
  cur.style.opacity = 0; rip.style.opacity = 0;
  if (seen.length){
    var st = seen[seen.length - 1], c = st.cursor;
    if (!c.hidden){
      var to = centre(sc, cam, c.to), was = seen.length > 1 ? seen[seen.length - 2].cursor : null, from = was && !was.hidden ? centre(sc, cam, was.to) : null;
      if (!to){ state.lost.push(S.id + " at " + st.t); to = from || mid; }
      p = from ? inout((u - st.t)/c.over) : 1; here = from ? [from[0] + (to[0] - from[0])*p, from[1] + (to[1] - from[1])*p] : to;
      cur.style.opacity = (from ? 1 : clamp((u - st.t)/c.over)).toFixed(4);
      var r = c.click ? clamp((u - st.t - c.over)/.45) : 0, press = c.click && r > 0 && r < .35 ? .86 : 1;
      cur.style.transform = "translate(" + here[0].toFixed(2) + "px," + here[1].toFixed(2) + "px) scale(" + press + ")";
      if (c.click && r > 0 && r < 1){ rip.style.opacity = (1 - r).toFixed(4); rip.style.transform = "translate(" + to[0].toFixed(2) + "px," + to[1].toFixed(2) + "px) scale(" + (1 + 1.5*out(r)).toFixed(4) + ")"; }
    }
  }
  cam.style.transformOrigin = zc[0].toFixed(2) + "px " + zc[1].toFixed(2) + "px"; cam.style.transform = z === 1 ? "none" : "scale(" + z.toFixed(5) + ")";
}
function drawEnd(sc, u){
  var p = clamp(u/P.logo_seconds), mark = sc.querySelector(".logo img"), ls = all(sc, ".lt"), q = out((p - .55)/.45), k, x;
  if (mark){ x = out(p/.6); mark.style.opacity = x.toFixed(4); mark.style.transform = "scale(" + (.9 + .1*x).toFixed(4) + ")"; }
  for (k = 0; k < ls.length; k++){ x = out((p - .15 - .5*k/ls.length)/.35); ls[k].style.opacity = x.toFixed(4); ls[k].style.transform = "translateY(" + ((1 - x)*.3).toFixed(4) + "em)"; }
  all(sc, ".late").forEach(function(e){ e.style.opacity = q.toFixed(4); });
  state.logo = p;
}
function seek(t){
  t = Math.max(0, Math.min(P.duration, +t || 0)); var jobs = []; state.lost = [];
  scenes.forEach(function(sc, i){
    var S = P.scenes[i], on = t >= S.t0 - 1e-9 && (t < S.t1 - 1e-9 || i === scenes.length - 1);
    sc.style.display = on ? "block" : "none"; if (!on) return;
    if (S.end) drawEnd(sc, t - S.t0); else drawScene(sc, i, S, t - S.t0, S.t1 - S.t0, jobs);
  });
  state.t = t;
  if (!jobs.length) return Promise.resolve(t);
  return Promise.all(jobs).then(function(){ return new Promise(function(r){ requestAnimationFrame(function(){ requestAnimationFrame(function(){ r(t); }); }); }); });
}
/* What the frame on screen holds, measured: the checker judges it against the layout dictionary, the tokens and the fonts. */
function rgb(s){ var m = /rgba?\(([^)]+)\)/.exec(s || ""); if (!m) return null; var a = m[1].split(",").map(function(x){ return parseFloat(x); }); return a.length > 3 && a[3] === 0 ? null : a.slice(0, 3).join(","); }
function audit(){
  var fr = frame.getBoundingClientRect(), sc = scenes.filter(function(s){ return s.style.display !== "none"; })[0], i = scenes.indexOf(sc);
  var R = {scene: P.scenes[i].id, boxes: [], over: [], colors: {}, fonts: {}, minpx: 999, text: sc.innerText, stamp: null, cursor: null, logo: state.logo, lost: state.lost, words: 0, credit: null, desktop: !!sc.querySelector(".dev.desktop")};
  var cam = sc.querySelector(".cam"), was = cam ? cam.style.transform : "", media = sc.querySelector(".media"), mwas = media ? media.style.transform : "";
  if (cam) cam.style.transform = "none"; if (media) media.style.transform = "none";
  all(sc, "[data-box]").forEach(function(e){ var b = e.getAttribute("data-box").split(",").map(Number), r = e.getBoundingClientRect();
    var got = [(r.left - fr.left)/fr.width*100, (r.top - fr.top)/fr.height*100, r.width/fr.width*100, r.height/fr.height*100];
    if (got.some(function(x, n){ return Math.abs(x - b[n]) > .3; })) R.boxes.push({what: e.className, want: b, got: got.map(function(x){ return Math.round(x*10)/10; })}); });
  FIT.forEach(function(f){ if (f.scene === R.scene){ if (f.over) R.over.push(f.what + ": the text does not fit its box at the smallest size (" + f.lines + " lines)"); if (/cap/.test(f.what)) R.words = Math.max(R.words, f.words); } });
  all(sc, "[data-fit]").forEach(function(box){ var b = box.getBoundingClientRect(); [box.firstElementChild].concat(all(box, ".w, .lt")).forEach(function(w){ var r = w.getBoundingClientRect();
    if (r.left < b.left - 1 || r.right > b.right + 1 || r.top < b.top - 1 || r.bottom > b.bottom + 1) R.over.push(box.className + ": '" + w.textContent.slice(0, 40) + "' lies outside its box"); }); });
  var dev = sc.querySelector(".dev");
  if (dev){ var d = dev.getBoundingClientRect(), m = media.getBoundingClientRect();
    if (d.left < m.left - 1 || d.right > m.right + 1 || d.top < m.top - 1 || d.bottom > m.bottom + 1) R.over.push("the interface lies outside its pane");
    all(dev, ".b").forEach(function(b){ var r = b.getBoundingClientRect(); if (!r.width) return;
      if (r.left < d.left - 1 || r.right > d.right + 1 || r.bottom > d.bottom + 1) R.over.push("interface: block '" + (b.getAttribute("data-id") || b.className) + "' lies outside the screen: the pane of this format is smaller than the screen needs, show fewer blocks");
      all(b, "[data-k], span, em, small, b").forEach(function(e){ if (e.children.length || !e.textContent.trim()) return; var x = e.getBoundingClientRect(), own = e.closest(".b").getBoundingClientRect();
        if (x.width && (x.left < own.left - 1 || x.right > own.right + 1)) R.over.push("interface: '" + e.textContent.slice(0, 40) + "' lies outside its block"); }); }); }
  [frame, sc].concat(all(sc, "*")).forEach(function(e){
    var cs = getComputedStyle(e), text = [].some.call(e.childNodes, function(n){ return n.nodeType === 3 && n.textContent.trim(); }), c;
    if (cs.display === "none" || e.tagName === "IMG" || e.tagName === "VIDEO") return;
    if (text){ c = rgb(cs.color); if (c) R.colors[c] = "text of " + e.className; var fam = cs.fontFamily.split(",")[0].replace(/["']/g, "").trim(); R.fonts[fam] = 1; R.minpx = Math.min(R.minpx, parseFloat(cs.fontSize)); }
    c = rgb(cs.backgroundColor); if (c) R.colors[c] = "background of " + e.className;
    ["Top", "Right", "Bottom", "Left"].forEach(function(s){ if (parseFloat(cs["border" + s + "Width"]) > 0){ c = rgb(cs["border" + s + "Color"]); if (c) R.colors[c] = "border of " + e.className; } });
    if (e.namespaceURI === "http://www.w3.org/2000/svg" && e.tagName !== "svg"){ c = rgb(cs.fill); if (c) R.colors[c] = "fill"; c = rgb(cs.stroke); if (c) R.colors[c] = "stroke"; }
  });
  var after = getComputedStyle(sc.querySelector(".sw") || frame, sc.querySelector(".sw") ? ":after" : null); if (sc.querySelector(".sw")){ var ac = rgb(after.backgroundColor); if (ac) R.colors[ac] = "toggle"; }
  var st = sc.querySelector(".stp");
  if (st){ var s = st.getBoundingClientRect(), ss = getComputedStyle(st); R.stamp = {text: st.textContent, shown: ss.display !== "none" && ss.visibility === "visible" && parseFloat(ss.opacity) === 1 && s.width > 0,
    inside: s.left >= fr.left && s.right <= fr.right && s.top >= fr.top && s.bottom <= fr.bottom, h: s.height,
    over: all(sc, "[data-box]").some(function(e){ var r = e.getBoundingClientRect(); return s.left < r.right - .5 && r.left < s.right - .5 && s.top < r.bottom - .5 && r.top < s.bottom - .5; })}; }
  var cu = sc.querySelector(".cur");
  if (cu && parseFloat(cu.style.opacity) > 0 && media){ if (cam) cam.style.transform = was; var cr = cu.getBoundingClientRect(), mm = media.getBoundingClientRect(); R.cursor = cr.left >= mm.left - 2 && cr.left <= mm.right + 2 && cr.top >= mm.top - 2 && cr.top <= mm.bottom + 2; }
  var cd = sc.querySelector(".credit"); if (cd){ var cc = getComputedStyle(cd); R.credit = {text: cd.textContent, shown: cc.display !== "none" && cc.visibility === "visible" && parseFloat(cc.opacity) === 1 && cd.getBoundingClientRect().width > 0}; }
  if (cam) cam.style.transform = was; if (media) media.style.transform = mwas;
  return R;
}
var api = {ready: false, duration: P.duration, fps: P.fps, aspect: P.aspect, lang: P.lang, scenes: P.scenes.map(function(s){ return s.id; }), seek: seek, audit: audit, fit: FIT, loaded: []};
Object.defineProperty(api, "logo", {get: function(){ return state.logo; }});
window.productFilm = api;
var vids = all(document, "video").map(function(v){ return new Promise(function(res){ if (v.readyState >= 2) res(); else { v.addEventListener("loadeddata", function(){ res(); }); v.addEventListener("error", function(){ api.failed = "a video did not load"; res(); }); } }); });
Promise.all(P.families.map(function(f){ return document.fonts.load('16px "' + f + '"'); })).then(function(){ return document.fonts.ready; }).then(function(){ return Promise.all(vids); }).then(function(){
  document.fonts.forEach(function(f){ if (f.status === "loaded") api.loaded.push(f.family.replace(/["']/g, "")); });
  fit(); return seek(0); }).then(function(){ api.ready = true; });
})();
"""

PAGE = """<!doctype html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; media-src file:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex, nofollow">
<title>__TITLE__</title>
<style>
__FONTS__
:root{__VARS__}
__CSS__
</style>
</head>
<body>
<div id="frame" class="a-__ASPECT__" style="width:__W__px;height:__H__px">
__SCENES__
</div>
<script id="plan" type="application/json">__PLAN__</script>
<script>__JS__</script>
</body>
</html>
"""


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def box(b: tuple) -> str:
    """The style and the record of a box of the layout dictionary: the audit compares what the browser drew with the record."""
    return f'data-box="{b[0]:g},{b[1]:g},{b[2]:g},{b[3]:g}" style="left:{b[0]:g}%;top:{b[1]:g}%;width:{b[2]:g}%;height:{b[3]:g}%"'


def draw_blocks(blocks: list) -> str:
    return "".join(draw_block(b) for b in blocks)


def draw_block(b: dict) -> str:
    """One block of the engine's wireframe grammar, wearing the brand's tokens. Every text is escaped; nothing is markup."""
    t = b["type"]
    at = (f' data-id="{esc(b["id"])}"' if "id" in b else "") + (" hidden" if b.get("hidden") else "")
    tone = f" t-{b['tone']}" if b.get("tone") in engine.BLOCK_TONES else ""

    def k(key, tag="span", cls=""):
        return f'<{tag}{" class=" + chr(34) + cls + chr(34) if cls else ""} data-k="{key}">{esc(b[key])}</{tag}>' if key in b else ""
    if t == "bar":
        inner = ('<i class="bk"></i>' if b.get("back") else "") + (k("title", "b") or "<b></b>") + k("action", "em")
    elif t == "title":
        inner = k("text", "b") + k("sub", "small")
    elif t == "text":
        inner = k("text") if "text" in b else "<i></i>" * int(b.get("lines", 2))
        t = "txt" if "text" in b else "bars"
    elif t == "list":
        inner = "".join(f'<div class="row{" t-" + r["tone"] if r.get("tone") in engine.BLOCK_TONES else ""}">' + ('<i class="av"></i>' if r.get("avatar") else "")
                        + f'<span class="rt">{"<b>" + esc(r["title"]) + "</b>" if "title" in r else ""}{"<small>" + esc(r["sub"]) + "</small>" if "sub" in r else ""}</span>'
                        + (f'<em>{esc(r["amount"])}</em>' if "amount" in r else "") + "</div>" for r in b["rows"])
    elif t == "card":
        inner = k("title", "b") + k("text") + draw_blocks(b.get("blocks", []))
    elif t == "button":
        inner, t = k("label"), "btn " + b.get("kind", "primary")
    elif t in ("chips", "tabs"):
        items = b["items"] if "items" in b else [""] * int(b.get("count", 2))
        inner = "".join(f'<span{" class=" + chr(34) + "on" + chr(34) if i == b.get("active") else ""}>{esc(x)}</span>' for i, x in enumerate(items))
        t = "chips" + (" tabs" if t == "tabs" else "")
    elif t == "input":
        val = b.get("value", b.get("placeholder", ""))
        inner, t = k("label", "small") + f'<span class="fld"><span data-k="value"{"" if "value" in b else " class=" + chr(34) + "ph" + chr(34)}>{esc(val)}</span></span>', "inp"
    elif t == "toggle":
        inner, t = k("label") + f'<i class="sw{" on" if b.get("on") else ""}"></i>', "tog"
    elif t == "figure":
        inner, t = k("value", "b") + k("label", "small"), "fig"
    elif t == "chart":
        vals, top = b["values"], max(max(b["values"]), 1e-9)
        if b.get("kind") == "line":
            pts = " ".join(f"{100 * i / (len(vals) - 1):.2f},{40 - 38 * x / top:.2f}" for i, x in enumerate(vals))
            plot = f'<svg viewBox="0 0 100 40" preserveAspectRatio="none"><polyline points="{pts}"/></svg>'
        else:
            plot = "".join(f'<i style="height:{100 * x / top:.1f}%"></i>' for x in vals)
        inner = k("label", "small") + f'<div class="plot">{plot}</div>'
    elif t == "toast":
        inner = k("text")
    else:
        return ""
    return f'<div class="b {t}{tone}"{at}>{inner}</div>'


def build_page(d: dict, fp: dict, fid: str, lang: str, aspect: str, A: dict, videos: dict, fps: int) -> str:
    """One page for one film, one language, one format: every scene laid out from the dictionary, the plan beside it."""
    L, own, c = LAYOUT[aspect], words_of(lang), d["brand"]["colors"]
    scenes, screens, envs = {s["id"]: s for s in d["scenes"]}, {s["id"]: s for s in d.get("screens", [])}, {e["id"]: e for e in d.get("environments", [])}
    tri = lambda h: ",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    col = {"paper": c["paper"], "ink": c["ink"], "accent": c["accent"], "surface": c["surface"], "accent-ink": c.get("accent_ink", c["paper"]),
           "muted": c.get("muted", f"rgba({tri(c['ink'])},.62)"), "line": c.get("line", f"rgba({tri(c['ink'])},.14)")}
    vars_ = "".join(f"--{k}:{x};" for k, x in col.items()) + f"--ink-c:{tri(c['ink'])};--radius:{int(d['brand'].get('radius', 8))}px;--ui:{L['ui']}px"
    fonts = "\n".join(f'@font-face{{font-family:"{f["family"]}";src:url({f["uri"]}) format("{f["format"]}");font-display:block}}' for f in A["fonts"].values())
    text_f, disp_f = A["fonts"]["text"]["family"], A["fonts"].get("display", A["fonts"]["text"])["family"]
    out, plan = [], []
    for sc in fp["scenes"]:
        s = scenes[sc["id"]]
        stage = stage_of(s, aspect)
        media = "interface" if stage else "environment" if "environment" in s else None
        say = " ".join(f'<span class="w">{esc(w)}</span>' for w in sc["text"][lang].split())
        cap = L["caption"] if media else L["solo"]
        h = [f'<section class="scene" data-id="{esc(sc["id"])}">',
             f'<div class="cap{"" if media else " solo"}" {box(cap)} data-fit="{L["say"][0]},{L["say"][1]}"><p class="say">{say}</p></div>']
        steps = []
        if media == "interface":
            itf = s["interface"]
            scr = screens[itf["portrait"]["screen"]] if stage == "portrait" else screens[itf["screen"]]
            steps = itf["portrait"].get("steps", itf.get("steps", [])) if stage == "portrait" else itf.get("steps", [])
            chrome = '<div class="chrome"><i></i><i></i><i></i></div>' if scr["frame"] == "desktop" else ""
            cur = '<i class="cur touch"></i>' if scr["frame"] == "phone" else '<i class="cur"><svg viewBox="0 0 13 18"><polygon points="1,1 1,14.2 4.4,11.2 6.9,16.8 9,15.9 6.6,10.4 11,10.4"/></svg></i>'
            h.append(f'<div class="media" {box(L["media"])}><div class="cam"><div class="dev {scr["frame"]}">{chrome}<div class="scr">{draw_blocks(scr["blocks"])}</div></div><i class="rip"></i>{cur}</div></div>')
        elif media == "environment":
            e = envs[s["environment"]]
            inner = f'<video src="{esc(videos[e["id"]])}" muted playsinline preload="auto"></video>' if e["id"] in videos else f'<img alt="{esc(e.get("alt", ""))}" src="{A["images"][e["id"]]["uri"]}">'
            h.append(f'<div class="media env" {box(L["media"])}>{inner}</div>')
        if sc["stamp"]:                                    # drawn here from the engine's own words, at the corner of what the scene shows
            m = L["media"] if media else L["solo"]         # in its own strip above what the scene shows: never over the interface, never over the sentence
            h.append(f'<span class="stp{" concept" if sc["stamp"] == "Concept" else ""}" style="right:{100 - m[0] - m[2]:g}%;top:calc({m[1]:g}% - {STAMP_STRIP}px)">{esc(own.get(sc["stamp"], sc["stamp"]))}</span>')
        h.append("</section>")
        out.append("".join(h))
        norm = []
        for st in steps:
            x = {"t": st["t"]}
            if "cursor" in st:
                x["cursor"] = dict(st["cursor"], over=st["cursor"].get("over", .7))
            if "type" in st:
                x["type"] = dict(st["type"], over=st["type"].get("over", max(.4, round(len(st["type"]["text"]) * .06, 2))))
            if "camera" in st:
                x["camera"] = dict(st["camera"], over=st["camera"].get("over", 1.0))
            if "patch" in st:
                x["patch"] = st["patch"]
            norm.append(x)
        shown = False
        for x, st in zip(norm, steps):                     # where the cursor is first sent, or sent after it was hidden, is where it appears
            if "cursor" in x:
                if not x["cursor"].get("hidden") and not shown and "over" not in st["cursor"]:
                    x["cursor"]["over"] = .2
                shown = not x["cursor"].get("hidden")
        plan.append({"id": sc["id"], "t0": sc["t0"], "t1": sc["t1"], "steps": norm})
    name = d["brand"]["name"]
    logo = (f'<img alt="" src="{A["logo"]["uri"]}">' if A["logo"] else "") + '<span class="wm">' + "".join(f'<span class="lt">{esc(ch)}</span>' for ch in name) + "</span>"
    credit = f'<div class="eb credit late" {box(L["credit"])} data-fit="{L["small"]},9"><p>{esc(GENERATED.get(lang[:2], GENERATED["en"]))}</p></div>' if fp["generated"] else ""
    out.append(f'<section class="scene end" data-id="closing"><div class="eb logo" {box(L["logo"])} data-fit="{L["mark"]},16"><p>{logo}</p></div>'
               f'<div class="eb line late" {box(L["line"])} data-fit="{round(L["say"][0] * .7)},{L["small"]}"><p>{esc(fp["cta"][lang])}</p></div>'
               f'<div class="eb contact late" {box(L["contact"])} data-fit="{L["small"] + 5},11"><p>{esc(fp["contact"])}</p></div>{credit}</section>')
    plan.append({"id": "closing", "t0": fp["end"]["t0"], "t1": fp["end"]["t1"], "end": True})
    P = {"scenes": plan, "duration": fp["duration"], "fps": fps, "aspect": aspect, "lang": lang, "logo_seconds": fp["logo_seconds"], "line_words": LINE_WORDS,
         "families": sorted({f["family"] for f in A["fonts"].values()}), "word_step": WORD_STEP, "word_rise": WORD_RISE, "text_in": TEXT_IN, "media_in": MEDIA_IN, "media_rise": MEDIA_RISE, "exit": EXIT}
    parts = {"LANG": lang, "TITLE": re.sub(r"[<>&\"']", "", safe(f"{name}: film {fid}, {lang}, {aspect}", 120)), "FONTS": fonts, "VARS": vars_,
             "CSS": CSS.replace("__TEXT__", text_f).replace("__DISPLAY__", disp_f), "ASPECT": aspect.replace(":", "x"), "W": str(FRAME[aspect][0]), "H": str(FRAME[aspect][1]),
             "SCENES": "\n".join(out), "PLAN": engine.embed(P), "JS": JS}
    return re.sub(r"__(LANG|TITLE|FONTS|VARS|CSS|ASPECT|W|H|SCENES|PLAN|JS)__", lambda m: parts[m.group(1)], PAGE)


def lint_page(page: str) -> list:
    """The page's own styles, read before a browser opens them. A doubled percent sign is a string that was meant to be
    formatted and was not: the browser drops the whole declaration without a word, and a box falls back to nowhere."""
    P = []
    styles = re.findall(r"<style>(.*?)</style>", page, re.S) + re.findall(r'\sstyle="([^"]*)"', page)
    for s in styles:
        s = re.sub(r"url\(data:[^)]*\)", "url()", s)
        m = re.search(r"[^;{}]{0,40}%%[^;{}]{0,20}", s)
        if m:
            P.append(f"a doubled percent sign in the page's styles ('{safe(m.group(0).strip(), 70)}'): an unformatted string, and invalid CSS")
        m = re.search(r"[^;{}]{0,30}(?:__[A-Z]+__|%\([a-z_]+\)[sd]|%[sd]\b|\bNaN\b|\bundefined\b|\bNone\b)[^;{}]{0,20}", s)
        if m:
            P.append(f"a value that was never filled in the page's styles ('{safe(m.group(0).strip(), 70)}')")
    for s in re.findall(r'\sstyle="([^"]*)"', page):
        if "{" in s or "}" in s:
            P.append(f"a brace in an inline style ('{safe(s, 70)}'): a placeholder that was never filled")
    return P


def judge(R: dict, sc: dict, d: dict, plan: dict, lang: str, aspect: str, families: set, settled: bool, P: list, where: str) -> None:
    """One frame, as the browser measured it, against what the data and the dictionary say it must be."""
    c = d["brand"]["colors"]
    tokens = {",".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5)) for h in c.values()}
    for rgb, what in R["colors"].items():
        if rgb not in tokens:
            P.append(f"{where}: the colour rgb({rgb}) ({safe(what, 40)}) is not a token of the brand system")
    for fam in R["fonts"]:
        if fam not in families:
            P.append(f"{where}: text is set in '{safe(fam, 40)}', which is not embedded: a film embeds every font it uses")
    if R["minpx"] < 9:
        P.append(f"{where}: text at {R['minpx']:g} px of the base frame cannot be read on a phone: 9 at least")
    word = words_of(lang).get(sc["stamp"], sc["stamp"]) if sc.get("stamp") else None
    if word and not (R["stamp"] and R["stamp"]["text"] == word and R["stamp"]["shown"] and R["stamp"]["inside"]):
        P.append(f"{where}: the scene shows a feature that is not released and the stamp '{word}' is not on the frame")
    if not word and R["stamp"]:
        P.append(f"{where}: a stamp is on a scene whose features are all released")
    if word and R["stamp"] and R["stamp"].get("over"):
        P.append(f"{where}: the stamp lies over the sentence or over what the scene shows: it has its own strip")
    if R["lost"]:
        P.append(f"{where}: the cursor is sent to something that is not on the screen at that time ({safe(', '.join(R['lost']), 80)})")
    if R["cursor"] is False:
        P.append(f"{where}: the cursor leaves the interface")
    if aspect == "9:16" and R["desktop"]:
        P.append(f"{where}: a desktop stage is drawn in 9:16: it needs its own recomposed stage")
    for bad in misspelt(R["text"], plan["names"]):
        P.append(f"{where}: the frame writes '{safe(bad, 60)}', not as the brand system writes it")
    if "prices" in plan["no_show"] and MONEY.search(R["text"]):
        P.append(f"{where}: the frame holds an amount of money ('{safe(MONEY.search(R['text']).group(0), 30)}') and the brief bars prices")
    for x in plan["forbidden"]:
        if x.casefold() in R["text"].casefold():
            P.append(f"{where}: the frame holds '{safe(x, 60)}', which the brief bars")
    if settled:
        for b in R["boxes"]:
            P.append(f"{where}: {safe(b['what'], 30)} is at {b['got']} and the layout dictionary says {b['want']}: a style the browser dropped")
        for o in R["over"]:
            P.append(f"{where}: {safe(o, 160)}")
        if R["words"] > LINE_WORDS:
            P.append(f"{where}: {R['words']} words on one line of the caption: at most {LINE_WORDS}")


# ---------------------------------------------------------------- render

def render(d: dict, plan: dict, A: dict, work: Path, out: Path | None, a, films: list, langs: list, stem: str, today: datetime.date) -> tuple:
    """Build, audit and (with an output folder) capture and encode. Returns the problems and what was made."""
    try:
        from playwright.sync_api import sync_playwright, Error as BrowserError
    except ImportError:
        stop(MISSING)
    ff, P, made, sheets = shutil.which("ffmpeg"), [], [], []
    if not ff or not shutil.which("ffprobe"):
        stop("ffmpeg and ffprobe were not found: they encode, and they prove what was encoded. Run scripts/preflight.py. Nothing was installed.")
    dpr = a.size / 540
    families = {f["family"] for f in A["fonts"].values()}
    aspects = list(dict.fromkeys(x for _, x in plan["formats"]))
    if a.aspect:
        aspects = [x for x in aspects if x in a.aspect]
    intra = {}
    for asp in aspects:                                    # ambient video, all-intra, at the size of the pane it fills in this format
        W, H = FRAME[asp]
        for eid, src in A["videos"].items():
            pw, ph = round(W * LAYOUT[asp]["media"][2] / 100 * dpr), round(H * LAYOUT[asp]["media"][3] / 100 * dpr)
            dst = work / f"env-{eid}-{asp.replace(':', 'x')}.webm"
            to_intra(src, dst, a.fps, pw + pw % 2, ph + ph % 2)
            bad = intra_problem(dst)
            if bad:
                P.append(f"environment {eid}, {asp}: {bad}")
            intra[(eid, asp)] = dst.name
    if P:
        return P, made, sheets
    with sync_playwright() as pw:
        try:                                               # every tile is drawn whole on every frame: at a size that is not a multiple of 540, a tile redrawn
            browser = pw.chromium.launch(args=["--disable-partial-raster"])     # in part differs by a pixel from one run to the next, and the same data must give the same frames
        except BrowserError as e:
            stop(MISSING + f" ({safe(str(e).splitlines()[0], 160)})")
        for asp in aspects:
            W, H = FRAME[asp]
            pieces = [p for p, x in plan["formats"] if x == asp]
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=dpr, offline=True, accept_downloads=False, service_workers="block", reduced_motion="no-preference")
            root, asked, said = work.resolve().as_uri() + "/", [], []

            def gate(route):                               # the page may load itself and the files of its working folder, and nothing else
                if route.request.url.startswith(root):
                    route.continue_()
                else:
                    asked.append(route.request.url)
                    route.abort()
            ctx.route("**/*", gate)
            for fid in films:
                fp = plan["films"][fid]
                for lang in langs:
                    tag = f"{fid}-{lang}-{asp.replace(':', 'x')}"
                    where = f"film {fid}, {lang}, {asp}"
                    page = build_page(d, fp, fid, lang, asp, A, {e: n for (e, x), n in intra.items() if x == asp}, a.fps)
                    lint = lint_page(page)
                    if lint:
                        P += [f"{where}: {x}" for x in lint]
                        continue
                    path = work / f"{tag}.html"
                    path.write_text(page, encoding="utf-8")
                    pg = ctx.new_page()
                    pg.on("pageerror", lambda e: said.append(str(e)))
                    pg.on("console", lambda m: said.append(m.text) if m.type == "error" else None)
                    try:
                        pg.goto(path.resolve().as_uri())
                        pg.wait_for_function("() => window.productFilm && window.productFilm.ready === true", timeout=30000)
                    except BrowserError:
                        P.append(f"{where}: the page did not become ready ({safe('; '.join(said[-2:]) or 'no error said', 200)})")
                        pg.close()
                        continue
                    loaded = set(pg.evaluate("() => window.productFilm.loaded"))
                    for fam in families - loaded:
                        P.append(f"{where}: the font '{fam}' did not load from its embedded file")
                    if pg.evaluate("() => window.productFilm.failed || null"):
                        P.append(f"{where}: an ambient video did not load in the page")
                    seek = lambda t: pg.evaluate("(t) => window.productFilm.seek(t)", t)
                    n0 = len(P)
                    for sc in fp["scenes"]:                  # the stamp on the first frame, in the middle and at the end; boxes and text once everything has arrived
                        for t, settled in ((sc["t0"], False), ((sc["t0"] + sc["t1"]) / 2, False), (sc["t1"] - EXIT - .05, True)):
                            seek(t)
                            judge(pg.evaluate("() => window.productFilm.audit()"), sc, d, plan, lang, asp, families, settled, P, f"{where}, scene {sc['id']} at {t:.2f} s")
                    seek(fp["duration"])
                    R = pg.evaluate("() => window.productFilm.audit()")
                    judge(R, {"stamp": None}, d, plan, lang, asp, families, True, P, f"{where}, closing")
                    if R["logo"] < 1:
                        P.append(f"{where}: the logo is not complete on the last frame")
                    if fp["generated"] and not (R["credit"] and R["credit"]["text"] == GENERATED.get(lang[:2], GENERATED["en"]) and R["credit"]["shown"]):
                        P.append(f"{where}: the film shows generated images and the closing does not say so")
                    total = round(fp["duration"] * a.fps)
                    tail = (-(-round(fp["logo_at"] * a.fps * 1000) // 1000), total)
                    cuts = {}
                    if "clip" in pieces:
                        for u, c in fp["clips"].items():
                            rng = [(round(sc["t0"] * a.fps), round(sc["t1"] * a.fps)) for sc in fp["scenes"] if sc["id"] in c["scenes"]] + [tail]
                            bad = check_cut(rng, a.fps, fp["logo_at"], fp["duration"])
                            if bad:
                                P.append(f"{where}, clip {u}: {bad}")
                            cuts[u] = rng
                    if asked or said:
                        P.append(f"{where}: the page asked for {len(asked)} thing(s) beyond itself and raised {len(said)} error(s). First: {safe((asked + said)[0], 200)}")
                    if out is None or len(P) > n0:
                        pg.close()
                        continue
                    # ---- the frames: every frame of the film where the film is asked in this format, the frames of the clips otherwise
                    need = set(range(total)) if "film" in pieces else {i for rng in cuts.values() for x, y in rng for i in range(x, y)}
                    if not need:
                        pg.close()
                        continue
                    fdir = work / f"frames-{tag}"
                    fdir.mkdir()
                    digest, seek0 = hashlib.sha256(), sorted(need)
                    seek(seek0[0] / a.fps)
                    pg.screenshot(type="png", animations="disabled")   # one frame drawn and thrown away, as render_clip.py does
                    for i in seek0:
                        seek(i / a.fps)
                        b = pg.screenshot(type="png", animations="disabled")
                        (fdir / f"f_{i:05d}.png").write_bytes(b)
                        digest.update(b)
                        if i == tail[0] and pg.evaluate("() => window.productFilm.logo") < 1:
                            P.append(f"{where}: the ending of the clips starts at frame {i} and the logo is not complete there")
                    pg.close()
                    if asked or said:
                        P.append(f"{where}: while it was stepped the page asked for {len(asked)} thing(s) beyond itself and raised {len(said)} error(s). First: {safe((asked + said)[0], 200)}")
                        continue
                    PW, PH = round(W * dpr) + round(W * dpr) % 2, round(H * dpr) + round(H * dpr) % 2
                    jobs = [("film", None, [(0, total)])] if "film" in pieces else []
                    jobs += [("clip", u, rng) for u, rng in cuts.items()] if not a.no_clips else []
                    for kind, u, rng in jobs:
                        name = f"{stem}-{fid}{'-clip-' + u if u else ''}-{lang}-{asp.replace(':', 'x')}"
                        idx = [i for x, y in rng for i in range(x, y)]
                        cdir = work / f"cut-{name}"
                        cdir.mkdir()
                        for n, i in enumerate(idx):          # the frames of this file, in order, under consecutive names: a copy, never a link to follow
                            try:
                                os.link(fdir / f"f_{i:05d}.png", cdir / f"c_{n:05d}.png")
                            except OSError:
                                shutil.copyfile(fdir / f"f_{i:05d}.png", cdir / f"c_{n:05d}.png")
                        secs, target = len(idx) / a.fps, fresh(out / f"{name}.mp4", "an output file")
                        cmd = [ff, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(a.fps), "-i", str(cdir / "c_%05d.png")]
                        if A["music"]:
                            mu = d["music"]
                            ins, chain = audio_args(A["music"], secs, mu.get("fade_in", .5) if kind == "film" else min(mu.get("fade_in", .5), .3), mu.get("fade_out", 2.0) if kind == "film" else 1.5)
                            cmd += ins + ["-filter_complex", f"[0:v]scale={PW}:{PH}:flags=lanczos,format=yuv420p[v];{chain}", "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-t", f"{secs:.4f}"]
                        else:
                            cmd += ["-vf", f"scale={PW}:{PH}:flags=lanczos,format=yuv420p", "-an"]
                        run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18", "-r", str(a.fps), "-movflags", "+faststart", target], f"the {kind}")
                        pr = run([shutil.which("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames:format=duration",
                                  "-of", "json", target], "the probe of a file").stdout
                        info = json.loads(pr)
                        st, got = info["streams"][0], float(info["format"]["duration"])
                        if int(st["nb_read_frames"]) != len(idx) or (st["width"], st["height"]) != (PW, PH) or abs(got - secs) > .06:
                            P.append(f"{where}: {name}.mp4 holds {st['nb_read_frames']} frames at {st['width']}x{st['height']} for {got:.2f} s, and the plan was {len(idx)} frames at {PW}x{PH} for {secs:.2f} s")
                        lufs = loudness(target) if A["music"] else None
                        if A["music"] and (lufs is None or abs(lufs - LUFS) > LUFS_TOL):
                            P.append(f"{where}: {name}.mp4 measures {lufs} LUFS and the target is {LUFS:g}, within {LUFS_TOL:g}")
                        pick = next((sc for sc in fp["scenes"] if (not u or sc["usp"] == u) and sc["features"]), fp["scenes"][0])
                        pi = min(max(round((pick["t1"] - EXIT - .05) * a.fps), 0), total - 1)
                        poster = fresh(out / f"{name}-poster.png", "an output file")
                        shutil.copyfile(fdir / f"f_{pi if pi in need else idx[0]:05d}.png", poster)
                        made.append({"kind": "film" if kind == "film" else "usp clip", "film": fid, "audience": fp["audience"].get("name"), "usp": u, "lang": lang, "aspect": asp, "file": target.name,
                                     "poster": poster.name, "seconds": round(secs, 3), "frames": len(idx), "size": f"{PW}x{PH}", "fps": a.fps, "bytes": target.stat().st_size, "loudness_lufs": lufs,
                                     "frames_sha256": hashlib.sha256(b"".join((cdir / f"c_{n:05d}.png").read_bytes() for n in range(len(idx)))).hexdigest(),
                                     "stamps": {sc["id"]: sc["stamp"] for sc in fp["scenes"] if sc["stamp"] and (not u or sc["usp"] == u)},
                                     "features": sorted({x for sc in fp["scenes"] if not u or sc["usp"] == u for x in sc["features"]}), "ends_on_complete_logo": True, "rendered": today.isoformat()})
                        print(f"wrote   {target.name}  {len(idx)} frames, {secs:.2f} s, {PW}x{PH}" + (f", {lufs:g} LUFS" if lufs is not None else ", no sound"))
                        shutil.rmtree(cdir)
                    # ---- the contact sheet: 20 frames spread over what was rendered, to be looked at before anything leaves
                    have = sorted(need)
                    pick = [have[min(len(have) - 1, int((k + .5) * len(have) / SHEET))] for k in range(SHEET)]
                    tw = 300 if W >= H else 190
                    cells = "".join(f'<figure><img src="frames-{tag}/f_{i:05d}.png" style="width:{tw}px"><figcaption>{i / a.fps:05.2f} s &middot; '
                                    f'{esc(next((sc["id"] for sc in fp["scenes"] if sc["t0"] <= i / a.fps < sc["t1"]), "closing"))}</figcaption></figure>' for i in pick)
                    sheet_html = work / f"sheet-{tag}.html"
                    sheet_html.write_text("<!doctype html><meta charset='utf-8'><meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; img-src file:; style-src 'unsafe-inline'\">"
                                          "<style>body{margin:16px;font:12px/1.4 sans-serif;color:#111;background:#fff}h1{font-size:14px;margin:0 0 10px}div{display:grid;grid-template-columns:repeat(5,max-content);gap:10px}"
                                          "figure{margin:0}img{display:block;border:1px solid #bbb}figcaption{margin-top:2px;color:#444}</style>"
                                          f"<h1>{esc(stem)} &middot; film {esc(fid)} &middot; {esc(lang)} &middot; {esc(asp)} &middot; {SHEET} frames &middot; outline {plan['digest'][:16]} &middot; rendered {today.isoformat()}</h1>"
                                          f"<div>{cells}</div>", encoding="utf-8")
                    sp = ctx.new_page()
                    sp.set_viewport_size({"width": 5 * (tw + 10) + 32, "height": 400})
                    sp.goto(sheet_html.resolve().as_uri())
                    sheet = fresh(out / f"{stem}-{tag}-contact.png", "an output file")
                    sp.screenshot(path=str(sheet), full_page=True, type="png")
                    sp.close()
                    sheets.append(sheet.name)
                    print(f"sheet   {sheet.name}  {SHEET} frames, {lang}, {asp}, frames sha256 {digest.hexdigest()[:16]}")
                    if not a.keep_frames:
                        shutil.rmtree(fdir)
            ctx.close()
        browser.close()
    return P, made, sheets


def stale_rows(d: dict, register) -> list:
    """The rows of the register whose films or clips show a feature that has changed state or release since the render."""
    now, out = {f["id"]: (f.get("state"), f.get("release")) for f in d.get("features", []) if isinstance(f, dict) and isinstance(f.get("id"), str)}, []
    for r in register.get("clips", []) if isinstance(register, dict) and isinstance(register.get("clips"), list) else []:
        if not isinstance(r, dict) or r.get("kind") not in ("film", "usp clip") or not isinstance(r.get("states"), dict):
            continue
        why = [f"{safe(i, 40)} was {safe(x.get('state'), 20)} at the render, is {now[i][0]} now" for i, x in r["states"].items()
               if isinstance(x, dict) and i in now and (x.get("state"), x.get("release")) != now[i]]
        if why:
            out.append(f"stale  {safe(r.get('kind'), 10)} {safe(r.get('film'), 40)} {safe(r.get('usp') or '', 40)} {safe(r.get('lang'), 6)} {safe(r.get('aspect'), 6)} rendered {safe(r.get('rendered'), 12)}: {'; '.join(why)}")
    return out


def targets(plan: dict, films: list, langs: list, aspects: list, stem: str, no_clips: bool) -> list:
    """Every file a run writes, by name: known before a frame is drawn, so that nothing is overwritten unseen."""
    out = []
    for asp in aspects:
        pieces = [p for p, x in plan["formats"] if x == asp]
        for fid in films:
            for lang in langs:
                tail = f"{lang}-{asp.replace(':', 'x')}"
                names = [f"{stem}-{fid}-{tail}"] if "film" in pieces else []
                names += [f"{stem}-{fid}-clip-{u}-{tail}" for u in plan["films"][fid]["clips"]] if "clip" in pieces and not no_clips else []
                out += [n + e for n in names for e in (".mp4", "-poster.png")] + [f"{stem}-{fid}-{tail}-contact.png"]
    return out


def earlier_kit(out: Path, stem: str, digest: str, replace: bool, names: list) -> tuple:
    """What an earlier run left in this folder. A run of another part of the same outline adds to its kit; a file that is
    already there, or the kit of another outline, is replaced only when --replace says so. Returns the rows to keep."""
    there = [n for n in names if (out / n).exists() or (out / n).is_symlink()]
    if there and not replace:
        stop(f"{len(there)} file(s) of an earlier render are already in {out} (the first: {there[0]}): this script overwrites nothing silently. "
             "Give another folder, or --replace to render them again")
    kit = fresh(out / f"{stem}-kit.json", "the kit")
    if not kit.exists():
        return [], []
    try:
        old = json.loads(kit.read_text(encoding="utf-8"))
        same = old["data"] == stem and old["outline"]["digest"] == digest and isinstance(old["pieces"], list) and isinstance(old["contact_sheets"], list)
    except (ValueError, OSError, KeyError, TypeError):
        old, same = None, False
    if not same:
        if not replace:
            stop(f"{kit} is the kit of another outline, or is not a kit: its pieces are not this outline's, and it is not overwritten. Give another folder, or --replace to start the kit again")
        print(f"replace {kit.name}: the kit of another outline is started again, as --replace asks")
        return [], []
    if there:
        print(f"replace {len(there)} file(s) of an earlier render in {safe(out)}, as --replace asks")
    keep = [m for m in old["pieces"] if isinstance(m, dict) and m.get("file") not in names and isinstance(m.get("file"), str) and (out / m["file"]).is_file()]
    return keep, [x for x in old["contact_sheets"] if isinstance(x, str) and x not in names and (out / x).is_file()]


def deliver(d: dict, plan: dict, made: list, sheets: list, out: Path, stem: str, today: datetime.date, reg: Path | None, kept: tuple = ((), ())) -> None:
    """The kit beside the files: the approved outline, and kit.json with what marketing needs to know and may not guess."""
    feats = {f["id"]: f for f in d["features"]}
    new, made, sheets = made, list(kept[0]) + made, list(kept[1]) + sheets
    fresh(out / f"{stem}-outline.md", "an output file").write_text(outline_md(d, plan), encoding="utf-8")
    spent = {}
    for b in d.get("batches", []):
        spent[b.get("unit", "credits")] = spent.get(b.get("unit", "credits"), 0) + b["credits"]
    kit = {"data": stem, "rendered": today.isoformat(), "outline": dict(d["outline"], digest=plan["digest"], file=f"{stem}-outline.md"),
           "brief": {k: d["brief"][k] for k in ("file", "status", "read_on", "channel", "formats", "languages", "duration", "do_not_show")},
           "pieces": made, "contact_sheets": sheets,
           "features": [{k: f[k] for k in ("id", "title", "state", "release", "source", "read_on", "refs") if k in f} for f in d["features"]],
           "music": dict({k: d["music"][k] for k in ("title", "licence", "source", "checked")}, target_lufs=LUFS) if "music" in d else None,
           "batches": d.get("batches", []), "credits_spent": spent,
           "generated_images": {fid: fp["generated"] for fid, fp in plan["films"].items()},
           "environments": [{k: e[k] for k in ("id", "kind", "source", "captured", "batch") if k in e} for e in d.get("environments", [])]}
    fresh(out / f"{stem}-kit.json", "an output file").write_text(json.dumps(kit, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"kit     {stem}-kit.json, {stem}-outline.md: {len(made)} file(s)" + (f" ({len(kept[0])} from an earlier run of this outline)" if kept[0] else "") + f", {len(sheets)} contact sheet(s), music licence {'recorded' if 'music' in d else 'none: no music'}, "
          f"{len(d.get('batches', []))} batch(es) of generated media")
    if reg is not None:
        try:
            book = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {"clips": []}
        except (ValueError, OSError):
            stop(f"the register is not valid JSON, and it is not overwritten: {reg}")
        if not isinstance(book, dict) or not isinstance(book.get("clips"), list):
            stop(f"the register does not hold a list of clips, and it is not overwritten: {reg}")
        for m in new:
            key = lambda r: isinstance(r, dict) and (r.get("kind"), r.get("film"), r.get("usp"), r.get("lang"), r.get("aspect")) == (m["kind"], m["film"], m["usp"], m["lang"], m["aspect"])
            row = {"kind": m["kind"], "film": m["film"], "audience": m["audience"], "usp": m["usp"], "lang": m["lang"], "aspect": m["aspect"], "seconds": m["seconds"],
                   "states": {i: {"state": feats[i]["state"], "release": feats[i].get("release"), "read": {"source": feats[i]["source"], "on": feats[i]["read_on"]}} for i in m["features"]},
                   "stamps": m["stamps"], "outline": plan["digest"], "rendered": today.isoformat(), "files": [m["file"], m["poster"]], "frames_sha256": m["frames_sha256"]}
            book["clips"] = [r for r in book["clips"] if not key(r)] + [row]
        reg.write_text(json.dumps(book, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"register {reg.name}: {len(new)} row(s)")


# ---------------------------------------------------------------- the selftest: a two-scene fixture, and every check shown refusing

def png(w: int, h: int, px) -> bytes:
    raw = b"".join(b"\x00" + bytes(c for x in range(w) for c in px(x, y)) for y in range(h))
    chunk = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def a_font() -> Path | None:
    """A font file of this machine, for the fixture only: a film of a product embeds the brand's own."""
    roots = [Path(x) for x in ("/usr/share/fonts", "/usr/local/share/fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts")] + [Path.home() / ".fonts", Path.home() / "Library/Fonts"]
    for want in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Arial.ttf", "arial.ttf", "NotoSans-Regular.ttf", "Lato-Regular.ttf", "Verdana.ttf"):
        for r in roots:
            if r.is_dir():
                for p in r.rglob(want):
                    if p.is_file() and not p.is_symlink() and p.stat().st_size < MAX_FONT:
                        return p
    return None


def fixture(folder: Path, today: datetime.date) -> tuple:
    """A film of two scenes for one audience, with a font, a mark, ambient footage with sparse keyframes, music, and its brief."""
    assets, ff, day = folder / "product-film-fixture-assets", shutil.which("ffmpeg"), today.isoformat()
    assets.mkdir(parents=True)
    font = a_font()
    if font is None:
        stop("the selftest embeds a font and found no TrueType file on this machine: put one in ~/.fonts and run it again")
    shutil.copyfile(font, assets / "text.ttf")
    (assets / "mark.png").write_bytes(png(96, 96, lambda x, y: (200, 69, 46, 255) if (x - 48) ** 2 + (y - 48) ** 2 <= 44 ** 2 and not (x > 48 and abs(y - 48) < 9) else (0, 0, 0, 0)))
    run([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=4", "-c:v", "libx264", "-g", "250", "-pix_fmt", "yuv420p", assets / "ambient.mp4"], "the fixture's footage")
    run([ff, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=14", "-f", "lavfi", "-i", "sine=frequency=331:sample_rate=48000:duration=14",
         "-filter_complex", "[0:a][1:a]amix=inputs=2,volume=0.2[a]", "-map", "[a]", assets / "music.wav"], "the fixture's music")
    d = {
        "mode": "film", "product": {"name": "ExampleCo"}, "generated": day, "audience": "customer",
        "brand": {"name": "ExampleCo", "source": "the brand book of the fixture, colours and type", "checked": day, "radius": 8,
                  "colors": {"paper": "#F6F3EC", "ink": "#16130F", "accent": "#C8452E", "surface": "#FFFFFF", "accent_ink": "#FFFFFF", "muted": "#6B655C"},
                  "fonts": {"text": {"family": "Fixture Sans", "file": "text.ttf"}}, "logo": {"file": "mark.png"}},
        "brief": {"file": "campaign-brief-fixture", "status": "approved", "read_on": day, "channel": "direct send by the founder",
                  "formats": [{"piece": "film", "aspect": "16:9"}, {"piece": "clip", "aspect": "9:16"}], "languages": ["en", "de"],
                  "duration": {"film": 13, "clip": 8}, "do_not_show": ["prices", "names"], "forbidden": ["Forbidden Holding"]},
        "features": [{"id": "handover", "title": "Hand a shift over", "state": "in build", "refs": ["#12"], "source": "the code host, issue 12 open, no change merged", "read_on": day}],
        "usps": [{"id": "two-taps", "text": "A shift handed over in two taps", "source": "value proposition by customer type, shift leads, What we offer", "checked": day}],
        "batches": [{"id": "b1", "service": "a test pattern made by the encoder", "date": day, "what": "one ambient shot of four seconds", "credits": 0, "approved_by": "the selftest", "approved_on": day}],
        "environments": [{"id": "floor", "file": "ambient.mp4", "kind": "rendering", "source": "generated for the fixture, a test pattern", "captured": day, "batch": "b1"}],
        "music": {"file": "music.wav", "title": "Two tones", "licence": "generated by the encoder for the fixture, no licence needed", "source": "the selftest", "checked": day, "fade_out": 1.5},
        "screens": [
            {"id": "board", "frame": "desktop", "blocks": [
                {"type": "bar", "title": "Shifts", "action": "Today"},
                {"type": "list", "id": "rows", "rows": [{"title": "Morning", "sub": "Ana", "amount": "06:00", "avatar": True}, {"title": "Late", "sub": "Open", "amount": "14:00", "avatar": True, "tone": "accent"}]},
                {"type": "button", "id": "hand", "label": "Hand over"},
                {"type": "toast", "id": "done", "text": "Handed to Ben", "result": "ok", "hidden": True}]},
            {"id": "board-tall", "frame": "panel", "blocks": [
                {"type": "title", "text": "Shifts", "sub": "Today"},
                {"type": "card", "title": "Late", "text": "Open, from 14:00"},
                {"type": "button", "id": "hand", "label": "Hand over"},
                {"type": "toast", "id": "done", "text": "Handed to Ben", "result": "ok", "hidden": True}]}],
        "scenes": [
            {"id": "hook", "seconds": 4, "sees": "The shop floor at the change of shift", "environment": "floor",
             "text": {"en": "Every handover costs you a phone call", "de": "Jede Schichtübergabe kostet Sie einen Anruf"}},
            {"id": "handover", "seconds": 5.5, "sees": "The shift board: the late shift is handed over with one click", "usp": "two-taps", "features": ["handover"],
             "text": {"en": "ExampleCo hands a shift over in two taps", "de": "ExampleCo übergibt eine Schicht mit zwei Klicks"},
             "interface": {"screen": "board", "portrait": {"screen": "board-tall"},
                           "steps": [{"t": 0.9, "cursor": {"to": {"x": 78, "y": 82}}}, {"t": 1.5, "cursor": {"to": "hand", "click": True, "over": 0.8}},
                                     {"t": 3.0, "patch": [{"id": "done", "set": {"hidden": False}}], "cursor": {"hidden": True}}]}}],
        "films": [{"id": "leads", "audience": {"name": "Shift leads", "icp": "ICP-001"},
                   "sentence": {"en": "A shift is handed over in two taps", "de": "Eine Schicht ist mit zwei Klicks übergeben"},
                   "pains": [{"id": "calls", "rank": 1, "text": "Every handover is a phone call and a note that gets lost", "source": "value proposition by customer type, shift leads, What hurts", "checked": day}],
                   "scenes": [{"scene": "hook", "pain": "calls"}, {"scene": "handover", "pain": "calls"}],
                   "cta": {"en": "Ask for the pilot", "de": "Fragen Sie nach dem Pilot"}, "contact": "pilot at example dot test"}],
        "end": {"seconds": 3.5, "logo_seconds": 1.2}}
    brief = [("Audience", "Shift leads (ICP-001)"), ("Sentence to leave", "Shift leads: A shift is handed over in two taps"), ("Pain", "ICP-001: every handover is a phone call"),
             ("Offer", "A shift handed over in two taps"), ("Channel", "direct send by the founder"), ("Formats", "film 16:9, clip 9:16, one-pager"), ("Languages", "English, German"),
             ("Duration", "film 13 s, clip 8 s"), ("Budget", "0, direct channel only"), ("KPI", "meetings booked"), ("Calendar", "first send after the pilot"), ("CTA", "Ask for the pilot"),
             ("Do not show", "prices, names"), ("Depends on", "the pilot"), ("Status", "approved"), ("Owner", "the founder")]
    (folder / "campaign-brief-fixture.md").write_text("| Field | Value |\n|---|---|\n" + "".join(f"| {k} | {x} |\n" for k, x in brief), encoding="utf-8")
    cell = lambda t: f"<w:tc><w:p><w:r><w:t xml:space=\"preserve\">{html.escape(t)}</w:t></w:r></w:p></w:tc>"
    doc = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?><w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:body><w:tbl>"
           + "".join(f"<w:tr>{cell(k)}{cell(x)}</w:tr>" for k, x in [("Field", "Value")] + brief) + "</w:tbl></w:body></w:document>")
    with zipfile.ZipFile(folder / "campaign-brief-fixture.docx", "w") as z:
        z.writestr("word/document.xml", doc)
    return d, assets


def selftest(folder: Path | None, size: int, fps: int) -> None:
    """Build the fixture, run every check on it, render it in 16:9 and 9:16, read the files back, then show each check refusing a bad input."""
    today = datetime.date.today()
    tmp = None if folder else tempfile.mkdtemp(prefix="render-film-selftest-")
    root = fresh(Path(folder).expanduser() if folder else Path(tmp), "the selftest folder")
    if root.exists() and any(root.iterdir()) and folder:
        stop(f"the selftest folder already holds something, and this script overwrites nothing it did not make: {root}")
    root.mkdir(parents=True, exist_ok=True)
    bad, n = 0, 0

    def say(good: bool, what: str) -> None:
        nonlocal bad, n
        n += 1
        bad += 0 if good else 1
        print(("ok      " if good else "FAILED  ") + safe(what, 400))

    def problems(x: dict, **kw) -> list:
        return read_film(json.loads(json.dumps(x)), today, tiny=True, **kw)[0].P
    d, assets = fixture(root, today)
    v, plan = read_film(json.loads(json.dumps(d)), today, tiny=True, gate=False)
    say(not v.P, f"the fixture is valid data: 2 scenes, 1 audience, 1 USP, digest {plan['digest'][:16]}" + ("" if not v.P else f" ({v.P[0]})"))
    gated = problems(d)
    say(any("not approved" in p for p in gated), "the gate: without the owner's yes on the outline, nothing renders")
    d["outline"] = {"approved_by": "the selftest, standing in for the owner", "approved_on": today.isoformat(), "digest": plan["digest"]}
    say(not problems(d), "the gate: with the yes recorded on this digest, the data passes")
    x = json.loads(json.dumps(d))
    x["scenes"][1]["seconds"] = 6
    say(any("changed after it was approved" in p for p in problems(x)), "the gate: an outline changed after the yes is refused until it is shown again")
    for name in ("campaign-brief-fixture.md", "campaign-brief-fixture.docx"):
        bv = engine.V()
        check_brief(d, plan, read_brief(root / name), bv)
        say(not bv.P, f"the brief, read by name from {name}: audience, sentence, formats, languages, duration, do not show, status" + ("" if not bv.P else f" ({bv.P[0]})"))
    fields = read_brief(root / "campaign-brief-fixture.md")
    bv = engine.V()
    check_brief(d, plan, dict(fields, Languages="English, German, French, Italian"), bv)
    say(any("Languages" in p for p in bv.P), "the brief: languages the data does not carry are a difference, not a default")
    bv = engine.V()
    check_brief(d, plan, {k: x for k, x in fields.items() if k != "Sentence to leave"}, bv)
    say(any("broken hand-off" in p for p in bv.P), "the brief: a field renamed or missing is a broken hand-off")

    def twist(what: str, needle: str, change) -> None:
        x = json.loads(json.dumps(d))
        change(x)
        x.pop("outline", None)
        got = problems(x, gate=False)
        say(any(needle in p for p in got), f"refused: {what}" + ("" if any(needle in p for p in got) else f" (said instead: {got[:2]})"))
    old = (today - datetime.timedelta(days=FRESH_DAYS + 1)).isoformat()
    twist("a feature state read 8 days before the render", "is read again at its source", lambda x: (x["features"][0].update(read_on=old), x.update(generated=old)))
    twist("a price in a text when the brief bars prices", "bars prices", lambda x: x["scenes"][1]["text"].update(en="ExampleCo hands a shift over for CHF 49"))
    twist("a price on a screen of the interface", "bars prices", lambda x: x["screens"][0]["blocks"][1]["rows"][0].update(amount="€ 12"))
    twist("a name the brief bars", "which the brief bars", lambda x: x["screens"][0]["blocks"][0].update(title="Forbidden Holding"))
    twist("the brand name written another way", "the brand system writes", lambda x: x["scenes"][1]["text"].update(en="Example Co hands a shift over in two taps"))
    twist("a desktop screen in 9:16 with no stage of its own", "needs its own stage", lambda x: x["scenes"][1]["interface"].pop("portrait"))
    twist("the desktop screen given again as the 9:16 stage", "never the desktop screen again", lambda x: x["scenes"][1]["interface"]["portrait"].update(screen="board"))
    twist("a language the brief does not name", "not a language of the brief", lambda x: x["scenes"][0]["text"].update(fr="Chaque relève vous coûte un appel"))
    twist("an unreleased feature when the brief bars features not released", "the scene leaves the film", lambda x: x["brief"]["do_not_show"].append("unreleased features"))
    twist("scenes in the order of the product, not of the pains",
          "in the order of what this audience values",
          lambda x: (x["films"][0]["pains"].append({"id": "notes", "rank": 2, "text": "Notes get lost", "source": "the same page", "checked": today.isoformat()}), x["films"][0]["scenes"][0].update(pain="notes")))
    twist("two scenes that answer no pain", "at most one scene", lambda x: (x["scenes"].append(dict(x["scenes"][1], id="again")), x["films"][0]["scenes"][1].pop("pain"),
                                                                     x["films"][0]["scenes"].append({"scene": "again"})))
    twist("a hook that names no pain", "the first scene is the hook", lambda x: x["films"][0]["scenes"][0].pop("pain"))
    twist("two sentences in one scene", "more than one sentence", lambda x: x["scenes"][0]["text"].update(en="Every handover costs a call. And a note."))
    twist("a scene too short for its sentence to be read", "to let it be read", lambda x: x["scenes"][0].update(seconds=2))
    twist("a camera that moves while the cursor travels", "never both at once", lambda x: x["scenes"][1]["interface"]["steps"].insert(2, {"t": 1.6, "camera": {"zoom": 1.3, "to": "hand"}}))
    twist("a click on a bare point", "a click lands on a named block", lambda x: x["scenes"][1]["interface"]["steps"][0]["cursor"].update(click=True))
    twist("a generated image with no batch and no yes", "names its 'batch'", lambda x: x["environments"][0].pop("batch"))
    twist("an image block as the interface", "is not drawn in a film", lambda x: x["screens"][0]["blocks"].append({"type": "image", "asset": "shot"}))
    twist("a clip longer than the brief asks, which would cut the closing", "the closing is never cut", lambda x: x["brief"]["duration"].update(clip=6))
    twist("a closing too short to hold the complete logo", "is held for at least", lambda x: x["end"].update(seconds=2.5, logo_seconds=1.2))
    twist("an em dash in a text", "an em dash or an en dash", lambda x: x["scenes"][0].update(sees="The floor \u2014 at the change of shift"))
    twist("two films for one audience", "one film per audience", lambda x: x["films"].append(dict(x["films"][0], id="again")))

    # ---- several audiences: one line per audience in the brief, one film per audience, the clip of a USP cut from each film
    two = json.loads(json.dumps(d))
    two.pop("outline")
    two["films"].append(dict(two["films"][0], id="managers", audience={"name": "Plant managers", "icp": "ICP-002"},
                             sentence={"en": "Every handover leaves a trace", "de": "Jede Schichtübergabe hinterlässt eine Spur"}))
    v2, plan2 = read_film(json.loads(json.dumps(two)), today, tiny=True, gate=False)
    both = dict(fields, **{"Audience": "Shift leads (ICP-001)\nPlant managers (ICP-002)", "Sentence to leave": "Shift leads: A shift is handed over in two taps\nPlant managers: Every handover leaves a trace"})
    bv = engine.V()
    check_brief(two, plan2, both, bv)
    say(not v2.P and not bv.P and len(plan2["films"]) == 2, "several audiences: the brief writes one 'audience: value' line per audience, the data one film per audience" + ("" if not (v2.P + bv.P) else f" ({(v2.P + bv.P)[0]})"))
    say(all(list(fp["clips"]) == ["two-taps"] for fp in plan2["films"].values()), "several audiences: the clip of a USP is cut from each audience film where that USP appears")
    bv = engine.V()
    check_brief(two, plan2, dict(both, **{"Sentence to leave": "Shift leads: Every handover leaves a trace\nPlant managers: A shift is handed over in two taps"}), bv)
    say(sum("is not the sentence of film" in p for p in bv.P) == 2, "several audiences: a sentence given to the wrong audience is refused, for each film")
    bv = engine.V()
    check_brief(d, plan, dict(fields, **{"Do not show": "prezzi, nomi, gruppo"}), bv)
    say(any("bars group" in p for p in bv.P) and brief_langs("German; it is the beachhead", ["de"]) == ["de"],
        "the brief: what it bars is read in the owner's language, and a word of prose is never taken for a language code")

    # ---- the three errors a film engine has made before, each with its check, each shown on a bad input
    say(bool(lint_page('<style>.cap{left:6%%;top:12%}</style>')), "refused: a doubled percent sign in a style (an unformatted string, invalid CSS): " + (lint_page('<style>.cap{left:6%%}</style>') or ["not caught"])[0][:90])
    say(not lint_page('<style>.cap{left:6%;top:12%}</style><p style="width:50%"></p>'), "passes: the same style with single percent signs")
    sparse = intra_problem(assets / "ambient.mp4")
    say(bool(sparse), "refused: a video without dense keyframes: " + str(sparse)[:110])
    to_intra(assets / "ambient.mp4", root / "ambient-intra.webm", fps, 320, 180)
    frames, keys = keyframes(root / "ambient-intra.webm")
    say(intra_problem(root / "ambient-intra.webm") is None and frames == keys > 0, f"passes: the same footage re-encoded all-intra: {keys} keyframes in {frames} frames")
    fp = plan["films"]["leads"]
    total, logo_f = round(fp["duration"] * fps), -(-round(fp["logo_at"] * fps * 1000) // 1000)
    scene = (round(fp["scenes"][1]["t0"] * fps), round(fp["scenes"][1]["t1"] * fps))
    early = check_cut([scene, (logo_f - fps // 2, total - fps)], fps, fp["logo_at"], fp["duration"])
    say(bool(early), "refused: a clip cut before the logo is complete: " + str(early)[:110])
    say(bool(check_cut([scene, (logo_f - 3, total)], fps, fp["logo_at"], fp["duration"])), "refused: an ending taken from before the logo is complete")
    say(check_cut([scene, (logo_f, total)], fps, fp["logo_at"], fp["duration"]) is None, f"passes: the ending from frame {logo_f}, the complete logo, to the last frame {total}")

    # ---- the render: the film in 16:9, the clip of its USP in 9:16, both languages, read back with the probe
    data = root / "product-film-fixture.json"
    data.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    out = root / "out"
    cmd = [sys.executable, "-B", str(Path(__file__).resolve()), str(data), str(out), "--brief", str(root / "campaign-brief-fixture.docx"), "--size", str(size), "--fps", str(fps),
           "--register", str(root / "clips.json"), "--tiny"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3000)
    print("".join("        | " + line + "\n" for line in r.stdout.splitlines()), end="")
    say(r.returncode == 0, "the fixture renders: exit 0" if r.returncode == 0 else f"the fixture renders: exit {r.returncode}: {safe(r.stderr.strip()[-300:], 300)}")
    if r.returncode == 0:
        kit = json.loads((out / "product-film-fixture-kit.json").read_text(encoding="utf-8"))
        say(len(kit["pieces"]) == 4 and len(kit["contact_sheets"]) == 4, f"what was made is what the brief names: {len(kit['pieces'])} files (a film in 16:9 and a clip in 9:16, in en and de), {len(kit['contact_sheets'])} contact sheets")
        for m in kit["pieces"]:
            pr = json.loads(run([shutil.which("ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", out / m["file"]], "the probe").stdout)
            vs = next(s for s in pr["streams"] if s["codec_type"] == "video")
            want = (round(FRAME[m["aspect"]][0] * size / 540), round(FRAME[m["aspect"]][1] * size / 540))
            good = (vs["width"], vs["height"]) == (want[0] + want[0] % 2, want[1] + want[1] % 2) and abs(float(pr["format"]["duration"]) - m["seconds"]) < .06 and abs(m["loudness_lufs"] - LUFS) <= LUFS_TOL
            say(good, f"{m['file']}: {vs['width']}x{vs['height']}, {float(pr['format']['duration']):.2f} s (plan {m['seconds']:.2f}), {vs['r_frame_rate']} fps, {m['loudness_lufs']:g} LUFS (target {LUFS:g}), "
                      f"stamps {m['stamps'] or 'none'}")
        say(all(m["stamps"] == {"handover": "Coming soon"} for m in kit["pieces"]), "the stamp follows the state read at the code host: 'in build' gives Coming soon on the scene, in every file")
        say(kit["music"]["licence"] and kit["outline"]["digest"] == plan["digest"] and kit["batches"] and kit["features"][0]["read_on"] == today.isoformat(),
            "the kit carries the music licence, the credits per batch, the approved outline and the feature states with their date")
        reg = json.loads((root / "clips.json").read_text(encoding="utf-8"))
        x = json.loads(json.dumps(d))
        x["features"][0].update(state="released", release="1.4.0")
        say(len(reg["clips"]) == 4 and len(stale_rows(x, reg)) == 4, "the register holds a row per file, and a feature released since the render makes all four stale")
        again = subprocess.run(cmd, capture_output=True, text=True, timeout=3000)
        say(again.returncode != 0 and "overwrites nothing silently" in again.stderr, "refused: a second render into the same folder, without --replace: nothing is overwritten silently")
    print(f"\nselftest: {n - bad} of {n} checks as expected" + ("" if not bad else f", {bad} NOT") + f". Files in {root}" + ("" if folder else " (a temporary folder: copy what you want to keep)"))
    sys.exit(1 if bad else 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if "--selftest" in sys.argv[1:2]:
        st = argparse.ArgumentParser(description="render_film.py --selftest: a two-scene fixture, every check, a real render")
        st.add_argument("--selftest", action="store_true")
        st.add_argument("folder", nargs="?", help="an empty folder to keep the fixture and what it renders (default: a temporary one)")
        st.add_argument("--size", type=int, default=360)
        st.add_argument("--fps", type=int, default=15)
        s = st.parse_args()
        selftest(s.folder, s.size, s.fps)
    ap.add_argument("data", help="the data file the skill wrote: product-film-<slug>.json")
    ap.add_argument("out", nargs="?", help="the folder to write into")
    ap.add_argument("--outline", nargs="?", const="-", metavar="FILE", help="write the outline to approve (to FILE, or to the terminal) with its digest; the gate is not asked for")
    ap.add_argument("--check-only", action="store_true", help="run every check, the ones in the browser included, and render nothing")
    ap.add_argument("--brief", metavar="FILE", help="the campaign brief the film serves (.docx, or its table as .md): the data is held to it, field by field, by name")
    ap.add_argument("--assets", metavar="FOLDER", help="the folder with the fonts, the mark, the environments and the music (default: <data file name>-assets)")
    ap.add_argument("--film", action="append", metavar="ID", help="only this film (may repeat); default: one per audience of the data")
    ap.add_argument("--aspect", action="append", choices=tuple(FRAME), help="only this format, among those the brief names (may repeat)")
    ap.add_argument("--lang", action="append", metavar="CODE", help="only this language, among those the brief names (may repeat)")
    ap.add_argument("--fps", type=int, default=30, help="frames per second, 10 to 60 (default 30)")
    ap.add_argument("--size", type=int, default=1080, help="the short side in pixels, even, 360 to 2160 (default 1080)")
    ap.add_argument("--no-clips", action="store_true", help="render the films and leave the clips for another run")
    ap.add_argument("--register", metavar="FILE", help="write the rows of what was rendered in this clips.json; with --check-only, list the rows that are now stale")
    ap.add_argument("--keep-frames", action="store_true", help="keep the working folder with the pages and the numbered frames")
    ap.add_argument("--replace", action="store_true", help="render again over the files of an earlier render, or write the outline over an earlier one; without it nothing is overwritten")
    ap.add_argument("--tiny", action="store_true", help=argparse.SUPPRESS)      # the selftest's fixture: two scenes, a few seconds
    a = ap.parse_args()
    if not 10 <= a.fps <= 60 or not 360 <= a.size <= 2160 or a.size % 2:
        stop("--fps is 10 to 60, --size is an even number from 360 to 2160")
    src = fresh(Path(a.data).expanduser(), "the data file")
    d = engine.load(src, "data file")
    today = datetime.date.today()
    v, plan = read_film(d, today, tiny=a.tiny, gate=a.outline is None)
    if a.brief and not v.P:
        check_brief(d, plan, read_brief(Path(a.brief).expanduser()), v, gate=a.outline is None)
    A, more = ({}, [])
    if not v.P and a.outline is None:
        A, more = read_media(d, fresh(Path(a.assets).expanduser() if a.assets else src.with_name(src.stem + "-assets"), "the assets folder"))
    problems = v.P + more
    for k, asked, known in (("--film", a.film, list(plan["films"])), ("--lang", a.lang, plan["langs"]), ("--aspect", a.aspect, list(dict.fromkeys(x for _, x in plan["formats"])))):
        for x in asked or []:
            if x not in known and not problems:
                problems.append(f"{k} {safe(x, 20)}: the brief and the data name {', '.join(known) or 'none'}. Formats and languages come from the brief; this option only narrows them")

    def refuse(P: list, what: str) -> None:
        print(f"{len(P)} problem(s) in {safe(src)}, {what}:")
        for p in P:
            print("  " + safe(p, 500))
        sys.exit(1)
    reg = fresh(Path(a.register).expanduser(), "the register") if a.register else None
    if a.check_only and reg is not None and isinstance(d.get("features"), list):
        late = stale_rows(d, engine.load(reg, "register"))     # said before anything else: a state that changed also changes the outline, and marketing is told either way
        for row in late:
            print(safe(row, 400))
        print(f"register {safe(reg)}: {len(late)} stale film or clip row(s)" + (": tell marketing, with the reason; nothing is re-rendered here" if late else ""))
    if problems:
        refuse(problems, "nothing rendered")
    films, langs = a.film or list(plan["films"]), a.lang or plan["langs"]
    lengths = ", ".join("{} {:g} s".format(k, f["duration"]) for k, f in plan["films"].items())
    line = (f"film, {len(plan['films'])} audience(s), {sum(len(f['scenes']) for f in plan['films'].values())} scene(s), {lengths}, "
            f"clips: {sum(len(f['clips']) for f in plan['films'].values())}, "
            f"formats {', '.join(p + ' ' + x for p, x in plan['formats'])}, languages {', '.join(plan['langs'])}, outline {plan['digest'][:16]}")
    if a.outline is not None:
        text = outline_md(d, plan)
        if a.outline == "-":
            print(text)
        else:
            op = fresh(Path(a.outline).expanduser(), "the outline file")
            if op.exists() and (op.resolve() == src.resolve() or not a.replace):
                stop(f"{op} already exists and this script overwrites nothing silently: give another name, or --replace to write the outline over the earlier one")
            op.write_text(text, encoding="utf-8")
            print(f"ok   {safe(src)}: {line}\noutline written to {safe(a.outline)}: show it to the owner; the yes is recorded in the data as 'outline' with this digest")
        return
    if not a.check_only and not a.out:
        stop("give the folder to write into, or --check-only, or --outline")
    out, kept = None, ((), ())
    if not a.check_only:
        out = fresh(Path(a.out).expanduser(), "the output folder")
        names = targets(plan, films, langs, [x for x in dict.fromkeys(x for _, x in plan["formats"]) if not a.aspect or x in a.aspect], src.stem, a.no_clips)
        if len(set(names)) != len(names):
            stop("two pieces would be written under one name: the id of a film and the id of a USP collide. Rename one")
        if out.exists() and not out.is_dir():
            stop(f"the output is a folder: {out}")
        kept = earlier_kit(out, src.stem, plan["digest"], a.replace, names) if out.exists() else kept
        out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="render-film-")) if out is None else fresh(out / f"work-{src.stem}", "the working folder")
    if out is not None:
        if work.exists() and any(work.iterdir()):
            stop(f"the working folder already holds something, and this script overwrites nothing it did not make: {work}")
        work.mkdir(exist_ok=True)
    try:
        P, made, sheets = render(d, plan, A, work, out, a, films, langs, src.stem, today)
    finally:
        if out is None or not a.keep_frames:
            shutil.rmtree(work, ignore_errors=True)
    if P:
        refuse(P, "nothing is delivered" if out is None else "what was written is not delivered")
    states = ", ".join(f"{f['id']} {f['state']} (read {f['read_on']})" for f in d["features"])
    if out is None:
        print(f"ok   {safe(src)}: {line}")
        print(f"checked in the browser, per film, language and format: boxes against the layout dictionary, text inside its box, {LINE_WORDS} words a line at most, token colours, embedded fonts, "
              f"the brand name, what the brief bars, the stamps, the closing; ambient video all-intra; cuts against the complete logo")
        print(f"features: {states}")
        return
    deliver(d, plan, made, sheets, out, src.stem, today, reg, kept)
    print(f"ok   {safe(src)}: {line}\nfeatures: {states}")


if __name__ == "__main__":
    main()
