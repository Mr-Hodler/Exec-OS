#!/usr/bin/env python3
"""Build one interactive page that shows a product, from a data file the skill writes.

    python3 -B build_demo.py product-demo-<slug>.json product-demo-<slug>.html   # build the page
    python3 -B build_demo.py product-demo-<slug>.json --check                    # validate only, list every problem
    python3 -B build_demo.py data.json out.html --theme theme.json               # skin it with a product's own tokens
    python3 -B build_demo.py data.json out.html --assets folder                  # the images it may embed (default: <data name>-assets)
    python3 -B build_demo.py data.json --check --register clips.json             # also say which rendered clips are now stale
    python3 -B build_demo.py data.json out.html --css theme.css                  # a full theme file, checked, after the engine's styles
    python3 -B build_demo.py --check-export export.json                          # the export of a page built by hand, held to the same rules

Four modes, chosen by the data's `mode`:
  demonstration  the product in use: scenarios played on a simulated stage (a map of moving things, a device
                 with wireframe screens, or a flow of boxes and links), the decision the product takes, the log,
                 a player with a timeline; then how it works, why it matters, compared; and what is built today.
  direction      a paged deck for a group that must decide which product to build: a cover with one question,
                 chapters that each ask a decision, comparisons, objections, patterns with sources, options,
                 proposed screens, the decision asked, the order of what ships.
  clip           one feature, one job to be done, six to thirty seconds, made to be posted: an opening frame, the
                 action with a cursor and a camera, the result held, an end card. It carries the state of the feature
                 as it was read at the code host, and stamps every frame of a feature that is not released.
  prototype      the product to try, alone or as one to four ways of building the same thing: a device the viewer
                 taps, which keeps its state from screen to screen; walkthroughs that play it and can be stopped;
                 a compare view with two devices on one clock; the facts of each way with their sources, and what
                 the page itself counted by playing every walkthrough; around it the brief, what to judge and what
                 not, how we got here, the decision asked. A prototype is a small state machine over a closed
                 grammar (variables, placeholders with a format, one comparison, eleven actions): no expression is
                 ever evaluated, and the validator plays every walkthrough before anything is built.

The stage is a map, a screen, a flow or an object (a physical product drawn from a closed list of shapes). A screen
may be a wireframe, the same wireframe wearing the product's tokens, or a real image: a frame exported from the design
tool or a screenshot of a build, embedded from an assets folder with where it came from.

One self-contained file: no network (a content security policy forbids it), no dependency, opens from disk in any
browser and prints. The data is embedded as JSON and drawn by the script inside the page; nothing from the data is
ever inserted as markup, no address is built from it (the page writes only its own fragment: a page number, or the
plain id of a scenario and a time), and nothing is stored in the browser. An image is embedded by this script from
the bytes of a file it checked, never from a string of the data. The page exposes one small fixed interface,
`window.productDemo` (ready, duration, seek, chrome; scenario or flow to choose what is stepped), so that
scripts/render_clip.py can step it frame by frame. Every key is named in
a closed list here: an unknown key, an id that does not resolve, a figure without its source, a scenario that ends
without a decision, a comparison the product wins in every column, a value shaped like a secret: all are refused,
and nothing is written. references/data-schema.md is the schema in prose.

What a page says beyond the device is checked on its words: every sentence that compares is a claim with an assertion
the engine evaluates (a false one refuses the build); effort is counted beyond taps (hardware, paper, secrets, outside
parties, weighed, competitors scored the same way); threats are judged per variant against a checklist and every
variant loses one; an assumption switch judges the target as finished beside what is built today; sources are one
numbered list; a tab has a budget of words; a point is said once; a glossary defines the terms. The same checks run on
the export of a page built by hand. The page's own code is linted at every build: one scope, each name declared once,
one class one meaning, and a theme file within its rules.

The look follows the page of engineering-stack-report: quiet neutral chrome, one accent, colour where it carries meaning.
That design follows the unslop method by Damir Sokolovsky (@heydamir), licensed CC BY 4.0. Keep this credit in any copy.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

MODES = ("demonstration", "direction", "clip", "prototype")
# What is real and what is not, wherever something is shown that a viewer could take for the product itself.
STATUSES = ("live", "built", "in test", "simulated", "designed", "planned")
AUDIENCES = ("investor", "customer", "partner", "press", "internal")
OUTSIDE = ("investor", "customer", "partner")           # in front of these, "built today" is never left out
TONES = ("ok", "warn", "stop", "info", "dim")
VERDICTS = ("ok", "warn", "stop", "info")
BASES = ("estimate", "simulated")
STAGES = ("map", "screen", "flow", "object")
ASPECTS = ("16:9", "1:1", "4:5", "9:16")               # a clip is laid out for one of these; one aspect per channel
FIDELITIES = ("wireframe", "styled", "captured")       # blocks, blocks wearing the product's tokens, a real image
FEATURE_STATES = ("planned", "in build", "merged", "released")
ASSET_KINDS = ("design frame", "build screenshot", "rendering", "photo")
REAL_KINDS = ("design frame", "build screenshot", "photo")     # a rendering is never proof of the product
VIAS = ("cut", "fade", "slide")
CURSORS = ("pointer", "touch")
PART_SHAPES = ("rect", "rounded", "circle", "line", "polygon", "image")
PART_FILLS = ("body", "shell", "dark", "accent", "glass", "metal", "none")
LIGHTS = ("ok", "warn", "stop", "info", "off")
SIDES = ("left", "right", "top", "bottom")
RADII = ("button", "card", "input", "chip", "modal", "toast")
PRINTS = ("current", "all scenarios")
FRAMES = ("phone", "desktop", "panel")
SHAPES = ("circle", "square", "triangle", "diamond")
ZONE_STATES = ("idle", "watch", "alert", "ok")
ORIGINS = ("use case", "customer case")
CELLS = ("full", "partial", "none", "unknown")
RANK = {"full": 3, "partial": 2, "none": 1}
STAMPS = ("draft", "final")
PAGE_KINDS = ("cover", "compare", "objections", "patterns", "options", "screens", "decision", "roadmap", "text")
CHOICE_KINDS = ("compare", "options", "decision", "roadmap")      # the kinds that put a choice in front of the group
OBJECTION_STATES = ("answered", "open", "moved")
BLOCK_TONES = ("accent", "dim")
# A prototype: a small state machine over a closed grammar. Variables of four types, placeholders with one of seven
# formats, conditions that are one comparison, actions from one list. Nothing in it is an expression.
VAR_TYPES = ("number", "text", "boolean", "list")
FORMATS = ("plain", "integer", "decimal", "currency", "percent", "date", "count")
OPS = ("is", "is not", "above", "at least", "below", "at most")
GO_VIAS = ("push", "back", "modal", "fade", "none")
SCREEN_KINDS = ("screen", "sheet", "dialog")
KEYS = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "back", "clear")
ALIGNS = ("left", "center", "right")
WEIGHTS = ("regular", "medium", "bold")
FACT_KINDS = ("effort", "dependency", "risk", "reversibility", "what the user must do", "what the user must know", "works offline", "built today",
              "source in the repository", "source in the design tool", "other")
WEIGHS = ("for", "neutral", "against")
TRAIL_RESULTS = ("kept", "dropped", "learned")
BRIEF_ROLES = ("today", "reference", "target")
# The caps a prototype is held to, here and in the page: actions in one tap, actions run from one tap, steps and actions
# in one walkthrough, rows in a list, characters in a text variable and in what is typed, the size of a number, screens to go back through.
TAP_ACTIONS, CHAIN_CAP, FLOW_STEPS, FLOW_CAP, LIST_MAX, TEXT_MAX, TYPED_MAX, NUM_MAX, STACK_MAX = 8, 32, 40, 400, 24, 60, 40, 1_000_000_000, 16
# Wireframe primitives: type -> (required, optional). Every block may also carry id, tone and hidden.
BLOCKS = {
    "bar": ((), ("title", "back", "action")), "title": ((), ("text", "sub")), "text": ((), ("text", "lines")),
    "list": (("rows",), ()), "card": ((), ("title", "text", "blocks")), "button": ((), ("label", "kind")),
    "chips": ((), ("items", "count", "active")), "input": ((), ("label", "value", "placeholder")), "toggle": ((), ("label", "on")),
    "figure": (("value",), ("label",)), "chart": (("values",), ("kind", "label")), "tabs": ((), ("items", "count", "active")),
    "toast": (("text",), ("result",)), "modal": (("title",), ("text", "actions")), "image": (("asset",), ("fill", "regions")),
}
ROW_KEYS = ("title", "sub", "amount", "avatar", "tone")
# The fixed words of the page. A `labels` object may translate them; nothing else on the page is translated.
LABEL_KEYS = (
    "How it works", "Why it matters", "Compared", "Target product", "Built today", "Scenarios", "Where it stops", "Decision", "No decision yet", "Log", "Nothing logged yet",
    "Play", "Pause", "Restart", "Speed", "Timeline", "Never done", "Source", "checked",
    "Today", "With the product", "Legend", "full", "partial", "none", "unknown", "use case", "customer case",
    "Light", "Dark", "Draft", "Final", "Index", "Previous", "Next", "Close", "Recommended", "Gains", "Costs", "What is asked", "Asked of", "By when", "If nobody decides",
    "Earns", "Said against", "Answer", "answered", "open", "moved to chapter", "To confirm", "Record", "Evidence", "Decision asked", "Dates from",
    "Tour", "Notes", "Provenance", "Sources of what is shown", "Scenarios and their decisions", "Fidelity", "wireframe", "styled", "captured",
    "design frame", "build screenshot", "photo", "Design tokens", "Feature", "Controls", "read",
    "Brief", "Compare", "How we got here", "Walkthroughs", "Stop", "Reset", "Expand", "Captions", "Reduce motion", "Hint", "Judge this", "Not this",
    "Decided by", "Held in", "If it changes", "What changes", "What does not", "Reference", "Target", "Facts", "user actions", "screens", "things typed", "Assumes",
    "Tried", "kept", "dropped", "learned", "for", "neutral", "against", "Left", "Right", "Try it", *FACT_KINDS[:-1],
    "Prototype", "Sources", "What is shown", "30 seconds", "Play on both phones", "Glossary", "See", "Complexity", "Threats", "Weight", "Score", "Open items", "Judged as",
    "Checklist", "Omitted", "below", "at most", "equal to", "at least", "above", "threats it fails", "threats it loses", "threats it holds", "facts for", "facts against",
    "hardware to own", "paper to keep", "secrets to remember", "outside parties to trust", "consumer custody",
)
# The words that say what is real. They are the engine's: the page takes them from its own table for the page's `lang`
# (en, it, de, fr, es, pt), never from `labels`, so that no data file can turn "simulated" or "coming soon" into something softer.
OWN_WORDS = (*STATUSES, *BASES, "Everything shown is the target product, simulated.", "Coming soon", "Concept", "Rendering", "in build", "merged", "released",
             "counted from the prototype", "decided elsewhere", "not applicable", "holds", "holds in part", "fails", "computed by the page")
THEME_KEYS = {"name", "mode", "accent", "accent_ink", "neutral", "font", "mono", "display", "radius", "radii", "surface", "source", "checked"}
THEME_MODES = ("dark", "light", "auto")
THEME_NEUTRALS = ("graphite", "warm", "ink")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
FONT = re.compile(r"[A-Za-z0-9 ,'\"-]{1,120}")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}")
ASSET_FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")          # one file name: no folder, no way up
REF = re.compile(r"[A-Za-z0-9#][A-Za-z0-9#_./@ -]{0,59}")            # an issue, a change, a branch, a release: kept as text
RESERVED = {"constructor", "prototype", "hasOwnProperty", "toString", "valueOf"}
LANG = re.compile(r"[a-z]{2,3}(-[A-Z]{2})?")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
MONTH = re.compile(r"\d{4}-\d{2}(-\d{2})?")
HHMM = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
S, M, L = 80, 180, 700                                   # caps: a label, a title or a line, a paragraph
MAX_BYTES, MAX_STR, MAX_T = 2_000_000, 900, 900
MAX_ASSET, MAX_ASSETS, MAX_SIDE = 1_500_000, 6_000_000, 8000    # one image, all the images of a page, the side of an image in pixels
CLIP_MIN, CLIP_MAX, HOLD, CAPTION_WORDS = 6, 30, 1.5, 7         # a clip in seconds; how long its result is held; a lower third in words
# A figure in prose: a percentage, a multiple, an amount of money, a quantity in thousands or millions.
FIGURE = re.compile(r"(?<![A-Za-z0-9])(?:[$€£]\s?\d|(?:CHF|EUR|USD|GBP)\s?\d|\d[\d.,']*\s?(?:%|x\b|[kKM]\b|bn\b|(?:CHF|EUR|USD|GBP)\b))")
ADDRESS = re.compile(r"[A-Za-z][A-Za-z0-9+.-]{1,20}://|\bwww\.[A-Za-z0-9-]+\.|\b(?:javascript|vbscript)\s*:|\bdata\s*:\s*[a-z]+/[a-z0-9.+-]+\s*[;,]"
                     r"|\bfile\s*:\s*[/\\]|\bmailto\s*:\s*[^\s@]+@", re.I)
# A net, not a guarantee: shapes of values that have no place in a demonstration.
TOKEN_SHAPES = re.compile(
    r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,200}"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,300}|\bgithub_pat_[A-Za-z0-9_]{30,300}|\bglpat-[A-Za-z0-9_-]{16,300}"
    r"|\bnpm_[A-Za-z0-9]{30,200}|\bpypi-[A-Za-z0-9_-]{40,400}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,300}|\b[sr]k_(live|test)_[A-Za-z0-9]{16,300}|\bsk-[A-Za-z0-9_-]{20,300}"
    r"|\bSG\.[A-Za-z0-9_-]{16,100}\.[A-Za-z0-9_-]{16,100}|\bGOCSPX-[A-Za-z0-9_-]{20,100}"
    r"|\beyJ[A-Za-z0-9_-]{15,2000}\.[A-Za-z0-9_-]{15,2000}\.")
SECRET_WORD = r"(?:pass(?:word|wd)?|secret|token|api[_-]?key|private[_-]?key|credential)"
SECRET_KEY = re.compile(SECRET_WORD, re.I)
ASSIGN = re.compile(r"(?<![A-Za-z0-9_.-])[A-Za-z0-9_.-]{0,40}" + SECRET_WORD + r"[A-Za-z0-9_.-]{0,40}\s{0,5}([=:])\s{0,5}['\"]?([^\s'\",;]{1,300})", re.I)


def safe(s, n: int = 160) -> str:
    """A string from the data, made harmless for a terminal: nothing invisible, a bounded length."""
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "…"


def secret_in(text: str) -> bool:
    if TOKEN_SHAPES.search(text):
        return True
    for sep, val in ASSIGN.findall(text):
        name = bool(re.fullmatch(r"[A-Z][A-Z0-9_]*", val)) or val[:1] in "$<{" or set(val) <= set("*xX.")
        mixed = bool(re.search(r"[A-Za-z]", val) and re.search(r"\d", val))
        if not name and len(val) >= 8 and (sep == "=" or (mixed and len(val) >= 12)):
            return True
    return False


class V:
    """Collects every problem, each with the place it was found. Every object is read against a closed key list."""

    def __init__(self) -> None:
        self.P: list[str] = []
        self.assets: dict | None = None        # id -> asset, where the mode has assets; None where it has none
        self.used: set = set()                 # the assets a block or a part shows
        self.proto: dict | None = None         # the variant being read, while the screens of a prototype are checked
        self.once = False                      # a prototype reads its shared screens once per variant: the same problem is said once
        self.counts: list = []                 # per variant, what each walkthrough counts once played
        self.report: list = []                 # what the checks of the words found to be true: claims that hold, words per tab

    def err(self, where: str, msg: str) -> None:
        if len(self.P) < 200 and not (self.once and f"{where}: {msg}" in self.P):
            self.P.append(f"{where}: {msg}")

    def obj(self, v, where: str, req=(), opt=()) -> bool:
        if not isinstance(v, dict):
            self.err(where, "must be an object")
            return False
        stray = sorted(safe(k, 40) for k in v if k not in req and k not in opt)
        if stray:
            self.err(where, f"keys that are not part of the schema: {', '.join(stray)}")
        for k in req:
            if k not in v:
                self.err(where, f"'{k}' is required")
        return True

    def text(self, d: dict, k: str, where: str, n: int = M) -> bool:
        if k not in d:
            return False
        v = d[k]
        if not isinstance(v, str) or not v.strip():
            self.err(where, f"'{k}' is a text, not empty")
        elif len(v) > n:
            self.err(where, f"'{k}' is {len(v)} characters, at most {n}")
        else:
            return True
        return False

    def texts(self, d: dict, k: str, where: str, lo: int, hi: int, n: int = M) -> list:
        if k not in d:
            return []
        v = d[k]
        if not isinstance(v, list) or not lo <= len(v) <= hi or any(not isinstance(x, str) or not x.strip() or len(x) > n for x in v):
            self.err(where, f"'{k}' is a list of {lo} to {hi} texts of at most {n} characters")
            return []
        return v

    def enum(self, d: dict, k: str, where: str, allowed) -> bool:
        if k in d and (not isinstance(d[k], str) or d[k] not in allowed):
            self.err(where, f"'{k}' is one of: {', '.join(allowed)}")
            return False
        return k in d

    def flag(self, d: dict, k: str, where: str) -> None:
        if k in d and not isinstance(d[k], bool):
            self.err(where, f"'{k}' is true or false")

    def num(self, d: dict, k: str, where: str, lo: float, hi: float, whole: bool = False) -> bool:
        if k not in d:
            return False
        v = d[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not lo <= v <= hi or (whole and v != int(v)):
            self.err(where, f"'{k}' is a {'whole ' if whole else ''}number from {lo} to {hi}")
            return False
        return True

    def rows(self, d: dict, k: str, where: str, lo: int, hi: int) -> list:
        """A list of objects, within its size; returns the objects only, each with its place."""
        if k not in d:
            return []
        v = d[k]
        if not isinstance(v, list) or not lo <= len(v) <= hi:
            self.err(where, f"'{k}' is a list of {lo} to {hi} items")
            return []
        return [(x, f"{where}.{k}[{i}]") for i, x in enumerate(v)]

    def ids(self, rows: list, what: str) -> dict:
        """The id of each row: a short plain name, unique in its list. Returns id -> row."""
        seen: dict = {}
        for x, where in rows:
            if not isinstance(x, dict):
                continue
            i = x.get("id")
            if not isinstance(i, str) or not ID.fullmatch(i) or i in RESERVED:
                self.err(where, f"'id' is a short name for this {what}: letters, digits, dot, hyphen, underscore, starting with a letter or digit")
            elif i in seen:
                self.err(where, f"id '{i}' is used twice among the {what}s")
            else:
                seen[i] = x
        return seen

    def ref(self, d: dict, k: str, where: str, known: dict, what: str) -> bool:
        if k not in d:
            return False
        if not isinstance(d[k], str) or d[k] not in known:
            self.err(where, f"'{k}': there is no {what} called {safe(d[k], 40)}")
            return False
        return True

    def sourced(self, d: dict, where: str, need: bool = False) -> bool:
        """A fact about the world carries its source and the date it was checked, or says it is an estimate or simulated."""
        self.text(d, "source", where, M)
        if "checked" in d and not (isinstance(d["checked"], str) and MONTH.fullmatch(d["checked"])):
            self.err(where, "'checked' is the date the source was checked: YYYY-MM or YYYY-MM-DD")
        if ("source" in d) != ("checked" in d):
            self.err(where, "'source' and 'checked' go together: what was read, and when")
        self.enum(d, "basis", where, BASES)
        has = "source" in d or "basis" in d
        if need and not has:
            self.err(where, "a figure is shown without its source: add 'source' and 'checked', or 'basis' estimate or simulated")
        return has

    def figures(self, d, where: str, covered: bool) -> None:
        """Prose that holds a figure needs a source or a basis on its block. Wireframe content is placeholder and is not read."""
        if covered:
            return

        def walk(v, depth=0):
            if isinstance(v, str):
                return bool(FIGURE.search(v))
            if isinstance(v, dict):
                return any(walk(x, depth + 1) for k, x in v.items() if k not in ("wire", "blocks", "stage", "steps", "theme", "labels"))
            if isinstance(v, list):
                return any(walk(x, depth + 1) for x in v)
            return False
        if walk(d):
            self.err(where, "holds a figure (a percentage, a multiple, an amount) with no source: add 'source' and 'checked', or 'basis' estimate or simulated")


def scan(d, v: V) -> None:
    """Every string in the file: no secret, no address, nothing invisible, a bounded length and depth."""
    count = 0

    def walk(x, path, key="", depth=0):
        nonlocal count
        count += 1
        if depth > 14 or count > 60000:
            if depth > 14:
                v.err(path, "nested too deep for a demonstration")
            return
        if isinstance(x, dict):
            for k, y in x.items():
                if not isinstance(k, str) or len(k) > 60 or k == "__proto__":
                    v.err(path, f"a key that cannot be a name: {safe(k, 40)}")
                walk(y, f"{path}.{safe(k, 40)}", str(k), depth + 1)
        elif isinstance(x, list):
            for i, y in enumerate(x):
                walk(y, f"{path}[{i}]", key, depth + 1)
        elif isinstance(x, str):
            if len(x) > MAX_STR:
                v.err(path, f"{len(x)} characters is too long: a page shows lines, not documents")
            if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Zl", "Zp") for ch in x):
                v.err(path, "holds a control or invisible character")
            if ADDRESS.search(x):
                v.err(path, "holds an address: name the source in words (who published it, its title), the page builds no link")
            keyed = bool(SECRET_KEY.search(key)) and len(x) >= 8 and " " not in x and bool(re.search(r"[A-Za-z]", x) and re.search(r"\d", x))
            if keyed or secret_in(x):
                v.err(path, "looks like a secret value: it has no place in a demonstration")
        elif isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
            v.err(path, "is not a finite number")
    try:
        walk(d, "data")
    except RecursionError:
        v.err("data", "nested too deep to read")
    if count > 60000:
        v.err("data", "too many values for one page")


def check_theme(t, v: V, where: str = "theme") -> None:
    """The skin: colours as #rrggbb, two font stacks in plain characters, a radius. Every key is named."""
    if not v.obj(t, where, (), tuple(sorted(THEME_KEYS))):
        return
    v.text(t, "name", where, 60)
    v.enum(t, "mode", where, THEME_MODES)
    v.enum(t, "neutral", where, THEME_NEUTRALS)
    for k in ("accent", "accent_ink", "surface"):
        if k in t and not (isinstance(t[k], str) and HEX.fullmatch(t[k])):
            v.err(where, f"'{k}' is a colour written as #rrggbb")
    for k in ("font", "mono", "display"):
        if k in t and not (isinstance(t[k], str) and FONT.fullmatch(t[k])):
            v.err(where, f"'{k}' is a list of font names: letters, digits, spaces, commas, quotes and hyphens, at most 120 characters")
    v.num(t, "radius", where, 0, 20, whole=True)
    if "radii" in t and v.obj(t["radii"], where + ".radii", (), RADII):
        for k in t["radii"]:
            v.num(t["radii"], k, where + ".radii", 0, 40)
    v.text(t, "source", where, M)
    if "checked" in t and not (isinstance(t["checked"], str) and MONTH.fullmatch(t["checked"])):
        v.err(where, "'checked' is the date the tokens were read: YYYY-MM or YYYY-MM-DD")
    if ("source" in t) != ("checked" in t):
        v.err(where, "'source' and 'checked' go together: where the tokens were read, and when")


# ---------------------------------------------------------------- wireframes

def check_blocks(blocks, v: V, where: str, known: dict | None = None, nested: bool = False) -> dict:
    """The blocks of one wireframe. Returns block id -> block, so a step can patch or tap one."""
    known = {} if known is None else known
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= (8 if nested else 16):
        v.err(where, f"'blocks' is a list of 1 to {8 if nested else 16} wireframe blocks")
        return known
    for i, b in enumerate(blocks):
        w = f"{where}.blocks[{i}]"
        if not isinstance(b, dict) or b.get("type") not in BLOCKS:
            v.err(w, f"'type' is one of: {', '.join(BLOCKS)}")
            continue
        check_block(b, v, w, nested)
        if "id" in b:
            if not isinstance(b["id"], str) or not ID.fullmatch(b["id"]) or b["id"] in RESERVED:
                v.err(w, "'id' is a short plain name")
            elif b["id"] in known:
                v.err(w, f"block id '{b['id']}' is used twice in this screen")
            else:
                known[b["id"]] = b
        if b["type"] == "card" and "blocks" in b:
            if nested:
                v.err(w, "a card inside a card is not drawn: keep one level")
            else:
                check_blocks(b["blocks"], v, w, known, nested=True)
    return known


def check_block(b: dict, v: V, w: str, nested: bool = False) -> None:
    req, opt = BLOCKS[b["type"]]
    P = v.proto
    if P is not None:                                  # a prototype: a condition on any block, what a tap runs, a list or a toggle bound to a variable
        req, opt = (() if b["type"] == "list" else req), (*opt, "when", *PROTO_KEYS.get(b["type"], ("tap",)), *(("rows",) if b["type"] == "list" else ()))
    v.obj(b, w, ("type", *req), (*opt, "id", "tone", "hidden"))
    v.enum(b, "tone", w, BLOCK_TONES)
    v.flag(b, "hidden", w)
    for k in ("title", "text", "sub", "label", "value", "placeholder", "action"):
        if k in req or k in opt:
            v.text(b, k, w, S if k != "text" else M)
    t = b["type"]
    if t == "bar":
        v.flag(b, "back", w)
    elif t == "text":
        v.num(b, "lines", w, 1, 6, whole=True)
    elif t == "list":
        for r, rw in v.rows(b, "rows", w, 1, 8):
            if v.obj(r, rw, (), ROW_KEYS + (("tap",) if P is not None else ())):
                for k in ("title", "sub", "amount"):
                    v.text(r, k, rw, S)
                v.flag(r, "avatar", rw)
                v.enum(r, "tone", rw, BLOCK_TONES)
    elif t == "button":
        v.enum(b, "kind", w, ("primary", "ghost"))
    elif t in ("chips", "tabs"):
        n = len(v.texts(b, "items", w, 2, 6, 40)) or (b["count"] if v.num(b, "count", w, 2, 6, whole=True) else 0)
        if ("items" in b) == ("count" in b):
            v.err(w, "gives its 'items' as texts, or a 'count' of blank ones: one of the two")
        if "active" in b:
            v.num(b, "active", w, 0, max(n - 1, 0), whole=True)
    elif t == "toggle":
        v.flag(b, "on", w)
    elif t == "chart":
        v.enum(b, "kind", w, ("bars", "line"))
        vals = b.get("values")
        if not isinstance(vals, list) or not 2 <= len(vals) <= 24 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1e9 for x in vals):
            v.err(w, "'values' is a list of 2 to 24 numbers, zero or more")
    elif t == "toast":
        v.enum(b, "result", w, VERDICTS)
    elif t == "modal":
        v.texts(b, "actions", w, 1, 2, 40)
    elif t == "image":
        if nested:
            v.err(w, "an image sits at the top level of a screen, not inside a card")
        if v.assets is None:
            v.err(w, "an image block belongs to the screen stage of a demonstration or a clip")
        elif v.ref(b, "asset", w, v.assets, "asset"):
            v.used.add(b["asset"])
        v.flag(b, "fill", w)
        regs = v.rows(b, "regions", w, 1, 16)
        for r, rw in regs:
            if v.obj(r, rw, ("id", "x", "y", "w", "h"), ("paper", "ink", *(REGION_KEYS if P is not None else ()))):
                if all([v.num(r, k, rw, 0, 100) for k in ("x", "y", "w", "h")]) and (r["w"] <= 0 or r["h"] <= 0 or r["x"] + r["w"] > 100.001 or r["y"] + r["h"] > 100.001):
                    v.err(rw, "a region lies inside the image, in percent of it: 'w' and 'h' above 0, 'x' + 'w' and 'y' + 'h' at most 100")
                for k in ("paper", "ink"):
                    if k in r and not (isinstance(r[k], str) and HEX.fullmatch(r[k])):
                        v.err(rw, f"'{k}' is a colour written as #rrggbb: the field and its text, for what is typed over the image")
        v.ids(regs, "region")
    if P is not None:
        check_block_proto(b, v, w, P)


def check_wire(x, v: V, where: str) -> None:
    if v.obj(x, where, ("frame", "blocks")):
        v.enum(x, "frame", where, FRAMES)
        check_blocks(x.get("blocks"), v, where)


def check_diagram(x, v: V, where: str, live: bool) -> tuple[dict, dict]:
    """Boxes on a small grid and labelled links between them: the flow stage, and the diagram of how it works."""
    if not v.obj(x, where, ("nodes", "links"), ("kind",) if live else ()):
        return {}, {}
    nodes = v.rows(x, "nodes", where, 2, 14)
    cells = set()
    for n, w in nodes:
        if v.obj(n, w, ("id", "label", "col", "row"), ("sub", "emphasis")):
            v.text(n, "label", w, 40)
            v.text(n, "sub", w, 60)
            v.flag(n, "emphasis", w)
            if v.num(n, "col", w, 0, 5, whole=True) and v.num(n, "row", w, 0, 3, whole=True):
                if (n["col"], n["row"]) in cells:
                    v.err(w, "two boxes share one cell of the grid")
                cells.add((n["col"], n["row"]))
    known = v.ids(nodes, "box")
    if sum(1 for n in known.values() if n.get("emphasis") is True) > 1:
        v.err(where, "one box is emphasised, not several")
    links = v.rows(x, "links", where, 1, 24)
    for k, w in links:
        if v.obj(k, w, ("from", "to", *(("id",) if live else ())), ("label", *(() if live else ("id",)))):
            v.text(k, "label", w, 40)
            a, b = v.ref(k, "from", w, known, "box"), v.ref(k, "to", w, known, "box")
            if a and b and k["from"] == k["to"]:
                v.err(w, "a link joins two different boxes")
    return known, (v.ids(links, "link") if live else {})


# ---------------------------------------------------------------- assets, the object stage, the layer over the stage

def check_assets(d: dict, v: V, most: int = 12) -> dict:
    """The images a page may show. Each names one file of the assets folder, says what kind of image it is, where it came
    from and when. The file itself is read and checked by read_assets, from its own bytes."""
    rows = v.rows(d, "assets", "data", 1, most)
    for a, w in rows:
        if v.obj(a, w, ("id", "file", "kind", "source", "captured"), ("alt",)):
            if not (isinstance(a.get("file"), str) and ASSET_FILE.fullmatch(a["file"]) and ".." not in a["file"]):
                v.err(w, "'file' is the name of one file inside the assets folder: letters, digits, dot, hyphen, underscore; no folder, no '..'")
            v.enum(a, "kind", w, ASSET_KINDS)
            v.text(a, "source", w, M)
            v.text(a, "alt", w, 140)
            if not (isinstance(a.get("captured"), str) and MONTH.fullmatch(a["captured"])):
                v.err(w, "'captured' is the date the image was exported, captured or generated: YYYY-MM or YYYY-MM-DD")
    return v.ids(rows, "asset")


def pair(q, w: float, h: float, lo: float = 0) -> bool:
    return (isinstance(q, list) and len(q) == 2 and not any(isinstance(c, bool) or not isinstance(c, (int, float)) or c != c for c in q)
            and lo <= q[0] <= w and lo <= q[1] <= h)


GEOMETRY = {"rect": ("x", "y", "w", "h"), "rounded": ("x", "y", "w", "h"), "circle": ("cx", "cy", "r"), "line": ("x1", "y1", "x2", "y2"),
            "polygon": ("points",), "image": ("asset", "x", "y", "w", "h")}


def check_part(p, v: V, w: str, W: float, H: float) -> None:
    """One part of a physical product: a shape from a closed list, or an image. No path string is ever read."""
    if not isinstance(p, dict) or p.get("shape") not in PART_SHAPES:
        v.err(w, f"'shape' is one of: {', '.join(PART_SHAPES)}")
        return
    shape = p["shape"]
    v.obj(p, w, ("id", "shape", *GEOMETRY[shape]), ("label", "layer", "explode", "pivot", *(("fill",) if shape != "image" else ()),
                                                     *(("r",) if shape == "rounded" else ()), *(("stroke",) if shape == "line" else ())))
    v.text(p, "label", w, 40)
    v.num(p, "layer", w, 0, 9, whole=True)
    v.enum(p, "fill", w, PART_FILLS)
    for k in GEOMETRY[shape]:
        if k in ("x", "cx", "x1", "x2"):
            v.num(p, k, w, 0, W)
        elif k in ("y", "cy", "y1", "y2"):
            v.num(p, k, w, 0, H)
        elif k in ("w", "h"):
            v.num(p, k, w, .1, W if k == "w" else H)
        elif k == "r":
            v.num(p, k, w, .1, max(W, H))
    if shape == "rounded":
        v.num(p, "r", w, 0, max(W, H))
    if shape == "line":
        v.num(p, "stroke", w, .5, 12)
    if shape == "polygon" and not (isinstance(p.get("points"), list) and 3 <= len(p["points"]) <= 24 and all(pair(q, W, H) for q in p["points"])):
        v.err(w, "'points' is a list of 3 to 24 [x, y] pairs inside the plane")
    if shape in ("rect", "rounded", "image") and all(isinstance(p.get(k), (int, float)) and not isinstance(p.get(k), bool) for k in ("x", "y", "w", "h")) \
            and (p["x"] + p["w"] > W + 1e-6 or p["y"] + p["h"] > H + 1e-6):
        v.err(w, "the part lies inside the plane: 'x' + 'w' and 'y' + 'h' within its width and height")
    if shape == "image" and v.ref(p, "asset", w, v.assets or {}, "asset"):
        v.used.add(p["asset"])
    if "explode" in p and not pair(p["explode"], 2000, 2000, -2000):
        v.err(w, "'explode' is the [dx, dy] the part has moved by when the object is fully exploded")
    if "pivot" in p and not pair(p["pivot"], W, H):
        v.err(w, "'pivot' is the [x, y] the part turns around, inside the plane")


def check_target(t, v: V, w: str, ctx: dict, run: dict, point: bool = True):
    """What a cursor travels to, a camera frames or a ring surrounds: a point of the stage in percent, or a thing on it.
    Returns the block, for a target on a screen."""
    kind = ctx["kind"]
    things = {"screen": ("device", "id", "region"), "object": ("part",), "map": ("actor", "zone"), "flow": ("node",)}.get(kind, ())
    if not v.obj(t, w, (), ("x", "y", *things)):
        return None
    if "x" in t or "y" in t:
        v.num(t, "x", w, 0, 100)
        v.num(t, "y", w, 0, 100)
        if not point:
            v.err(w, "names a thing on the stage, not a point")
        elif len(t) != 2 or "x" not in t or "y" not in t:
            v.err(w, "a point is 'x' and 'y' in percent of the stage, and nothing else")
        return None
    if kind == "screen":
        if "device" not in t or "id" not in t:
            v.err(w, "names a block by 'device' and 'id' (and 'region' for a region of an image)" + (", or a point by 'x' and 'y'" if point else ""))
            return None
        if not v.ref(t, "device", w, ctx["devices"], "device"):
            return None
        scr = run["shown"].get(t["device"])
        if scr is None:
            v.err(w, "the device shows no screen yet: 'show' one first")
            return None
        b = ctx["screens"].get(scr, {}).get(t["id"]) if isinstance(t["id"], str) else None
        if b is None:
            v.err(w, f"'id' names a block that is not on the screen shown ({scr}): {safe(t['id'], 40)}")
            return None
        if "region" in t:
            regs = [r.get("id") for r in b["regions"] if isinstance(r, dict)] if b.get("type") == "image" and isinstance(b.get("regions"), list) else []
            if not isinstance(t["region"], str) or t["region"] not in regs:
                v.err(w, f"'region' names no region of that image: {safe(t['region'], 40)}")
                return None
        return b
    names = [k for k in things if k in t]
    if len(names) != 1:
        v.err(w, f"names one thing on the stage ({' or '.join(things)})" + (", or a point by 'x' and 'y'" if point else ""))
    else:
        v.ref(t, names[0], w, ctx[{"part": "parts", "actor": "actors", "zone": "zones", "node": "nodes"}[names[0]]], names[0])
    return None


def check_fx(st: dict, v: V, sw: str, ctx: dict, run: dict) -> None:
    """The layer over the stage, the same on every kind of stage: a camera, a cursor, text typed into a field, rings, a
    presenter note. Read after the step's own stage, so a target may sit on the screen the step has just shown."""
    v.text(st, "note", sw, 400)
    if "camera" in st and v.obj(st["camera"], sw + ".camera", ("zoom",), ("to", "over")):
        c, cw = st["camera"], sw + ".camera"
        v.num(c, "zoom", cw, 1, 3)
        v.num(c, "over", cw, .3, 4)
        if "to" in c:
            check_target(c["to"], v, cw + ".to", ctx, run)
    if "cursor" in st and v.obj(st["cursor"], sw + ".cursor", (), ("to", "click", "over", "hidden", "kind")):
        c, cw = st["cursor"], sw + ".cursor"
        v.flag(c, "click", cw)
        v.flag(c, "hidden", cw)
        v.enum(c, "kind", cw, CURSORS)
        v.num(c, "over", cw, .2, 3)
        if "to" in c:
            check_target(c["to"], v, cw + ".to", ctx, run)
        if ("to" in c) == (c.get("hidden") is True):
            v.err(cw, "a cursor travels 'to' a point or a thing, or is 'hidden': one of the two")
    if "type" in st and v.obj(st["type"], sw + ".type", ("into", "text"), ("over",)):
        y, yw = st["type"], sw + ".type"
        v.text(y, "text", yw, S)
        v.num(y, "over", yw, .2, 6)
        if ctx["kind"] != "screen":
            v.err(yw, "text is typed on a screen stage")
        else:
            b = check_target(y["into"], v, yw + ".into", ctx, run, point=False)
            if b is not None and not (b.get("type") == "input" or (b.get("type") == "image" and "region" in y["into"])):
                v.err(yw, "text is typed into an 'input' block, or into a region of an image")
    if "highlight" in st:
        if not isinstance(st["highlight"], list) or len(st["highlight"]) > 3:
            v.err(sw, "'highlight' is a list of up to 3 things to ring; an empty list removes the rings")
        else:
            for i, t in enumerate(st["highlight"]):
                check_target(t, v, f"{sw}.highlight[{i}]", ctx, run, point=False)


def step_motion(st: dict, kind) -> float:
    """How long what a step starts keeps moving, in seconds. The defaults are the page's own."""
    def over(o, default, lo, hi):
        x = o.get("over")
        return x if isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi else default
    m, c, cam, y, g = 0.0, st.get("cursor"), st.get("camera"), st.get("type"), st.get("stage")
    if isinstance(c, dict) and "to" in c:
        m = max(m, over(c, .6, .2, 3) + (.5 if c.get("click") is True else 0))
    if isinstance(cam, dict):
        m = max(m, over(cam, .9, .3, 4))
    if isinstance(y, dict) and isinstance(y.get("text"), str):
        m = max(m, over(y, min(4.0, max(.3, len(y["text"]) * .055)), .2, 6))
    if isinstance(g, dict) and kind == "screen" and isinstance(g.get("show"), list):
        m = max([m] + [over(x, .4, .2, 1.5) for x in g["show"] if isinstance(x, dict) and x.get("via") in ("fade", "slide")])
    if isinstance(g, dict) and kind == "object" and any(k in g for k in ("explode", "rotate", "parts")):
        m = max(m, over(g, .9, .2, 4))
    return m


# ---------------------------------------------------------------- demonstration

def check_stage(x, v: V) -> dict:
    """The stage definition. Returns what a step may refer to."""
    ctx = {"kind": None, "actors": {}, "zones": {}, "paths": {}, "devices": {}, "screens": {}, "nodes": {}, "links": {}, "parts": {}, "dims": {}}
    if not isinstance(x, dict) or x.get("kind") not in STAGES:
        v.err("stage", f"'kind' is one of: {', '.join(STAGES)}")
        return ctx
    kind = ctx["kind"] = x["kind"]
    if kind == "map":
        v.obj(x, "stage", ("kind", "width", "height", "actors"), ("zones", "paths", "sites"))
        ok = v.num(x, "width", "stage", 10, 2000) and v.num(x, "height", "stage", 10, 2000)
        W, H = (x["width"], x["height"]) if ok else (2000, 2000)

        def point(o, w, kx="x", ky="y"):
            v.num(o, kx, w, 0, W)
            v.num(o, ky, w, 0, H)
        zones, sites, actors, paths = (v.rows(x, k, "stage", lo, hi) for k, lo, hi in (("zones", 1, 12), ("sites", 1, 16), ("actors", 1, 24), ("paths", 1, 16)))
        for z, w in zones:
            if v.obj(z, w, ("id", "label", "x", "y", "w", "h")):
                v.text(z, "label", w, 40)
                point(z, w)
                point(z, w, "w", "h")
        for s, w in sites:
            if v.obj(s, w, ("id", "label", "x", "y")):
                v.text(s, "label", w, 40)
                point(s, w)
        for a, w in actors:
            if v.obj(a, w, ("id", "label", "x", "y"), ("shape",)):
                v.text(a, "label", w, 24)
                v.enum(a, "shape", w, SHAPES)
                point(a, w)
        for p, w in paths:
            if v.obj(p, w, ("id", "points")):
                pts = p.get("points")
                if not isinstance(pts, list) or not 2 <= len(pts) <= 24 or any(
                        not isinstance(q, list) or len(q) != 2 or any(isinstance(c, bool) or not isinstance(c, (int, float)) for c in q)
                        or not (0 <= q[0] <= W and 0 <= q[1] <= H) for q in pts):
                    v.err(w, "'points' is a list of 2 to 24 [x, y] pairs inside the plane")
        ctx.update(zones=v.ids(zones, "zone"), actors=v.ids(actors, "actor"), paths=v.ids(paths, "path"), size=(W, H))
        v.ids(sites, "site")
    elif kind == "screen":
        v.obj(x, "stage", ("kind", "devices", "screens"))
        devices = v.rows(x, "devices", "stage", 1, 2)
        for dv, w in devices:
            if v.obj(dv, w, ("id", "frame"), ("label",)):
                v.enum(dv, "frame", w, FRAMES)
                v.text(dv, "label", w, 40)
        screens, held = v.rows(x, "screens", "stage", 1, 40), {}
        for s, w in screens:
            if v.obj(s, w, ("id", "blocks")):
                held[id(s)] = check_blocks(s.get("blocks"), v, w)
                kinds = [b.get("type") for b in s["blocks"] if isinstance(b, dict)] if isinstance(s.get("blocks"), list) else []
                if any(isinstance(b, dict) and b.get("type") == "image" and b.get("fill") is True for b in (s["blocks"] if kinds else [])) \
                        and (kinds.count("image") > 1 or any(k not in ("image", "toast", "modal") for k in kinds)):
                    v.err(w, "a screen filled by an image holds that image alone, with a toast or a modal over it at most")
        ctx.update(devices=v.ids(devices, "device"), screens={i: held.get(id(s), {}) for i, s in v.ids(screens, "screen").items()})
    elif kind == "object":
        v.obj(x, "stage", ("kind", "width", "height", "parts"), ("dimensions",))
        ok = v.num(x, "width", "stage", 10, 2000) and v.num(x, "height", "stage", 10, 2000)
        W, H = (x["width"], x["height"]) if ok else (2000, 2000)
        parts, dims = v.rows(x, "parts", "stage", 1, 24), v.rows(x, "dimensions", "stage", 1, 8)
        for p, w in parts:
            check_part(p, v, w, W, H)
        for q, w in dims:
            if v.obj(q, w, ("id", "from", "to", "text"), ("offset",)):
                if not (pair(q.get("from"), W, H) and pair(q.get("to"), W, H)) or q.get("from") == q.get("to"):
                    v.err(w, "'from' and 'to' are two different [x, y] points inside the plane")
                v.text(q, "text", w, 24)
                v.num(q, "offset", w, -400, 400)
        ctx.update(parts=v.ids(parts, "part"), dims=v.ids(dims, "dimension"), size=(W, H))
    else:
        ctx["nodes"], ctx["links"] = check_diagram(x, v, "stage", live=True)
    return ctx


def check_step_stage(x, v: V, w: str, ctx: dict, run: dict) -> None:
    """What one step changes on the stage. `run` is what the scenario has built so far: screens shown, notes placed."""
    kind = ctx["kind"]
    if kind == "map":
        if not v.obj(x, w, (), ("actors", "zones", "notes", "drop", "focus")):
            return
        W, H = ctx.get("size", (2000, 2000))
        for a, aw in v.rows(x, "actors", w, 1, 24):
            if v.obj(a, aw, ("id",), ("x", "y", "path", "at", "hidden")):
                v.ref(a, "id", aw, ctx["actors"], "actor")
                v.flag(a, "hidden", aw)
                v.num(a, "x", aw, 0, W)
                v.num(a, "y", aw, 0, H)
                v.num(a, "at", aw, 0, 1)
                v.ref(a, "path", aw, ctx["paths"], "path")
                if ("x" in a) != ("y" in a) or ("path" in a) != ("at" in a) or ("x" in a and "path" in a):
                    v.err(aw, "a position is 'x' and 'y', or 'path' and 'at' (0 to 1 along it), not a mix")
                if len(a) == 1:
                    v.err(aw, "names an actor and changes nothing")
        for z, zw in v.rows(x, "zones", w, 1, 12):
            if v.obj(z, zw, ("id", "state")):
                v.ref(z, "id", zw, ctx["zones"], "zone")
                v.enum(z, "state", zw, ZONE_STATES)
        for i in v.texts(x, "drop", w, 1, 12, 40):
            if i not in run["notes"]:
                v.err(w, f"'drop' names a note that is not on the stage: {safe(i, 40)}")
            run["notes"].discard(i)
        for n, nw in v.rows(x, "notes", w, 1, 6):
            if v.obj(n, nw, ("id", "text"), ("x", "y", "actor", "tone")):
                v.text(n, "text", nw, 60)
                v.enum(n, "tone", nw, TONES)
                v.num(n, "x", nw, 0, W)
                v.num(n, "y", nw, 0, H)
                v.ref(n, "actor", nw, ctx["actors"], "actor")
                if ("actor" in n) == ("x" in n and "y" in n):
                    v.err(nw, "a note sits at 'x' and 'y', or follows an 'actor': one of the two")
                if isinstance(n.get("id"), str) and ID.fullmatch(n["id"]) and n["id"] not in RESERVED:
                    run["notes"].add(n["id"])
                else:
                    v.err(nw, "'id' is a short plain name")
        v.ref(x, "focus", w, ctx["actors"], "actor")
    elif kind == "screen":
        if not v.obj(x, w, (), ("show", "patch", "tap")):
            return
        for s, sw in v.rows(x, "show", w, 1, 2):
            if v.obj(s, sw, ("device", "screen"), ("via", "over")) and v.ref(s, "device", sw, ctx["devices"], "device") and v.ref(s, "screen", sw, ctx["screens"], "screen"):
                run["shown"][s["device"]] = s["screen"]
                run["patched"][s["device"]] = {}
            if isinstance(s, dict):
                v.enum(s, "via", sw, VIAS)
                v.num(s, "over", sw, .2, 1.5)

        def target(o, ow):
            if not v.ref(o, "device", ow, ctx["devices"], "device"):
                return None
            scr = run["shown"].get(o["device"])
            if scr is None:
                v.err(ow, "the device shows no screen yet: 'show' one first")
                return None
            blocks = ctx["screens"].get(scr, {})
            if not isinstance(o.get("id"), str) or o["id"] not in blocks:
                v.err(ow, f"'id' names a block that is not on the screen shown ({scr}): {safe(o.get('id'), 40)}")
                return None
            return blocks[o["id"]]
        for p, pw in v.rows(x, "patch", w, 1, 8):
            if v.obj(p, pw, ("device", "id", "set")):
                b = target(p, pw)
                st = p.get("set")
                if b is not None and isinstance(st, dict) and st:
                    bad = sorted(safe(k, 40) for k in st if k in ("type", "id", "blocks", "regions", "fill"))
                    if bad:
                        v.err(pw, f"'set' cannot change: {', '.join(bad)}")
                    else:
                        cur = run["patched"][p["device"]].setdefault(p["id"], {k: x for k, x in b.items() if k != "blocks"})
                        cur.update(st)
                        check_block(cur, v, pw + ".set")
                elif b is not None:
                    v.err(pw, "'set' is an object with the fields to change")
        if "tap" in x and v.obj(x["tap"], w + ".tap", ("device", "id")):
            target(x["tap"], w + ".tap")
    elif kind == "flow":
        if not v.obj(x, w, (), ("hops", "nodes", "clear")):
            return
        v.flag(x, "clear", w)
        for h, hw in v.rows(x, "hops", w, 1, 6):
            if v.obj(h, hw, ("link", "result"), ("note",)):
                v.ref(h, "link", hw, ctx["links"], "link")
                v.enum(h, "result", hw, VERDICTS)
                v.text(h, "note", hw, 40)
        for n, nw in v.rows(x, "nodes", w, 1, 14):
            if v.obj(n, nw, ("id",), ("state", "tone")):
                v.ref(n, "id", nw, ctx["nodes"], "box")
                v.text(n, "state", nw, 30)
                v.enum(n, "tone", nw, TONES)
    elif kind == "object":
        if not v.obj(x, w, (), ("explode", "rotate", "over", "parts", "callouts", "drop", "dimensions")):
            return
        v.num(x, "explode", w, 0, 1)
        v.num(x, "rotate", w, -360, 360)
        v.num(x, "over", w, .2, 4)
        for p, pw in v.rows(x, "parts", w, 1, 24):
            if v.obj(p, pw, ("id",), ("light", "pulse", "hidden", "rotate")):
                v.ref(p, "id", pw, ctx["parts"], "part")
                v.enum(p, "light", pw, LIGHTS)
                v.flag(p, "pulse", pw)
                v.flag(p, "hidden", pw)
                v.num(p, "rotate", pw, -360, 360)
                if len(p) == 1:
                    v.err(pw, "names a part and changes nothing")
        for i in v.texts(x, "drop", w, 1, 12, 40):
            if i not in run["notes"]:
                v.err(w, f"'drop' names a callout that is not on the stage: {safe(i, 40)}")
            run["notes"].discard(i)
        for c, cw in v.rows(x, "callouts", w, 1, 6):
            if v.obj(c, cw, ("id", "part", "text"), ("side",)):
                v.ref(c, "part", cw, ctx["parts"], "part")
                v.text(c, "text", cw, 60)
                v.enum(c, "side", cw, SIDES)
                if isinstance(c.get("id"), str) and ID.fullmatch(c["id"]) and c["id"] not in RESERVED:
                    run["notes"].add(c["id"])
                else:
                    v.err(cw, "'id' is a short plain name")
        if "dimensions" in x:
            dm = x["dimensions"]
            if not isinstance(dm, list) or len(dm) > 8 or any(not isinstance(i, str) or i not in ctx["dims"] for i in dm):
                v.err(w, "'dimensions' lists the dimension lines to show, by the ids the stage defines; an empty list hides them")


def check_scenario(s, v: V, w: str, d: dict, ctx: dict, entities: dict, readouts: dict) -> None:
    if not v.obj(s, w, ("id", "title", "context", "status", "origin", "brief", "steps"), ("status_note", "limit", "duration", "clock_start", "time_scale")):
        return
    for k, n in (("title", 90), ("context", M), ("status_note", M), ("limit", 400)):
        v.text(s, k, w, n)
    v.enum(s, "status", w, STATUSES)
    if v.obj(s.get("origin"), w + ".origin", ("kind", "ref")):
        v.enum(s["origin"], "kind", w + ".origin", ORIGINS)
        v.text(s["origin"], "ref", w + ".origin", M)
    for b, bw in v.rows(s, "brief", w, 1, 4):
        if v.obj(b, bw, ("label", "text")):
            v.text(b, "label", bw, 40)
            v.text(b, "text", bw, 400)
    if "clock_start" in s and not (isinstance(s["clock_start"], str) and HHMM.fullmatch(s["clock_start"])):
        v.err(w, "'clock_start' is a time of day written HH:MM")
    v.num(s, "time_scale", w, 1, 3600)
    steps = v.rows(s, "steps", w, 2, 40)
    last = check_steps(steps, v, d, ctx, entities, readouts)[0]
    if steps and isinstance(steps[-1][0], dict) and not ("decision" in steps[-1][0] or "outcome" in steps[-1][0]):
        v.err(w, "the last step holds a decision or an outcome: a scenario ends on what the product did")
    if v.num(s, "duration", w, 1, MAX_T) and s["duration"] < last:
        v.err(w, "'duration' is shorter than the time of the last step")


FX_KEYS = ("note", "camera", "cursor", "type", "highlight")


def check_steps(steps: list, v: V, d: dict, ctx: dict, entities: dict, readouts: dict, clip: bool = False) -> tuple[float, float]:
    """The steps of a scenario, or of a clip, which is a scenario with a camera and no panel beside the stage.
    Returns the time of the last step and the time at which the last thing a step started has stopped moving."""
    last, settled, run = -1.0, 0.0, {"shown": {}, "patched": {}, "notes": set()}
    verdicts = d.get("verdicts") if isinstance(d.get("verdicts"), dict) else {}
    for i, (st, sw) in enumerate(steps):
        if not v.obj(st, sw, ("t",), ("caption", "stage", *FX_KEYS, *(() if clip else ("entities", "readouts", "decision", "log", "outcome")))):
            continue
        if v.num(st, "t", sw, 0, CLIP_MAX if clip else MAX_T):
            if st["t"] <= last:
                v.err(sw, f"times ascend: {st['t']} comes after {last}")
            last = max(last, st["t"])
            settled = max(settled, st["t"] + step_motion(st, ctx["kind"]))
        if len(st) < 2:
            v.err(sw, "a step changes something: a caption, the stage, a state, a decision, a log line")
        if v.text(st, "caption", sw, 200) and clip and len(st["caption"].split()) > CAPTION_WORDS:
            v.err(sw, f"the caption of a clip is a lower third of at most {CAPTION_WORDS} words: this one has {len(st['caption'].split())}")
        if "stage" in st:
            check_step_stage(st["stage"], v, sw + ".stage", ctx, run)
        if i == 0 and ctx["kind"] == "screen" and not run["shown"]:
            v.err(sw, "the first step shows a screen on a device: the stage is empty until then")
        check_fx(st, v, sw, ctx, run)
        for e, ew in v.rows(st, "entities", sw, 1, 12):
            if v.obj(e, ew, ("id", "state"), ("tone",)):
                v.ref(e, "id", ew, entities, "entity")
                v.text(e, "state", ew, 30)
                v.enum(e, "tone", ew, TONES)
        for r, rw in v.rows(st, "readouts", sw, 1, 2):
            if v.obj(r, rw, ("id", "value"), ("tone",)):
                v.ref(r, "id", rw, readouts, "readout")
                v.text(r, "value", rw, 24)
                v.enum(r, "tone", rw, TONES)
        if "decision" in st and v.obj(st["decision"], sw + ".decision", ("verdict", "title"), ("why", "evidence", "key", "record")):
            dc, dw = st["decision"], sw + ".decision"
            if v.enum(dc, "verdict", dw, VERDICTS) and dc["verdict"] not in verdicts:
                v.err(dw, f"the verdict '{dc['verdict']}' has no label: add it to 'verdicts'")
            v.text(dc, "title", dw, 90)
            v.text(dc, "record", dw, 40)
            v.texts(dc, "why", dw, 1, 3, 200)
            for e, ew in v.rows(dc, "evidence", dw, 1, 6):
                if v.obj(e, ew, ("text", "ok")):
                    v.text(e, "text", ew, 90)
                    v.flag(e, "ok", ew)
            if "key" in dc and v.obj(dc["key"], dw + ".key", ("value", "meaning"), ("source", "checked", "basis")):
                v.text(dc["key"], "value", dw + ".key", 24)
                v.text(dc["key"], "meaning", dw + ".key", 120)
                v.sourced(dc["key"], dw + ".key", need=True)
        if "log" in st and v.obj(st["log"], sw + ".log", ("text",), ("chip", "tone")):
            v.text(st["log"], "text", sw + ".log", 140)
            v.text(st["log"], "chip", sw + ".log", 20)
            v.enum(st["log"], "tone", sw + ".log", TONES)
        if "outcome" in st and v.obj(st["outcome"], sw + ".outcome", ("title",), ("text", "tone")):
            v.text(st["outcome"], "title", sw + ".outcome", 90)
            v.text(st["outcome"], "text", sw + ".outcome", 300)
            v.enum(st["outcome"], "tone", sw + ".outcome", TONES)
    return last, settled


def check_figure(x, v: V, w: str) -> None:
    if v.obj(x, w, ("value", "text"), ("source", "checked", "basis")):
        v.text(x, "value", w, 24)
        v.text(x, "text", w, 300)
        v.sourced(x, w, need=True)


def check_demo(d: dict, v: V) -> None:
    v.obj(d, "data", ("mode", "product", "generated", "audience", "main", "stage", "scenarios"),
          ("lang", "labels", "theme", "verdicts", "entities", "readouts", "built_today", "how", "why", "compared", "fidelity", "assets", "tour", "print"))
    v.assets = check_assets(d, v)
    if "tour" in d and v.obj(d["tour"], "tour", (), ("pause",)):
        v.num(d["tour"], "pause", "tour", 1, 30)
    v.enum(d, "print", "data", PRINTS)
    if v.obj(d.get("main", {}), "main", ("label",), ("entities_label",)):
        v.text(d.get("main", {}), "label", "main", 30)
        v.text(d.get("main", {}), "entities_label", "main", 30)
    if "verdicts" in d and v.obj(d["verdicts"], "verdicts", (), VERDICTS):
        for k in d["verdicts"]:
            v.text(d["verdicts"], k, "verdicts", 24)
    ent, rd = v.rows(d, "entities", "data", 1, 12), v.rows(d, "readouts", "data", 1, 2)
    for e, w in ent:
        if v.obj(e, w, ("id", "label"), ("sub",)):
            v.text(e, "label", w, 40)
            v.text(e, "sub", w, 60)
    for r, w in rd:
        if v.obj(r, w, ("id", "label")):
            v.text(r, "label", w, 24)
    entities, readouts = v.ids(ent, "entity"), v.ids(rd, "readout")
    ctx = check_stage(d.get("stage"), v)
    scn = v.rows(d, "scenarios", "data", 1, 12)
    for s, w in scn:
        check_scenario(s, v, w, d, ctx, entities, readouts)
    v.ids(scn, "scenario")
    check_fidelity(d, v)
    if scn and not any(isinstance(s, dict) and "limit" in s for s, _ in scn):
        v.err("scenarios", "no scenario says where the product stops: give at least one its 'limit'")
    if "built_today" in d:
        b = d["built_today"]
        if v.obj(b, "built_today", ("text", "items", "source", "checked"), ("never",)):
            v.text(b, "text", "built_today", 400)
            v.sourced(b, "built_today")
            v.texts(b, "never", "built_today", 1, 6, 200)
            for it, w in v.rows(b, "items", "built_today", 1, 12):
                if v.obj(it, w, ("label", "status"), ("note",)):
                    v.text(it, "label", w, 90)
                    v.text(it, "note", w, 200)
                    v.enum(it, "status", w, STATUSES)
    elif d.get("audience") in OUTSIDE:
        v.err("data", f"the audience is {d['audience']}: 'built_today' is never left out in front of an investor, a customer or a partner")
    if "how" in d and v.obj(d["how"], "how", ("claim", "text"), ("diagram", "steps", "source", "checked", "basis")):
        h = d["how"]
        v.text(h, "claim", "how", M)
        v.text(h, "text", "how", L)
        if "diagram" in h:
            check_diagram(h["diagram"], v, "how.diagram", live=False)
        for st, w in v.rows(h, "steps", "how", 1, 6):
            if v.obj(st, w, ("title", "text")):
                v.text(st, "title", w, 60)
                v.text(st, "text", w, 300)
        v.figures({k: x for k, x in h.items() if k != "diagram"}, "how", v.sourced(h, "how"))
    if "why" in d and v.obj(d["why"], "why", ("claim", "left", "right"), ("text", "measure", "source", "checked", "basis")):
        y = d["why"]
        v.text(y, "claim", "why", M)
        v.text(y, "text", "why", L)
        for side in ("left", "right"):
            if v.obj(y.get(side), f"why.{side}", ("title", "items")):
                v.text(y[side], "title", f"why.{side}", 60)
                v.texts(y[side], "items", f"why.{side}", 1, 6, 200)
        if "measure" in y and v.obj(y["measure"], "why.measure", ("label", "today", "with")):
            v.text(y["measure"], "label", "why.measure", M)
            check_figure(y["measure"].get("today"), v, "why.measure.today")
            check_figure(y["measure"].get("with"), v, "why.measure.with")
        v.figures({k: x for k, x in y.items() if k != "measure"}, "why", v.sourced(y, "why"))
    if "compared" in d and v.obj(d["compared"], "compared", ("claim", "capabilities", "rows", "source", "checked"), ("text", "note")):
        c = d["compared"]
        v.text(c, "claim", "compared", M)
        v.text(c, "text", "compared", L)
        v.text(c, "note", "compared", 400)
        v.sourced(c, "compared")
        caps = v.texts(c, "capabilities", "compared", 2, 8, 60)
        rows, us = v.rows(c, "rows", "compared", 2, 10), []
        for r, w in rows:
            if not v.obj(r, w, ("label", "cells"), ("examples", "us")):
                continue
            v.text(r, "label", w, 60)
            v.flag(r, "us", w)
            v.texts(r, "examples", w, 1, 6, 40)
            cells = r.get("cells")
            if not isinstance(cells, list) or len(cells) != len(caps) or any(x not in CELLS for x in cells if not isinstance(x, (dict, list))) or any(isinstance(x, (dict, list)) for x in cells):
                v.err(w, f"'cells' holds one value per capability ({len(caps)}), each one of: {', '.join(CELLS)}")
                r = None
            if r is not None and r.get("us") is True:
                us.append(r)
                if "unknown" in cells:
                    v.err(w, "the product's own row has no 'unknown': it knows what it does")
        if len(us) != 1:
            v.err("compared", "exactly one row is the product: mark it with 'us': true")
        elif caps:
            mine, others = us[0]["cells"], [r["cells"] for r, _ in rows if isinstance(r, dict) and r is not us[0] and isinstance(r.get("cells"), list) and len(r["cells"]) == len(caps)]
            if others and not any(RANK.get(o[i], 0) > RANK.get(mine[i], 0) for o in others for i in range(len(caps))):
                v.err("compared", "the product wins or ties every column: keep the columns where another approach is stronger, a matrix with no weakness is not believed")


def check_fidelity(d: dict, v: V) -> None:
    """Each rung says what it is: a wireframe, the wireframe wearing the product's own tokens, or a real image on the stage."""
    fid = d.get("fidelity", "wireframe") if v.enum(d, "fidelity", "data", FIDELITIES) or "fidelity" not in d else None
    assets = v.assets or {}
    for i in sorted(set(assets) - v.used):
        v.err("assets", f"asset '{i}' is declared and never shown: a page lists the sources of what it shows, and nothing else")
    real = sorted(i for i in v.used if isinstance(assets.get(i), dict) and assets[i].get("kind") in REAL_KINDS)
    if fid == "captured" and not real:
        v.err("data", "'fidelity' is captured and no design frame, build screenshot or photo is on the stage: say wireframe or styled")
    if fid in ("wireframe", "styled") and real:
        v.err("data", f"the stage shows a real image ({', '.join(real)}): 'fidelity' is captured")
    theme = d.get("theme") if isinstance(d.get("theme"), dict) else {}
    if fid == "styled" and not ("accent" in theme and "source" in theme):
        v.err("data", "'fidelity' is styled: the 'theme' carries the product's own tokens, at least 'accent', with 'source' and 'checked' saying where they were read")


def check_feature(f, v: V, generated) -> None:
    """The feature a clip shows, as it was read at the code host or the tracker. Its identifiers stay text: no link is built."""
    w = "feature"
    if not v.obj(f, w, ("id", "title", "state", "source", "read_on"), ("release", "refs")):
        return
    if not (isinstance(f.get("id"), str) and ID.fullmatch(f["id"]) and f["id"] not in RESERVED):
        v.err(w, "'id' is a short plain name for the feature: letters, digits, dot, hyphen, underscore")
    v.text(f, "title", w, 90)
    v.enum(f, "state", w, FEATURE_STATES)
    v.text(f, "release", w, 40)
    v.text(f, "source", w, M)
    if not (isinstance(f.get("read_on"), str) and DAY.fullmatch(f["read_on"])):
        v.err(w, "'read_on' is the day the state was read at its source: YYYY-MM-DD")
    elif isinstance(generated, str) and DAY.fullmatch(generated) and f["read_on"] > generated:
        v.err(w, "'read_on' is later than 'generated': the state is read before the clip is written")
    if any(not REF.fullmatch(r) for r in v.texts(f, "refs", w, 1, 8, 60)):
        v.err(w, "a reference is an identifier kept as text (an issue, a change, a branch, a release): letters, digits, # _ . / @ - and spaces")
    if f.get("state") == "released" and "release" not in f:
        v.err(w, "a released feature names its 'release': the version or the date it shipped in, as the code host says")


def check_clip(d: dict, v: V) -> None:
    """One feature, one job to be done, made to be posted: an opening frame, the action, the result held, an end card."""
    v.obj(d, "data", ("mode", "product", "generated", "audience", "aspect", "feature", "job", "stage", "steps", "end", "duration"),
          ("lang", "labels", "theme", "fidelity", "assets", "loop", "source", "checked", "basis"))
    v.enum(d, "aspect", "data", ASPECTS)
    v.flag(d, "loop", "data")
    v.text(d, "job", "data", 140)
    check_feature(d.get("feature"), v, d.get("generated"))
    v.assets = check_assets(d, v)
    ctx = check_stage(d.get("stage"), v)
    steps = v.rows(d, "steps", "data", 2, 40)
    last, settled = check_steps(steps, v, d, ctx, {}, {}, clip=True)
    rows = [st for st, _ in steps if isinstance(st, dict)]
    times = [st.get("t") for st in rows]
    if len(rows) >= 2 and all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in times[:2]):
        if times[0] != 0 or "caption" not in rows[0]:
            v.err("steps[0]", "a clip opens at 't' 0 on a frame that sets the context: the stage, and a caption")
        if not .3 <= times[1] <= HOLD:
            v.err("steps[1]", f"the opening frame is held for 0.3 to {HOLD} s: the action starts at the second step, here at {times[1]}")
    acts = [st for st in rows[1:] if (isinstance(st.get("cursor"), dict) and "to" in st["cursor"]) or "type" in st
            or (ctx["kind"] != "screen" and "stage" in st)]
    if rows and not acts:
        v.err("steps", "nothing is done: on a screen the cursor does the job (a 'cursor' that travels, text that is typed); on another stage a step changes it")
    dur = d["duration"] if v.num(d, "duration", "data", CLIP_MIN, CLIP_MAX) else None
    e = d.get("end")
    if v.obj(e, "end", ("at", "line")):
        if v.text(e, "line", "end", 90) and len(e["line"].split()) > 12:
            v.err("end", "'line' names the feature in the user's words, in one line of at most 12 words")
        if v.num(e, "at", "end", 0, CLIP_MAX):
            if e["at"] < settled + HOLD - 1e-9:
                v.err("end", f"the result is held for at least {HOLD} s before the end card: the last motion ends at {settled:g} s, so 'at' is {settled + HOLD:g} or later")
            if dur is not None and not HOLD - 1e-9 <= dur - e["at"] <= 5:
                v.err("end", f"the end card stays for {HOLD} to 5 s: 'duration' minus 'at', here {dur - e['at']:g}")
    v.figures({"job": d.get("job"), "captions": [st.get("caption") for st in rows], "line": e.get("line") if isinstance(e, dict) else None}, "data", v.sourced(d, "data"))
    check_fidelity(d, v)


# ---------------------------------------------------------------- direction

PAGES = {
    "cover": ((), ()), "compare": (("options", "rows"), ("pick", "footnote")), "objections": (("items",), ()),
    "patterns": (("items", "source", "checked"), ()), "options": (("items",), ("note",)), "screens": (("items", "status"), ()),
    "decision": (("ask", "of", "by", "options", "default"), ()), "roadmap": (("items",), ("date_owner",)),
    "text": ((), ("paragraphs", "bullets", "figures")),
}


def check_page(p: dict, v: V, w: str, chapters: dict) -> None:
    kind = p["kind"]
    req, opt = PAGES[kind]
    v.obj(p, w, ("id", "kind", "title", *req), (*opt, "chapter", "text", "source", "checked", "basis", "status"))
    v.text(p, "title", w, M)
    v.text(p, "text", w, L)
    v.enum(p, "status", w, STATUSES)
    covered = v.sourced(p, w)
    if kind == "cover":
        if "chapter" in p:
            v.err(w, "the cover belongs to no chapter")
        if isinstance(p.get("title"), str) and not p["title"].rstrip().endswith("?"):
            v.err(w, "the cover asks one question: its title ends with a question mark")
    elif not v.ref(p, "chapter", w, chapters, "chapter"):
        if "chapter" not in p:
            v.err(w, "'chapter' is required on every page after the cover")
    if kind == "compare":
        n = len(v.texts(p, "options", w, 2, 3, 60))
        est = False
        for r, rw in v.rows(p, "rows", w, 2, 12):
            if v.obj(r, rw, ("dimension", "cells"), ("basis",)):
                v.text(r, "dimension", rw, 60)
                if len(v.texts(r, "cells", rw, n, n, 200)) != n and n:
                    v.err(rw, f"'cells' holds one text per option ({n})")
                est = est or (v.enum(r, "basis", rw, BASES) and r["basis"] == "estimate")
                v.figures(r, rw, covered or "basis" in r)
        if "pick" in p:
            v.num(p, "pick", w, 0, max(n - 1, 0), whole=True)
        v.text(p, "footnote", w, 400)
        if est and "footnote" not in p:
            v.err(w, "a row is an estimate: the 'footnote' says which figures are directional and what sizes them before the decision")
        return
    if kind == "objections":
        for o, ow in v.rows(p, "items", w, 1, 8):
            if v.obj(o, ow, ("said", "status"), ("by", "answer", "who", "chapter")):
                for k, n in (("said", 300), ("by", 60), ("answer", 400), ("who", 90)):
                    v.text(o, k, ow, n)
                v.enum(o, "status", ow, OBJECTION_STATES)
                v.ref(o, "chapter", ow, chapters, "chapter")
                need = {"answered": "answer", "open": "who", "moved": "chapter"}.get(o.get("status"))
                if need and need not in o:
                    v.err(ow, f"an objection that is {o['status']} carries '{need}'" + (": who must confirm" if need == "who" else ""))
    elif kind == "patterns":
        for it, iw in v.rows(p, "items", w, 2, 6):
            if v.obj(it, iw, ("title", "line", "wire"), ("count", "names")):
                v.text(it, "title", iw, 60)
                v.text(it, "line", iw, 200)
                v.text(it, "count", iw, 40)
                v.texts(it, "names", iw, 1, 8, 30)
                check_wire(it.get("wire"), v, iw + ".wire")
    elif kind == "options":
        items = v.rows(p, "items", w, 2, 4)
        for it, iw in items:
            if v.obj(it, iw, ("label", "text", "gains", "costs"), ("recommended",)):
                v.text(it, "label", iw, 60)
                v.text(it, "text", iw, 300)
                v.flag(it, "recommended", iw)
                v.texts(it, "gains", iw, 1, 5, 200)
                v.texts(it, "costs", iw, 1, 5, 200)
        if sum(1 for it, _ in items if isinstance(it, dict) and it.get("recommended") is True) > 1:
            v.err(w, "one option is recommended, or none")
        v.text(p, "note", w, 400)
    elif kind == "screens":
        for it, iw in v.rows(p, "items", w, 2, 5):
            if v.obj(it, iw, ("caption", "wire")):
                v.text(it, "caption", iw, 200)
                check_wire(it.get("wire"), v, iw + ".wire")
    elif kind == "decision":
        for k, n in (("ask", 300), ("of", 90), ("by", 90), ("default", 300)):
            v.text(p, k, w, n)
        for o, ow in v.rows(p, "options", w, 2, 4):
            if v.obj(o, ow, ("label", "text")):
                v.text(o, "label", ow, 60)
                v.text(o, "text", ow, 300)
    elif kind == "roadmap":
        dated = False
        for it, iw in v.rows(p, "items", w, 2, 8):
            if v.obj(it, iw, ("label", "text", "earns"), ("status", "date")):
                for k, n in (("label", 60), ("text", 300), ("earns", 200), ("date", 30)):
                    v.text(it, k, iw, n)
                v.enum(it, "status", iw, STATUSES)
                dated = dated or "date" in it
        v.text(p, "date_owner", w, 120)
        if dated and "date_owner" not in p:
            v.err(w, "an item carries a date: 'date_owner' names who owns the dates, otherwise the order is shown without them")
    elif kind == "text":
        v.texts(p, "paragraphs", w, 1, 6, L)
        v.texts(p, "bullets", w, 1, 8, 300)
        for f, fw in v.rows(p, "figures", w, 1, 3):
            check_figure(f, v, fw)
        if not any(k in p for k in ("text", "paragraphs", "bullets", "figures")):
            v.err(w, "a text page holds a text, paragraphs, bullets or figures")
    v.figures({k: x for k, x in p.items() if k != "figures"}, w, covered)


def check_direction(d: dict, v: V) -> None:
    v.obj(d, "data", ("mode", "product", "generated", "audience", "topic", "stamp", "chapters", "pages"), ("lang", "labels", "theme"))
    v.text(d, "topic", "data", 60)
    v.enum(d, "stamp", "data", STAMPS)
    chs = v.rows(d, "chapters", "data", 1, 8)
    for c, w in chs:
        if v.obj(c, w, ("id", "name", "decision"), ("text",)):
            v.text(c, "name", w, 40)
            v.text(c, "decision", w, 40)
            v.text(c, "text", w, 200)
            if isinstance(c.get("id"), str) and not re.fullmatch(r"[A-Z]", c["id"]):
                v.err(w, "a chapter's 'id' is its letter: A, B, C")
    chapters = v.ids(chs, "chapter")
    pages = v.rows(d, "pages", "data", 2, 60)
    held: dict = {c: [] for c in chapters}
    for i, (p, w) in enumerate(pages):
        if not isinstance(p, dict) or p.get("kind") not in PAGES:
            v.err(w, f"'kind' is one of: {', '.join(PAGE_KINDS)}")
            continue
        check_page(p, v, w, chapters)
        if (p["kind"] == "cover") != (i == 0):
            v.err(w, "the cover is the first page, and the only one")
        if isinstance(p.get("chapter"), str) and p["chapter"] in held:
            held[p["chapter"]].append(p["kind"])
    v.ids(pages, "page")
    if d.get("stamp") == "final" and any(isinstance(o, dict) and o.get("status") == "open" for p, _ in pages if isinstance(p, dict) and p.get("kind") == "objections"
                                         for o in (p.get("items") if isinstance(p.get("items"), list) else [])):
        v.err("data", "the stamp is final and an objection is still open: answer it, move it, or keep the deck a draft")
    for c, kinds in held.items():
        if not kinds:
            v.err("chapters", f"chapter {c} holds no page")
        elif not any(k in CHOICE_KINDS for k in kinds):
            v.err("chapters", f"chapter {c} asks a decision and holds no page that puts the choice: add one of {', '.join(CHOICE_KINDS)}")
    order = [p["chapter"] for p, _ in pages if isinstance(p, dict) and isinstance(p.get("chapter"), str) and p["chapter"] in held]
    if any(order.index(c) != i for i, c in enumerate(order) if i and order[i - 1] != c):
        v.err("pages", "the pages of a chapter stay together: a chapter does not resume after another has begun")


# ---------------------------------------------------------------- prototype

PLACE = re.compile(r"\{([^{}]*)\}")
PLACEHOLDER = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]{0,39})(?::([A-Za-z ]{1,20}))?")
TYPED_NUMBER = re.compile(r"\d{1,9}(\.\d{1,2})?")
FACT_REF = re.compile(r"[A-Za-z0-9#][A-Za-z0-9#_./@: -]{0,59}")      # as REF, and the colon a design tool puts in the identifier of a frame
ACTIONS = {"go": (("to",), ("via",)), "back": ((), ()), "set": (("var",), ("value", "from")), "add": (("var",), ("value", "from")),
           "subtract": (("var",), ("value", "from")), "toggle": (("var",), ()), "append": (("to", "row"), ("at",)), "toast": (("text",), ("result",)),
           "sheet": ((), ("open", "close")), "wait": (("seconds",), ()), "type": (("into",), ("key", "text"))}
# What a block of a prototype may carry beyond the wireframe keys: a condition on every block, and what a tap on it runs.
PROTO_KEYS = {"list": ("from", "row_tap"), "tabs": ("taps",), "chips": ("taps",), "modal": ("taps",), "toast": (), "bar": ("tap", "action_tap"), "toggle": ("tap", "bind")}
REGION_KEYS = ("text", "align", "weight", "size", "radius", "tap", "when")


def plain_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) <= NUM_MAX


def check_fill(s, v: V, w: str, P: dict) -> None:
    """A text of a prototype may show a variable: {name} or {name:format}, the format from a closed list. Nothing else is
    read between braces, and a brace that is not a placeholder is refused: there is no expression to evaluate."""
    if not isinstance(s, str) or ("{" not in s and "}" not in s):
        return
    rest = PLACE.sub("", s)
    if "{" in rest or "}" in rest:
        v.err(w, "a brace that does not close a placeholder: a text shows a variable as {name} or {name:format}, and holds no other brace")
    for inner in PLACE.findall(s):
        m = PLACEHOLDER.fullmatch(inner)
        if not m:
            v.err(w, f"a placeholder is {{name}} or {{name:format}}: {safe(inner, 40)} is neither")
            continue
        name, f = m.group(1), m.group(2) or "plain"
        var = P["vars"].get(name)
        if f not in FORMATS:
            v.err(w, f"the placeholder format '{safe(f, 20)}' is not one of: {', '.join(FORMATS)}")
        elif var is None:
            v.err(w, f"the placeholder names no variable of this variant: {safe(name, 40)}")
        else:
            t = var.get("type")
            fits = t in ("number", "text") if f == "plain" else t == "text" if f == "date" else t == "list" if f == "count" else t == "number"
            if not fits:
                v.err(w, f"the format '{f}' does not fit the {t} variable '{name}': plain shows a number or a text, date a text written YYYY-MM-DD, count a list, the others a number")
            elif f == "currency" and not P["currency"]:
                v.err(w, "the format 'currency' needs the data's 'currency': a code of three capital letters")


def check_when(c, v: V, w: str, P: dict) -> None:
    """One comparison of a variable with a constant or with another variable. A list compares by its length."""
    if not v.obj(c, w, ("var", "op"), ("value", "than")):
        return
    v.enum(c, "op", w, OPS)
    var = P["vars"].get(c.get("var")) if isinstance(c.get("var"), str) else None
    if var is None:
        v.err(w, f"'var': there is no variable called {safe(c.get('var'), 40)}")
        return
    if ("value" in c) == ("than" in c):
        v.err(w, "compares the variable with a constant ('value') or with another variable ('than'): one of the two")
        return
    kind = {"number": "number", "list": "number", "text": "text", "boolean": "boolean"}.get(var.get("type"))
    if "than" in c:
        other = P["vars"].get(c["than"]) if isinstance(c["than"], str) else None
        if other is None:
            v.err(w, f"'than': there is no variable called {safe(c['than'], 40)}")
        elif {"number": "number", "list": "number", "text": "text", "boolean": "boolean"}.get(other.get("type")) != kind:
            v.err(w, "the two variables are not of a kind that compares: number with number (a list counts as its length), text with text, boolean with boolean")
    else:
        x = c["value"]
        ok = plain_number(x) if kind == "number" else isinstance(x, bool) if kind == "boolean" else isinstance(x, str) and len(x) <= TEXT_MAX
        if not ok:
            v.err(w, f"'value' is a constant of the variable's kind: a {kind}" + (" (a list compares by its length)" if var.get("type") == "list" else ""))
    if c.get("op") in OPS[2:] and kind != "number":
        v.err(w, f"'{c['op']}' orders numbers: a text or a boolean is compared with 'is' or 'is not'")


def check_actions(x, v: V, w: str, P: dict, auto: bool = False) -> list:
    """What a tap runs, in order: 1 to 8 actions from the closed list, each read against its own keys. Every variable,
    screen and sheet it names exists in this variant. Returns the actions that are well formed."""
    out = []
    if not isinstance(x, list) or not 1 <= len(x) <= TAP_ACTIONS:
        v.err(w, f"is a list of 1 to {TAP_ACTIONS} actions, each with 'do' from: {', '.join(ACTIONS)}")
        return out
    waited = 0.0
    for i, a in enumerate(x):
        aw = f"{w}[{i}]"
        if not isinstance(a, dict) or not isinstance(a.get("do"), str) or a["do"] not in ACTIONS:
            v.err(aw, f"'do' is one of: {', '.join(ACTIONS)}")
            continue
        k, n = a["do"], len(v.P)
        req, opt = ACTIONS[k]
        v.obj(a, aw, ("do", *req), opt)
        var = P["vars"].get(a.get("var")) if isinstance(a.get("var"), str) else None
        if "var" in req and var is None:
            v.err(aw, f"'var': there is no variable called {safe(a.get('var'), 40)}")
        if k == "go":
            v.enum(a, "via", aw, GO_VIAS)
            if not isinstance(a.get("to"), str) or P["kinds"].get(a["to"]) != "screen":
                v.err(aw, f"'to': there is no screen called {safe(a.get('to'), 40)} in this variant (a sheet or a dialog is opened with 'sheet')")
        elif k == "back":
            if auto:
                v.err(aw, "a screen does not go back by itself: 'back' belongs to a tap")
        elif k in ("set", "add", "subtract") and var is not None:
            t = var.get("type")
            if k != "set" and t != "number":
                v.err(aw, f"'{k}' changes a number variable: '{a['var']}' is a {t}")
            if ("value" in a) == ("from" in a):
                v.err(aw, "takes a constant ('value') or the value of another variable ('from'): one of the two")
            elif "from" in a:
                other = P["vars"].get(a["from"]) if isinstance(a["from"], str) else None
                if other is None or other.get("type") != t:
                    v.err(aw, f"'from' names a variable of the same type ({t}): {safe(a['from'], 40)} is not one")
            else:
                x2 = a["value"]
                if t == "list":
                    check_var({"id": "x", "type": "list", "value": x2, **({"max": var["max"]} if "max" in var else {})}, v, aw)
                elif not (plain_number(x2) if t == "number" else isinstance(x2, bool) if t == "boolean" else isinstance(x2, str) and len(x2) <= TEXT_MAX):
                    v.err(aw, f"'value' is a constant of the variable's type: a {t}")
        elif k == "toggle" and var is not None and var.get("type") != "boolean":
            v.err(aw, f"'toggle' flips a boolean variable: '{a['var']}' is a {var.get('type')}")
        elif k == "append":
            lst = P["vars"].get(a.get("to")) if isinstance(a.get("to"), str) else None
            if lst is None or lst.get("type") != "list":
                v.err(aw, f"'to': there is no list variable called {safe(a.get('to'), 40)}")
            v.enum(a, "at", aw, ("start", "end"))
            if v.obj(a.get("row"), aw + ".row", ("title",), ("sub", "amount")):
                for f in ("title", "sub", "amount"):
                    v.text(a["row"], f, aw + ".row", S)
                    check_fill(a["row"].get(f), v, aw + ".row", P)
        elif k == "toast":
            v.text(a, "text", aw, S)
            v.enum(a, "result", aw, VERDICTS)
            check_fill(a.get("text"), v, aw, P)
        elif k == "sheet":
            if ("open" in a) == ("close" in a):
                v.err(aw, "opens a sheet or a dialog ('open': its id) or closes the one that is open ('close': true): one of the two")
            elif "open" in a and (not isinstance(a["open"], str) or P["kinds"].get(a["open"]) not in ("sheet", "dialog")):
                v.err(aw, f"'open': there is no sheet or dialog called {safe(a['open'], 40)} in this variant (a screen whose 'kind' is sheet or dialog)")
            elif "close" in a and a["close"] is not True:
                v.err(aw, "'close' is true")
        elif k == "wait":
            if v.num(a, "seconds", aw, .1, 5):
                waited += a["seconds"]
        elif k == "type":
            into = P["vars"].get(a.get("into")) if isinstance(a.get("into"), str) else None
            if into is None or into.get("type") not in ("number", "text"):
                v.err(aw, f"'into': there is no number or text variable called {safe(a.get('into'), 40)}")
            if ("key" in a) == ("text" in a):
                v.err(aw, f"writes one key of a keypad ('key': {', '.join(KEYS)}) or a text ('text'): one of the two")
            elif "key" in a and not (isinstance(a["key"], str) and a["key"] in KEYS):
                v.err(aw, f"'key' is one of: {', '.join(KEYS)}")
            elif "text" in a and v.text(a, "text", aw, TYPED_MAX) and into is not None and into.get("type") == "number" and not TYPED_NUMBER.fullmatch(a["text"]):
                v.err(aw, "what is typed into a number variable is a number: digits, and at most two decimals after a point")
        if len(v.P) == n:
            out.append(a)
    if waited > 8:
        v.err(w, f"the waits of one tap add up to {waited:g} s: at most 8, a loading state is short")
    return out


def check_var(x, v: V, w: str) -> None:
    """One named variable of the prototype: its type, its first value, and the bounds the page holds it to."""
    if not isinstance(x, dict) or x.get("type") not in VAR_TYPES:
        v.err(w, f"'type' is one of: {', '.join(VAR_TYPES)}")
        return
    t = x["type"]
    v.obj(x, w, ("id", "type", "value"), {"number": ("min", "max", "decimals"), "list": ("max",)}.get(t, ()))
    val = x.get("value")
    if t == "number":
        ok = [v.num(x, k, w, -NUM_MAX, NUM_MAX) for k in ("value", "min", "max") if k in x]
        v.num(x, "decimals", w, 0, 2, whole=True)
        if all(ok) and "value" in x and not x.get("min", -NUM_MAX) <= x["value"] <= x.get("max", NUM_MAX):
            v.err(w, "'value' lies between 'min' and 'max'")
    elif t == "text":
        if not isinstance(val, str) or len(val) > TEXT_MAX:
            v.err(w, f"'value' is a text of at most {TEXT_MAX} characters; it may be empty")
    elif t == "boolean":
        if not isinstance(val, bool):
            v.err(w, "'value' is true or false")
    else:
        mx = x["max"] if v.num(x, "max", w, 1, LIST_MAX, whole=True) else 12
        if "max" in x and not isinstance(mx, (int, float)):
            mx = 12
        if not isinstance(val, list) or len(val) > mx:
            v.err(w, f"'value' is a list of at most {int(mx)} rows: a list is held to its 'max' (1 to {LIST_MAX}, 12 when absent) and drops its oldest row beyond it")
        else:
            for i, r in enumerate(val):
                if v.obj(r, f"{w}.value[{i}]", ("title",), ("sub", "amount")):
                    for f in ("title", "sub", "amount"):
                        v.text(r, f, f"{w}.value[{i}]", S)


def check_ptarget(t, v: V, w: str) -> bool:
    """What a walkthrough taps: a block by its id, or one part of it (a region of an image, a row of a list, an item of
    tabs, chips or a dialog, the action of a bar). Rows and items are numbered from 0."""
    if not v.obj(t, w, ("id",), ("region", "row", "item", "action")):
        return False
    ok = isinstance(t.get("id"), str)
    if sum(k in t for k in ("region", "row", "item", "action")) > 1:
        v.err(w, "names a block, or one part of it: 'region', 'row', 'item' or 'action', not several")
        ok = False
    if "region" in t and not isinstance(t["region"], str):
        v.err(w, "'region' is the id of a region of the image")
        ok = False
    for k in ("row", "item"):
        if k in t and not v.num(t, k, w, 0, 23, whole=True):
            ok = False
    if "action" in t and t["action"] is not True:
        v.err(w, "'action' is true: the action of a bar")
        ok = False
    return ok


def check_block_proto(b: dict, v: V, w: str, P: dict) -> None:
    """A block of a prototype: the variables its texts show, the condition that shows it, what a tap on it runs."""
    t = b["type"]
    for k in ("title", "text", "sub", "label", "value", "placeholder", "action"):
        check_fill(b.get(k), v, w, P)
    for k in ("items", "actions"):
        for x in b.get(k) if isinstance(b.get(k), list) else []:
            check_fill(x, v, w, P)
    if "when" in b:
        check_when(b["when"], v, w + ".when", P)
    can = False
    for k in ("tap", "action_tap", "row_tap"):
        if k in b:
            check_actions(b[k], v, f"{w}.{k}", P)
            can = True
    if "action_tap" in b and "action" not in b:
        v.err(w, "'action_tap' is what the action of the bar runs: give the bar its 'action'")
    if t == "list":
        if ("rows" in b) == ("from" in b):
            v.err(w, "a list shows its own 'rows', or the rows of a list variable ('from'): one of the two")
        if "from" in b and (not isinstance(b["from"], str) or P["vars"].get(b["from"], {}).get("type") != "list"):
            v.err(w, f"'from': there is no list variable called {safe(b.get('from'), 40)}")
        if "row_tap" in b and "from" not in b:
            v.err(w, "'row_tap' is what a tap on any row of a list variable runs: a list with its own 'rows' gives each row its 'tap'")
        for i, r in enumerate(b.get("rows") if isinstance(b.get("rows"), list) else []):
            if isinstance(r, dict):
                for k in ("title", "sub", "amount"):
                    check_fill(r.get(k), v, f"{w}.rows[{i}]", P)
                if "tap" in r:
                    check_actions(r["tap"], v, f"{w}.rows[{i}].tap", P)
                    can = True
    if "taps" in b:
        n = len(b.get("actions") or []) if t == "modal" else len(b["items"]) if isinstance(b.get("items"), list) else b.get("count") if isinstance(b.get("count"), int) else 0
        if not isinstance(b["taps"], list) or len(b["taps"]) != n:
            v.err(w, f"'taps' holds one list of actions per item ({n}), in order; an empty list for an item that does nothing")
        else:
            for i, x in enumerate(b["taps"]):
                if x != []:
                    check_actions(x, v, f"{w}.taps[{i}]", P)
                    can = True
    if "bind" in b and (not isinstance(b["bind"], str) or P["vars"].get(b["bind"], {}).get("type") != "boolean"):
        v.err(w, f"'bind': there is no boolean variable called {safe(b.get('bind'), 40)}")
    if t == "image":
        for i, r in enumerate(b.get("regions") if isinstance(b.get("regions"), list) else []):
            if not isinstance(r, dict):
                continue
            rw = f"{w}.regions[{i}]"
            if v.text(r, "text", rw, S):
                check_fill(r["text"], v, rw, P)
            v.enum(r, "align", rw, ALIGNS)
            v.enum(r, "weight", rw, WEIGHTS)
            v.num(r, "size", rw, 20, 95)
            v.num(r, "radius", rw, 0, 50)
            if any(k in r for k in ("align", "weight", "size", "radius")) and "text" not in r:
                v.err(rw, "'align', 'weight', 'size' and 'radius' dress the 'text' drawn on the region: there is none")
            if "when" in r:
                check_when(r["when"], v, rw + ".when", P)
            if "tap" in r:
                check_actions(r["tap"], v, rw + ".tap", P)
                can = True
    if can and "id" not in b:
        v.err(w, "a block that can be tapped carries an 'id': a walkthrough names what it taps")


class Machine:
    """One variant run the way the page runs it: the same variables, the same actions in the same order, the same caps.
    It is how a walkthrough is checked: by playing it. Time only orders things here; the page gives it its seconds."""

    def __init__(self, P: dict) -> None:
        self.P, self.vars = P, {}
        for i, d in P["vars"].items():
            self.put(i, d.get("value"))
        self.screen, self.sheet, self.stack, self.q, self.seq = P["start"], None, [], [], 0
        self.chain = self.total = 0
        self.seen, self.fault, self.wrote = [P["start"]], None, None

    def put(self, i: str, x) -> None:
        d = self.P["vars"][i]
        t = d.get("type")
        if t == "number":
            x = x if plain_number(x) else 0
            self.vars[i] = min(max(x, d.get("min", -NUM_MAX) if plain_number(d.get("min")) else -NUM_MAX), d.get("max", NUM_MAX) if plain_number(d.get("max")) else NUM_MAX)
        elif t == "boolean":
            self.vars[i] = x is True
        elif t == "text":
            self.vars[i] = x[:TEXT_MAX] if isinstance(x, str) else ""
        else:
            self.vars[i] = [r for r in x if isinstance(r, dict)][: self.cap(d)] if isinstance(x, list) else []

    @staticmethod
    def cap(d: dict) -> int:
        m = d.get("max")
        return int(min(max(m, 1), LIST_MAX)) if plain_number(m) else 12

    def value(self, i: str):
        x = self.vars.get(i)
        return len(x) if isinstance(x, list) else x

    def truth(self, c) -> bool:
        if not isinstance(c, dict) or c.get("var") not in self.vars or c.get("op") not in OPS:
            return True
        a = self.value(c["var"])
        if isinstance(c.get("than"), str):
            if c["than"] not in self.vars:
                return True
            b = self.value(c["than"])
        else:
            b = c.get("value")
        op = c["op"]
        same = type(a) is type(b) or (plain_number(a) and plain_number(b))
        if op == "is":
            return same and a == b
        if op == "is not":
            return not (same and a == b)
        if not (plain_number(a) and plain_number(b)):
            return False
        return a > b if op == "above" else a >= b if op == "at least" else a < b if op == "below" else a <= b

    def find(self, q):
        """What a tap on this target runs on the screen as it stands: (True, actions) when the thing is there, (False, None) when it is not."""
        s = self.P["screens"].get(self.sheet or self.screen)
        if not isinstance(s, dict) or not isinstance(q, dict) or not isinstance(q.get("id"), str):
            return False, None
        hit = []

        def seek(blocks, depth):
            for x in blocks if isinstance(blocks, list) else []:
                if not isinstance(x, dict) or x.get("hidden") is True or not self.truth(x.get("when")):
                    continue
                if x.get("id") == q["id"] and not hit:
                    hit.append(x)
                if x.get("type") == "card" and not depth:
                    seek(x.get("blocks"), 1)
        seek(s.get("blocks"), 0)
        if not hit:
            return False, None
        b = hit[0]
        t = b.get("type")
        if "region" in q:
            for r in b.get("regions") if t == "image" and isinstance(b.get("regions"), list) else []:
                if isinstance(r, dict) and r.get("id") == q["region"] and self.truth(r.get("when")):
                    return True, r.get("tap")
            return False, None
        if "row" in q:
            if t != "list" or not plain_number(q["row"]):
                return False, None
            if isinstance(b.get("from"), str):
                return (True, b.get("row_tap")) if 0 <= q["row"] < min(len(self.vars.get(b["from"]) or []), 8) else (False, None)
            rows = b.get("rows") if isinstance(b.get("rows"), list) else []
            return (True, rows[int(q["row"])].get("tap")) if 0 <= q["row"] < len(rows) and isinstance(rows[int(q["row"])], dict) else (False, None)
        if "item" in q:
            if t not in ("tabs", "chips", "modal") or not plain_number(q["item"]):
                return False, None
            n = len(b.get("actions") or []) if t == "modal" else len(b["items"]) if isinstance(b.get("items"), list) else b.get("count", 0)
            taps = b.get("taps") if isinstance(b.get("taps"), list) else []
            return (True, taps[int(q["item"])] if q["item"] < len(taps) else None) if 0 <= q["item"] < n else (False, None)
        if q.get("action") is True:
            return (True, b.get("action_tap")) if t == "bar" and isinstance(b.get("action"), str) else (False, None)
        return True, b.get("tap")

    def schedule(self, actions, t: float, auto: bool = False) -> None:
        for a in actions if isinstance(actions, list) else []:
            if not isinstance(a, dict):
                continue
            if a.get("do") == "wait":
                t += a["seconds"] if plain_number(a.get("seconds")) else .5
                continue
            self.q.append((t, self.seq, a, auto))
            self.seq += 1

    def fill(self, s) -> str:
        return PLACE.sub(lambda m: str(self.vars.get(m.group(1).split(":")[0], "")), s) if isinstance(s, str) else ""

    def show(self, i: str) -> None:
        self.screen, self.sheet = i, None
        if i not in self.seen:
            self.seen.append(i)

    def run(self, a: dict, t: float, auto: bool) -> None:
        k, scr = a.get("do"), self.P["screens"]
        var = a.get("var") if isinstance(a.get("var"), str) and a.get("var") in self.vars else None
        if k == "go":
            to = a.get("to")
            if self.P["kinds"].get(to) != "screen":
                return
            if to == self.screen:
                self.sheet = None
                return
            if a.get("via") == "back":
                at = [i for i, x in enumerate(self.stack) if x == to]
                self.stack = self.stack[: at[-1]] if at else []
            elif not auto:
                self.stack = (self.stack + [self.screen])[-STACK_MAX:]
            self.show(to)
            self.schedule(scr[to].get("enter"), t, True)
        elif k == "back":
            if self.sheet:
                self.sheet = None
            elif self.stack:
                self.show(self.stack.pop())
            else:
                self.fault = "a 'back' ran with no screen to go back to"
        elif k == "set" and var:
            self.put(var, self.vars.get(a["from"]) if isinstance(a.get("from"), str) else a.get("value"))
        elif k in ("add", "subtract") and var and plain_number(self.vars[var]):
            x = self.vars.get(a["from"]) if isinstance(a.get("from"), str) else a.get("value")
            self.put(var, self.vars[var] + (1 if k == "add" else -1) * (x if plain_number(x) else 0))
        elif k == "toggle" and var:
            self.vars[var] = self.vars[var] is not True
        elif k == "append" and isinstance(a.get("to"), str) and isinstance(self.vars.get(a["to"]), list) and isinstance(a.get("row"), dict):
            row, lst, n = {f: self.fill(x) for f, x in a["row"].items()}, self.vars[a["to"]], self.cap(self.P["vars"][a["to"]])
            self.vars[a["to"]] = (lst + [row])[-n:] if a.get("at") == "end" else ([row] + lst)[:n]
        elif k == "sheet":
            if isinstance(a.get("open"), str) and self.P["kinds"].get(a["open"]) in ("sheet", "dialog") and self.sheet != a["open"]:
                self.sheet = a["open"]
                if a["open"] not in self.seen:
                    self.seen.append(a["open"])
                self.schedule(scr[a["open"]].get("enter"), t, True)
            elif a.get("close") is True:
                self.sheet = None
        elif k == "type" and isinstance(a.get("into"), str) and a["into"] in self.vars:
            i, d = a["into"], self.P["vars"][a["into"]]
            self.wrote, cur = i, self.vars[i]
            if d.get("type") == "text":
                key, txt = a.get("key"), a.get("text")
                self.put(i, cur + txt[:TYPED_MAX] if isinstance(txt, str) else "" if key == "clear" else cur[:-1] if key == "back" else cur + key if isinstance(key, str) and key in KEYS else cur)
            elif d.get("type") == "number":
                if isinstance(a.get("text"), str):
                    self.put(i, float(a["text"]) if TYPED_NUMBER.fullmatch(a["text"]) else 0)
                else:
                    p = 10 ** int(d["decimals"]) if plain_number(d.get("decimals")) else 1
                    u, key = round(cur * p), a.get("key")
                    u = 0 if key == "clear" else u // 10 if key == "back" else u * 10 + int(key) if isinstance(key, str) and key.isdigit() and len(key) == 1 else u
                    if u / p <= (d["max"] if plain_number(d.get("max")) else NUM_MAX):
                        self.put(i, u / p)

    def drain(self) -> None:
        """Everything a tap set going, to its end: the remaining actions first, then what a screen does by itself."""
        guard = 0
        while self.q and guard < 4000:
            guard += 1
            self.q.sort(key=lambda o: (o[0], o[1]))
            t, _, a, auto = self.q.pop(0)
            if self.chain >= CHAIN_CAP or self.total >= FLOW_CAP:
                self.q, self.fault = [], f"more than {CHAIN_CAP} actions ran from one tap, or {FLOW_CAP} in the walkthrough: the page stops there"
                return
            self.chain += 1
            self.total += 1
            self.run(a, t, auto)


def run_flow(P: dict, steps: list, v: V, w: str) -> dict | None:
    """Play a walkthrough against the machine. A step that taps something not on the screen at that moment, or something
    that does nothing, is refused with its number. Returns what the page will count: user actions, screens, things typed."""
    m, taps, typed, last = Machine(P), 0, 0, None
    for i, (st, sw) in enumerate(steps):
        if not isinstance(st, dict):
            return None
        where, var = m.sheet or m.screen, None
        if "wait" in st:
            continue
        if "tap" in st:
            there, acts = m.find(st["tap"])
            if not there:
                v.err(sw, f"taps '{safe(st['tap'].get('id'), 40)}'" + "".join(f", {k} {safe(st['tap'][k], 40)}" for k in ("region", "row", "item", "action") if k in st["tap"])
                      + f", which is not on the screen at that step ({where}): it is not defined there, or its condition hides it")
                return None
            if not isinstance(acts, list) or not acts:
                v.err(sw, f"taps '{safe(st['tap'].get('id'), 40)}' on {where}, and a tap there runs nothing: a walkthrough taps what answers")
                return None
            var = next((a.get("into") for a in acts if isinstance(a, dict) and a.get("do") == "type"), None)
        else:
            y = st["type"]
            if "at" in y and not m.find(y["at"])[0]:
                v.err(sw, f"types at '{safe(y['at'].get('id'), 40)}', which is not on the screen at that step ({where})")
                return None
            acts, var = [{"do": "type", "into": y["into"], "text": y["text"]}], y["into"]
        taps += 1
        if var is not None and var != last:
            typed += 1
        last = var
        m.chain = 0
        m.schedule(acts, 0.0)
        m.drain()
        if m.fault:
            v.err(sw, m.fault)
            return None
    return {"actions": taps, "screens": len(m.seen), "typed": typed, "ends": m.sheet or m.screen}


def check_flow_steps(f: dict, v: V, w: str, P: dict) -> list:
    """The steps of a walkthrough, read for their form. Each is one user action: a tap, something typed, or a wait."""
    steps, out = v.rows(f, "steps", w, 1, FLOW_STEPS), []
    for st, sw in steps:
        if not v.obj(st, sw, (), ("tap", "type", "wait", "caption")):
            return []
        if sum(k in st for k in ("tap", "type", "wait")) != 1:
            v.err(sw, "a step is one user action: 'tap' (a block or a part of it), 'type' (a text into a variable) or 'wait' (seconds)")
            return []
        v.text(st, "caption", sw, 90)
        ok = True
        if "tap" in st:
            ok = check_ptarget(st["tap"], v, sw + ".tap")
        elif "wait" in st:
            ok = v.num(st, "wait", sw, .2, 6)
        elif v.obj(st["type"], sw + ".type", ("into", "text"), ("at",)):
            y = st["type"]
            into = P["vars"].get(y.get("into")) if isinstance(y.get("into"), str) else None
            if into is None or into.get("type") not in ("number", "text"):
                v.err(sw + ".type", f"'into': there is no number or text variable called {safe(y.get('into'), 40)}")
                ok = False
            if not v.text(y, "text", sw + ".type", TYPED_MAX):
                ok = False
            elif into is not None and into.get("type") == "number" and not TYPED_NUMBER.fullmatch(y["text"]):
                v.err(sw + ".type", "what is typed into a number variable is a number: digits, and at most two decimals after a point")
                ok = False
            if "at" in y and not check_ptarget(y["at"], v, sw + ".type.at"):
                ok = False
        else:
            ok = False
        if not ok:
            return []
        out.append((st, sw))
    if out and not any("tap" in st or "type" in st for st, _ in out):
        v.err(w, "a walkthrough does something: at least one step taps or types")
        return []
    return out


def check_variant(d: dict, var: dict, w: str, v: V, flow_ids: dict, multi: bool) -> dict | None:
    """One way of building the thing: what it is made of (its own screens, variables and walkthroughs where it differs,
    the shared ones where it does not), checked as one prototype, and each of its walkthroughs played to its end."""
    for k, n in (("name", 40), ("line", 140), ("status_note", M)):
        v.text(var, k, w, n)
    v.enum(var, "status", w, STATUSES)
    v.enum(var, "fidelity", w, FIDELITIES)
    v.figures({k: var.get(k) for k in ("name", "line", "status_note")}, w, False)
    if "theme" in var:
        check_theme(var["theme"], v, w + ".theme")
    own_scr, own_state, own_flows = v.rows(var, "screens", w, 1, 40), v.rows(var, "state", w, 1, 24), v.rows(var, "flows", w, 1, 8)
    v.ids(own_scr, "screen")
    v.ids(own_state, "variable")
    mine = v.ids(own_flows, "flow")
    for f, fw in own_flows:
        if v.obj(f, fw, ("id", "steps")) and isinstance(f.get("id"), str) and f["id"] not in flow_ids:
            v.err(fw, f"there is no walkthrough called {safe(f['id'], 40)} in the data's 'flows': the same walkthroughs exist in every variant, so each is named there")
    never = {}
    for x, xw in v.rows(var, "not_applicable", w, 1, 8):
        if v.obj(x, xw, ("flow", "reason")):
            v.text(x, "reason", xw, 200)
            if v.ref(x, "flow", xw, flow_ids, "walkthrough"):
                if x["flow"] in mine:
                    v.err(xw, f"'{x['flow']}' is declared not applicable and given steps: one of the two")
                never[x["flow"]] = x
    if not multi and never:
        v.err(w, "'not_applicable' says a walkthrough of the comparison does not exist on this side: with one variant there is nothing to compare, leave the walkthrough out")
    # what this variant is made of
    def merged(shared, own, base):
        out = {}
        for rows, pre in ((shared, f"data.{base}"), (own, f"{w}.{base}")):
            for i, x in enumerate(rows if isinstance(rows, list) else []):
                if isinstance(x, dict) and isinstance(x.get("id"), str) and ID.fullmatch(x["id"]) and x["id"] not in RESERVED:
                    out[x["id"]] = (x, f"{pre}[{i}]")
        return out
    state, screens = merged(d.get("state"), var.get("state"), "state"), merged(d.get("screens"), var.get("screens"), "screens")
    for x, xw in state.values():
        check_var(x, v, xw)
    if not screens:
        v.err(w, "the variant has no screen: give 'screens' to the data, to the variant, or to both")
        return None
    if len(screens) > 40 or len(state) > 24:
        v.err(w, "a variant is made of at most 40 screens and 24 variables, its own and the shared ones together")
    kinds = {i: (s.get("kind", "screen") if s.get("kind", "screen") in SCREEN_KINDS else "screen") for i, (s, _) in screens.items()}
    P = {"vars": {i: x for i, (x, _) in state.items() if x.get("type") in VAR_TYPES}, "screens": {i: s for i, (s, _) in screens.items()}, "kinds": kinds,
         "currency": isinstance(d.get("currency"), str), "start": None}
    v.proto, v.used, auto = P, set(), {}
    for i, (s, sw) in screens.items():
        if not v.obj(s, sw, ("id", "blocks"), ("kind", "enter")):
            continue
        v.enum(s, "kind", sw, SCREEN_KINDS)
        check_blocks(s.get("blocks"), v, sw)
        blocks = [b for b in s["blocks"] if isinstance(b, dict)] if isinstance(s.get("blocks"), list) else []
        types = [b.get("type") for b in blocks]
        if any(b.get("type") == "image" and b.get("fill") is True for b in blocks):
            if types.count("image") > 1 or any(k not in ("image", "toast", "modal") for k in types):
                v.err(sw, "a screen filled by an image holds that image alone, with a toast or a modal over it at most")
            if kinds[i] != "screen":
                v.err(sw, "a sheet or a dialog is not filled by an image: show the image as a block, without 'fill'")
        if "enter" in s:
            auto[i] = check_actions(s["enter"], v, sw + ".enter", P, auto=True)
    v.proto = None
    used = v.used
    start = var.get("start", d.get("start"))
    first = next((i for i in screens if kinds[i] == "screen"), None)
    if start is None:
        start = first
    if not isinstance(start, str) or kinds.get(start) != "screen":
        v.err(w, f"'start' names the screen the prototype opens on (not a sheet or a dialog): {safe(start, 40)} is not one of this variant's screens")
        return None
    P["start"] = start
    # nothing a screen does by itself may come back to itself: every 'go' and every sheet it opens unasked is followed
    edges = {i: [a.get("to") if a.get("do") == "go" else a.get("open") for a in acts if a.get("do") in ("go", "sheet") and isinstance(a.get("to", a.get("open")), str)] for i, acts in auto.items()}
    done: set = set()

    def follow(i, path):
        if i in path:
            v.err(screens[path[0]][1] + ".enter", f"what the screens do by themselves comes back to where it began ({' > '.join(path[path.index(i):] + [i])}): it would run forever")
            return True
        if i in done:
            return False
        if any(follow(n, path + [i]) for n in edges.get(i, [])):
            return True
        done.add(i)
        return False
    for i in edges:
        if follow(i, []):
            break
    # the walkthroughs: the shared steps, or this variant's own; each one played
    counts, own = {}, {f["id"]: (f, fw) for f, fw in own_flows if isinstance(f, dict) and isinstance(f.get("id"), str)}
    for i, (f, fw) in flow_ids.items():
        if i in never:
            continue
        src, sw = own.get(i, (f, fw))
        if not isinstance(src, dict) or "steps" not in src:
            v.err(w, f"the walkthrough '{i}' has no steps on this side: give it steps (in the data's 'flows' or in the variant's), or declare it in 'not_applicable' with the reason" if multi
                  else f"the walkthrough '{i}' has no steps")
            continue
        n = len(v.P)
        steps = check_flow_steps(src, v, sw, P)
        v.figures([st.get("caption") for st, _ in steps], sw, False)
        if steps and len(v.P) == n:
            try:
                got = run_flow(P, steps, v, sw)
            except (KeyError, TypeError, ValueError, IndexError, AttributeError):
                got = None
                v.err(sw, "could not be played: the screens it crosses are not well formed (see the other problems)")
            if got is not None:
                counts[i] = got
    return {"id": var.get("id"), "used": used, "counts": counts, "theme": {**(d["theme"] if isinstance(d.get("theme"), dict) else {}), **(var["theme"] if isinstance(var.get("theme"), dict) else {})},
            "fidelity": var.get("fidelity", d.get("fidelity", "wireframe")), "never": never}


def check_facts(var: dict, w: str, v: V) -> dict:
    """What the people who decide need to know about one way, row by row, each with where it was read or the word estimate."""
    table = {}
    for r, rw in v.rows(var, "facts", w, 1, 14):
        if not v.obj(r, rw, ("kind", "value"), ("label", "weighs", "source", "checked", "basis", "ref", "note", "state", "decided_elsewhere")):
            continue
        v.enum(r, "kind", rw, FACT_KINDS)
        for k, n in (("label", 60), ("value", 200), ("note", 200)):
            v.text(r, k, rw, n)
        v.flag(r, "decided_elsewhere", rw)
        v.enum(r, "weighs", rw, WEIGHS)
        v.enum(r, "state", rw, FEATURE_STATES)
        if "ref" in r and not (isinstance(r["ref"], str) and FACT_REF.fullmatch(r["ref"])):
            v.err(rw, "'ref' is an identifier kept as text (a branch, a change, a folder, a frame): letters, digits, # _ . / @ : - and spaces, at most 60")
        if (r.get("kind") == "other") != ("label" in r):
            v.err(rw, "a row of kind 'other' carries its 'label'; the other kinds are named by the page")
        if r.get("basis") == "simulated":
            v.err(rw, "a fact is read at a source or is an estimate: 'basis' is estimate")
        v.sourced(r, rw)
        if not ("source" in r or "basis" in r):
            v.err(rw, "a fact says where it was read ('source' and 'checked') or that it is an estimate ('basis': estimate)")
        if "weighs" not in r and r.get("decided_elsewhere") is not True:
            v.err(rw, f"'weighs' says how the row counts for this variant ({', '.join(WEIGHS)}); a row marked 'decided_elsewhere' is not weighed")
        if (r.get("kind") == "built today") != ("state" in r):
            v.err(rw, f"the row 'built today' carries the 'state' of this way as it was read ({', '.join(FEATURE_STATES)}), and no other row does")
        key = (r.get("kind"), r.get("label"))
        if isinstance(r.get("kind"), str) and key in table:
            v.err(rw, "the same fact is stated twice for this variant")
        elif isinstance(r.get("kind"), str):
            table[key] = r
    return table


def check_prototype(d: dict, v: V) -> None:
    """A product the viewer tries, alone or as one to four ways of building the same thing compared like for like."""
    v.obj(d, "data", ("mode", "product", "generated", "audience", "frame", "brief", "variants", "flows"),
          ("lang", "labels", "theme", "fidelity", "assets", "screens", "state", "start", "currency", "judge", "trail", "decision",
           "glossary", "watch", "competitors", "complexity", "claims", "threats", "assumptions", "thirty", "budget", "repeats"))
    v.once = True
    v.enum(d, "frame", "data", FRAMES)
    v.enum(d, "fidelity", "data", FIDELITIES)
    if "currency" in d and not (isinstance(d["currency"], str) and re.fullmatch(r"[A-Z]{3}", d["currency"])):
        v.err("data", "'currency' is a currency code of three capital letters")
    v.assets = check_assets(d, v, 24)
    v.ids(v.rows(d, "screens", "data", 1, 40), "screen")
    v.ids(v.rows(d, "state", "data", 1, 24), "variable")
    flows = v.rows(d, "flows", "data", 1, 8)
    for f, fw in flows:
        if v.obj(f, fw, ("id", "title"), ("steps",)):
            v.text(f, "title", fw, 40)
    flow_ids = {i: (f, fw) for f, fw in flows if isinstance(f, dict) and isinstance(f.get("id"), str) for i in [f["id"]]}
    v.ids(flows, "walkthrough")
    variants = v.rows(d, "variants", "data", 1, 4)
    v.ids(variants, "variant")
    multi, shown, tables, outs = len(variants) > 1, set(), [], []
    for var, w in variants:
        if not v.obj(var, w, ("id", "name", "line", "status"), ("status_note", "theme", "fidelity", "screens", "state", "flows", "start", "not_applicable", "facts")):
            continue
        got = check_variant(d, var, w, v, flow_ids, multi)
        table = check_facts(var, w, v)
        built = table.get(("built today", None))
        if built is None and (multi or d.get("audience") in OUTSIDE):
            v.err(w, "the facts hold no row 'built today': what exists of this way today is never left out " + ("of a comparison" if multi else f"in front of {d.get('audience')}"))
        elif built is not None and built.get("state") == "planned" and var.get("status") in ("live", "built", "in test"):
            v.err(w, f"'status' is {var['status']} and the row 'built today' says planned (nothing exists): one of the two is wrong")
        if "facts" in var:
            tables.append((var.get("id"), table))
        if got is None:
            continue
        outs.append(got)
        shown |= got["used"]
        real = sorted(i for i in got["used"] if isinstance(v.assets.get(i), dict) and v.assets[i].get("kind") in REAL_KINDS)
        fid = got["fidelity"]
        if fid == "captured" and not real:
            v.err(w, "'fidelity' is captured and no design frame, build screenshot or photo is on this variant's screens: say wireframe or styled, on the variant if it differs from the others")
        if fid in ("wireframe", "styled") and real:
            v.err(w, f"this variant's screens show a real image ({', '.join(real)}): its 'fidelity' is captured")
        if fid == "styled" and not ("accent" in got["theme"] and "source" in got["theme"]):
            v.err(w, "'fidelity' is styled: the 'theme' (the data's, with the variant's own over it) carries the product's tokens, at least 'accent', with 'source' and 'checked'")
    # the frame around it
    b = d.get("brief")
    v.used = set()
    if v.obj(b, "brief", ("headline", "context"), ("screens", "source", "checked", "basis")):
        v.text(b, "headline", "brief", 120)
        v.texts(b, "context", "brief", 1, 3, 300)
        roles = []
        for s, sw in v.rows(b, "screens", "brief", 1, 3):
            if v.obj(s, sw, ("role", "caption"), ("asset", "blocks", "status", "frame")):
                v.enum(s, "role", sw, BRIEF_ROLES)
                v.enum(s, "status", sw, STATUSES)
                v.enum(s, "frame", sw, FRAMES)
                v.text(s, "caption", sw, 120)
                roles.append(s.get("role"))
                if ("asset" in s) == ("blocks" in s):
                    v.err(sw, "a reference screen is an image ('asset') or a wireframe ('blocks'): one of the two")
                elif "asset" in s:
                    if v.ref(s, "asset", sw, v.assets, "asset"):
                        v.used.add(s["asset"])
                else:
                    check_blocks(s["blocks"], v, sw)
                if s.get("role") == "target" and "status" not in s:
                    v.err(sw, "a 'target' screen is not the product yet: it carries its 'status'")
        if len(set(roles)) != len(roles):
            v.err("brief", f"each reference screen has its own role ({', '.join(BRIEF_ROLES)}): one is used twice")
        v.figures({k: x for k, x in b.items() if k != "screens"}, "brief", v.sourced(b, "brief"))
    shown |= v.used
    for i in sorted(set(v.assets) - shown):
        v.err("assets", f"asset '{i}' is declared and never shown: a page lists the sources of what it shows, and nothing else")
    j = d.get("judge")
    if "judge" in d and v.obj(j, "judge", ("this", "not_this"), ("assumes", "if_it_changes")):
        v.text(j, "this", "judge", 200)
        v.text(j, "not_this", "judge", 200)
        if "assumes" in j and v.obj(j["assumes"], "judge.assumes", ("decision", "owner", "held_in")):
            for k in ("decision", "owner", "held_in"):
                v.text(j["assumes"], k, "judge.assumes", 140)
        if "if_it_changes" in j and v.obj(j["if_it_changes"], "judge.if_it_changes", ("changes", "stays")):
            v.texts(j["if_it_changes"], "changes", "judge.if_it_changes", 1, 4, 200)
            v.texts(j["if_it_changes"], "stays", "judge.if_it_changes", 1, 4, 200)
        if ("assumes" in j) != ("if_it_changes" in j):
            v.err("judge", "'assumes' (the decision taken elsewhere: its name, its owner, the document that holds it) and 'if_it_changes' (what changes, what stays) go together")
        v.figures(j, "judge", False)
    elif multi and "judge" not in d:
        v.err("data", "two or more variants are compared and 'judge' is missing: a comparison says what to judge and what not to judge, or it is refused")
    for e, ew in v.rows(d, "trail", "data", 1, 12):
        if v.obj(e, ew, ("date", "tried", "result", "why", "source")):
            if not (isinstance(e.get("date"), str) and MONTH.fullmatch(e["date"])):
                v.err(ew, "'date' is when it was tried: YYYY-MM or YYYY-MM-DD")
            v.text(e, "tried", ew, 200)
            v.text(e, "why", ew, 300)
            v.text(e, "source", ew, M)
            v.enum(e, "result", ew, TRAIL_RESULTS)
    if "decision" in d and v.obj(d["decision"], "decision", ("ask", "of", "by", "options", "default"), ("source", "checked", "basis")):
        q = d["decision"]
        for k, n in (("ask", 300), ("of", 90), ("by", 90), ("default", 300)):
            v.text(q, k, "decision", n)
        for o, ow in v.rows(q, "options", "decision", 2, 4):
            if v.obj(o, ow, ("label", "text")):
                v.text(o, "label", ow, 60)
                v.text(o, "text", ow, 300)
        v.figures(q, "decision", v.sourced(q, "decision"))
    # like for like: every walkthrough on every side or declared absent (checked above), and a facts table nobody wins outright
    if multi:
        if len(tables) != len(variants):
            v.err("variants", "every variant of a comparison carries its 'facts'")
        nobody_wins(tables, j, v)
    v.counts = [(o["id"], o["counts"], o["never"]) for o in outs]
    # what the page says beyond the device: effort, threats, the switch, claims, the glossary, its words per tab
    vmap = {x["id"]: x for x, _ in variants if isinstance(x, dict) and isinstance(x.get("id"), str) and ID.fullmatch(x["id"]) and x["id"] not in RESERVED}
    check_words(d, v, vmap, flow_ids, TAB_IDS)
    if not v.P:
        v.report = judge_words(export_of(d, v), v, counts_of(v))


# ---------------------------------------------------------------- what the page says, checked on its words: the export

# A comparison that a sentence makes is asserted, and the engine evaluates it. Effort counted beyond taps, threats per
# variant, an assumption switch, a glossary, a budget of words per tab, one point said once. The same checks run on a
# page built here and on the export of a page built by hand (--check-export).
EXPORT = "product-demo/1"
COMPLEXITY_KINDS = ("hardware to own", "paper to keep", "secrets to remember", "outside parties to trust", "other")
CLAIM_OPS = ("below", "at most", "equal to", "at least", "above")
METRICS = ("score", "row", "flow", "threats", "facts")
FLOW_COUNTS = ("user actions", "screens", "things typed")
THREAT_VERDICTS = ("holds", "partial", "fails", "not applicable")
THREAT_CLASSES = ("fails", "loses", "holds")              # loses: fails or partial
# The checklists a threat model is held against. Ids here, the wording in references/threat-presets.md.
THREAT_PRESETS = {"consumer custody": ("theft-unlocked", "loss-no-backup", "loss-cloud-locked", "phishing-fake-app", "malware-update", "provider-breach-order",
                                       "cloud-takeover", "provider-fooled", "vendor-gone", "hardware-loss", "home-disaster", "two-losses", "coercion", "inheritance")}
GENERIC_VERBS = ("get", "use", "open", "do", "try", "see")
COMPARE_WORDS = re.compile(r"\b(below|above|fewer|more|lower|higher|simpler|cheaper)\b", re.I)
TAB_IDS = ("brief", "prototype", "complexity", "threats", "trail", "decision")
BUDGET = {"brief": 250, "prototype": 220, "complexity": 160, "threats": 260, "trail": 260, "decision": 160}
OTHER_BUDGET, SIMILAR, SAY_MIN = 250, 0.8, 5             # words for a tab the defaults do not name; the likeness of two sentences that say one thing; shorter sentences are not compared
WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.U)
SENTENCE = re.compile(r"(?<=[.!?;:])\s+")


def words(s: str) -> list:
    return WORD.findall(s.lower()) if isinstance(s, str) else []


def check_words(d: dict, v: V, variants: dict, flows: dict, tabs, export: bool = False) -> dict:
    """The keys every prototype and every export share for what the page says: glossary, watch, competitors, complexity,
    claims, threats, assumptions, thirty, budget, repeats. Read for their form; returns what the other checks need."""
    out = {"competitors": {}, "rows": {}, "threats": {}, "states": [], "kinds": set()}
    terms = {}
    for g, gw in v.rows(d, "glossary", "data", 1, 24):
        if v.obj(g, gw, ("term", "line"), ("see",)):
            v.text(g, "term", gw, 40)
            v.text(g, "line", gw, 200)
            v.text(g, "see", gw, 40)
            if isinstance(g.get("term"), str):
                k = g["term"].strip().casefold()
                if k in terms:
                    v.err(gw, f"the term '{safe(g['term'], 40)}' is defined twice")
                terms[k] = g
    for g, gw in v.rows(d, "glossary", "data", 1, 24):
        if isinstance(g, dict) and isinstance(g.get("see"), str) and g["see"].strip().casefold() not in terms:
            v.err(gw, f"'see' names a term the glossary does not define: {safe(g['see'], 40)}")
    out["terms"] = terms
    out["watch"] = v.texts(d, "watch", "data", 1, 24, 40)
    for c, cw in v.rows(d, "competitors", "data", 1, 8):
        if v.obj(c, cw, ("id", "name", "kind", "source", "checked")):
            v.text(c, "name", cw, 60)
            v.text(c, "kind", cw, 40)
            v.sourced(c, cw, need=True)
    comp = v.ids(v.rows(d, "competitors", "data", 1, 8), "competitor")
    for i in comp:
        if i in variants:
            v.err("competitors", f"'{safe(i, 40)}' is the id of a variant and of a competitor: one id names one thing")
    out["competitors"] = comp
    out["kinds"] = {c["kind"].strip().casefold() for c in comp.values() if isinstance(c.get("kind"), str)}
    subjects = list(variants) + list(comp)
    cx = d.get("complexity")
    if "complexity" in d and v.obj(cx, "complexity", ("rows", "weights"), ("note",)):
        v.text(cx, "note", "complexity", 300)
        rows = v.rows(cx, "rows", "complexity", 1, 8)
        out["rows"] = v.ids(rows, "complexity row")
        for r, rw in rows:
            if not v.obj(r, rw, ("id", "kind", "counts"), ("label", "source", "checked", "basis")):
                continue
            v.enum(r, "kind", rw, COMPLEXITY_KINDS)
            v.text(r, "label", rw, 40)
            if (r.get("kind") == "other") != ("label" in r):
                v.err(rw, "a row of kind 'other' carries its 'label'; the other kinds are named by the page")
            v.sourced(r, rw, need=True)
            if v.obj(r.get("counts"), rw + ".counts", tuple(subjects)):
                for k in r["counts"]:
                    v.num(r["counts"], k, rw + ".counts", 0, 99, whole=True)
        w = cx.get("weights")
        if v.obj(w, "complexity.weights", tuple(out["rows"])):
            for k in w:
                v.num(w, k, "complexity.weights", .5, 10)
    st = d.get("assumptions")
    if "assumptions" in d and v.obj(st, "assumptions", ("states", "changes", "open_items"), ("label",)):
        v.text(st, "label", "assumptions", 40)
        states = v.rows(st, "states", "assumptions", 2, 2)
        for s, sw in states:
            if v.obj(s, sw, ("id", "label")):
                v.text(s, "label", sw, 40)
        out["states"] = list(v.ids(states, "state"))
    out["threats"] = {}
    th = d.get("threats")
    if "threats" in d and v.obj(th, "threats", ("rows",), ("preset", "omitted")):
        if "preset" in th:
            v.enum(th, "preset", "threats", tuple(THREAT_PRESETS))
        ids = THREAT_PRESETS.get(th.get("preset"), ()) if isinstance(th.get("preset"), str) else ()
        rows = v.rows(th, "rows", "threats", 1, 24)
        out["threats"] = v.ids(rows, "threat")
        used = {}
        for r, rw in rows:
            if not v.obj(r, rw, ("id", "threat", "cells"), ("preset",)):
                continue
            v.text(r, "threat", rw, 120)
            if "preset" in r:
                if "preset" not in th:
                    v.err(rw, "'preset' names a row of the checklist: give the threats their 'preset'")
                elif not (isinstance(r["preset"], str) and r["preset"] in ids):
                    v.err(rw, f"'preset' is a row of the checklist '{safe(th.get('preset'), 40)}': {', '.join(ids)}")
                elif r["preset"] in used:
                    v.err(rw, f"the checklist row '{r['preset']}' is covered twice")
                else:
                    used[r["preset"]] = r
            if v.obj(r.get("cells"), rw + ".cells", (), tuple(variants)):
                for k in variants:
                    if k not in r["cells"]:
                        v.err(rw + ".cells", f"no verdict for the variant '{safe(k, 40)}': every variant is judged on every threat")
                for k, c in r["cells"].items():
                    check_cell(c, v, f"{rw}.cells.{safe(k, 40)}")
        for o, ow in v.rows(th, "omitted", "threats", 1, 14):
            if v.obj(o, ow, ("preset", "reason")):
                v.text(o, "reason", ow, 200)
                if not (isinstance(o.get("preset"), str) and o["preset"] in ids):
                    v.err(ow, f"'preset' is a row of the checklist: {', '.join(ids) or 'give the threats their preset first'}")
                elif o["preset"] in used:
                    v.err(ow, f"the checklist row '{o['preset']}' is both covered and omitted")
                else:
                    used[o["preset"]] = o
        for k in ids:
            if k not in used:
                v.err("threats", f"the checklist row '{k}' of '{th['preset']}' is neither a threat of the table nor omitted with its reason: a threat model is complete against its checklist")
    if "assumptions" in d and isinstance(st, dict):
        for c, cw in v.rows(st, "changes", "assumptions", 1, 60):
            check_change(c, v, cw, variants, out, d)
        for o, ow in v.rows(st, "open_items", "assumptions", 1, 8):
            if v.obj(o, ow, ("text",), ("variant", "owner")):
                v.text(o, "text", ow, 200)
                v.text(o, "owner", ow, 60)
                if "variant" in o:
                    v.ref(o, "variant", ow, variants, "variant")
    for c, cw in v.rows(d, "claims", "data", 1, 16):
        if v.obj(c, cw, ("id", "text", "tab", "assert"), ("under",)):
            v.text(c, "text", cw, 200)
            v.ref(c, "tab", cw, {t: 1 for t in tabs}, "tab")
            if "under" in c:
                v.ref(c, "under", cw, {s: 1 for s in out["states"]}, "state of the assumption switch")
            check_assert(c.get("assert"), v, cw + ".assert", variants, flows, out)
    v.ids(v.rows(d, "claims", "data", 1, 16), "claim")
    for c, cw in v.rows(d, "thirty", "data", 3, 4):
        if v.obj(c, cw, ("flow", "title", "figure"), ("line", "shown") if export else ("line",)):
            v.text(c, "title", cw, 40)
            v.text(c, "line", cw, 120)
            v.ref(c, "flow", cw, flows, "walkthrough")
            check_metric(c.get("figure"), v, cw + ".figure", flows, out, variant_only=True)
    if "budget" in d and v.obj(d["budget"], "budget", (), tuple(tabs)):
        for k in d["budget"]:
            v.num(d["budget"], k, "budget", 20, 2000, whole=True)
    for r, rw in v.rows(d, "repeats", "data", 1, 8):
        if v.obj(r, rw, ("text", "why")):
            v.text(r, "text", rw, 300)
            v.text(r, "why", rw, 200)
    return out


def check_cell(c, v: V, w: str) -> None:
    if v.obj(c, w, ("verdict", "reason"), ("stops",)):
        v.enum(c, "verdict", w, THREAT_VERDICTS)
        v.text(c, "reason", w, 200)
        v.text(c, "stops", w, 160)
        if c.get("verdict") in ("holds", "partial") and "stops" not in c:
            v.err(w, "a defence that holds, in full or in part, says where it stops ('stops')")


def check_change(c, v: V, w: str, variants: dict, out: dict, d: dict) -> None:
    """One thing the second state of the switch changes: a verdict, a count, or a fact. 'Built today' is never one."""
    if not isinstance(c, dict):
        v.err(w, "must be an object")
        return
    if "threat" in c:
        if v.obj(c, w, ("threat", "variant", "verdict", "reason"), ("stops",)):
            v.ref(c, "threat", w, out["threats"], "threat")
            v.ref(c, "variant", w, variants, "variant")
            check_cell({k: c[k] for k in ("verdict", "reason", "stops") if k in c}, v, w)
    elif "complexity" in c:
        if v.obj(c, w, ("complexity", "subject", "count")):
            v.ref(c, "complexity", w, out["rows"], "complexity row")
            v.ref(c, "subject", w, {**variants, **out["competitors"]}, "variant or competitor")
            v.num(c, "count", w, 0, 99, whole=True)
    elif "fact" in c:
        if v.obj(c, w, ("fact", "value"), ("weighs",)) and v.obj(c["fact"], w + ".fact", ("variant", "kind"), ("label",)):
            f = c["fact"]
            v.text(c, "value", w, 200)
            v.enum(c, "weighs", w, WEIGHS)
            if f.get("kind") == "built today":
                v.err(w, "the row 'built today' is never changed by an assumption: what exists stays on the page as it was read")
            var = variants.get(f.get("variant")) if isinstance(f.get("variant"), str) else None
            if var is None:
                v.err(w + ".fact", f"'variant': there is no variant called {safe(f.get('variant'), 40)}")
            elif not any(isinstance(r, dict) and r.get("kind") == f.get("kind") and r.get("label") == f.get("label") for r in facts_of(d, f["variant"])):
                v.err(w + ".fact", "names a fact the variant does not state: the switch changes what is there, it adds nothing")
    else:
        v.err(w, "changes a verdict ('threat', 'variant', 'verdict', 'reason'), a count ('complexity', 'subject', 'count') or a fact ('fact', 'value')")


def facts_of(d: dict, vid: str) -> list:
    """The facts of one variant: in a data file inside the variant, in an export keyed by the variant's id."""
    if isinstance(d.get("facts"), dict):
        x = d["facts"].get(vid)
        return x if isinstance(x, list) else []
    for var in d.get("variants", []) if isinstance(d.get("variants"), list) else []:
        if isinstance(var, dict) and var.get("id") == vid:
            return var.get("facts") if isinstance(var.get("facts"), list) else []
    return []


def check_metric(m, v: V, w: str, flows: dict, out: dict, variant_only: bool = False) -> bool:
    """What is measured: the complexity score, one row of it, a count of a walkthrough, the threats, the facts."""
    if not isinstance(m, dict) or m.get("of") not in METRICS:
        v.err(w, f"'of' is one of: {', '.join(METRICS)}")
        return False
    k = m["of"]
    n = len(v.P)
    v.obj(m, w, ("of",) + {"score": (), "row": ("row",), "flow": ("flow", "count"), "threats": ("verdict",), "facts": ("weighs",)}[k])
    if k in ("score", "row") and not out["rows"]:
        v.err(w, "measures the complexity: the data holds no 'complexity'")
    if k == "row":
        v.ref(m, "row", w, out["rows"], "complexity row")
    elif k == "flow":
        v.ref(m, "flow", w, flows, "walkthrough")
        v.enum(m, "count", w, FLOW_COUNTS)
    elif k == "threats":
        if not out["threats"]:
            v.err(w, "measures the threats: the data holds no 'threats'")
        v.enum(m, "verdict", w, THREAT_CLASSES)
    elif k == "facts":
        v.enum(m, "weighs", w, ("for", "against"))
    return len(v.P) == n


def check_assert(a, v: V, w: str, variants: dict, flows: dict, out: dict) -> None:
    """A comparison written as data: a subject, an operator from a closed list, an object, a metric. Nothing is parsed from the sentence."""
    if not v.obj(a, w, ("subject", "op", "object", "metric")):
        return
    v.enum(a, "op", w, CLAIM_OPS)
    comp = out["competitors"]
    who = a.get("subject")
    if not (isinstance(who, dict) and len(who) == 1 and (isinstance(who.get("variant"), str) and who["variant"] in variants or isinstance(who.get("competitor"), str) and who["competitor"] in comp)):
        v.err(w, "'subject' is {\"variant\": id} or {\"competitor\": id}, and the id exists")
    o = a.get("object")
    ok = isinstance(o, dict) and (
        (set(o) == {"variant"} and o["variant"] in variants) or (set(o) == {"competitor"} and o["competitor"] in comp)
        or (o.get("every") == "other variant" and set(o) == {"every"})
        or (o.get("every") == "competitor" and set(o) <= {"every", "kind"} and (("kind" not in o and comp) or (isinstance(o.get("kind"), str) and o["kind"].strip().casefold() in out["kinds"]))))
    if not ok:
        v.err(w, "'object' is {\"variant\": id}, {\"competitor\": id}, {\"every\": \"other variant\"}, or {\"every\": \"competitor\"} with an optional 'kind' that some competitor has")
    if check_metric(a.get("metric"), v, w + ".metric", flows, out) and a["metric"]["of"] not in ("score", "row"):
        sides = [who if isinstance(who, dict) else {}, o if isinstance(o, dict) else {}]
        if any("competitor" in x or x.get("every") == "competitor" for x in sides):
            v.err(w, "a competitor is measured on the complexity only: walkthroughs, threats and facts are counted on the variants of this page")


def subject_value(x: dict, who: dict, metric: dict, state: int, counts: dict):
    """The value of a metric for one variant or one competitor, under one state of the switch. None where it does not exist."""
    thr, cxo, fxo = overlay(x, state)
    sid = who.get("variant") or who.get("competitor")
    cx = x.get("complexity") if isinstance(x.get("complexity"), dict) else {}
    k = metric.get("of")
    if k in ("score", "row"):
        rows = [r for r in cx.get("rows", []) if isinstance(r, dict)]
        def count(r):
            return cxo.get((r.get("id"), sid), (r.get("counts") or {}).get(sid, 0))
        if k == "row":
            r = next((r for r in rows if r.get("id") == metric.get("row")), None)
            return count(r) if r else None
        w = cx.get("weights") if isinstance(cx.get("weights"), dict) else {}
        return round(sum(count(r) * w.get(r.get("id"), 0) for r in rows), 2)
    if k == "flow":
        c = counts.get((sid, metric.get("flow")))
        return None if c is None else c.get(metric.get("count"))
    if k == "threats":
        cls = {"fails": ("fails",), "loses": ("fails", "partial"), "holds": ("holds",)}.get(metric.get("verdict"), ())
        rows = x.get("threats", {}).get("rows", []) if isinstance(x.get("threats"), dict) else []
        return sum(1 for r in rows if isinstance(r, dict) and verdict(r, sid, thr) in cls)
    if k == "facts":
        return sum(1 for r in facts_of(x, sid) if isinstance(r, dict) and fxo.get((sid, r.get("kind"), r.get("label")), {}).get("weighs", r.get("weighs")) == metric.get("weighs"))
    return None


def verdict(r: dict, sid: str, thr: dict):
    c = thr.get((r.get("id"), sid)) or (r.get("cells") or {}).get(sid) or {}
    return c.get("verdict") if isinstance(c, dict) else None


def overlay(x: dict, state: int):
    """What the second state of the switch changes: verdicts, counts and facts, each keyed by what it changes."""
    thr, cx, fx = {}, {}, {}
    a = x.get("assumptions")
    if state == 1 and isinstance(a, dict):
        for c in a.get("changes", []) if isinstance(a.get("changes"), list) else []:
            if not isinstance(c, dict):
                continue
            if "threat" in c:
                thr[(c.get("threat"), c.get("variant"))] = c
            elif "complexity" in c:
                cx[(c.get("complexity"), c.get("subject"))] = c.get("count", 0)
            elif isinstance(c.get("fact"), dict):
                f = c["fact"]
                fx[(f.get("variant"), f.get("kind"), f.get("label"))] = c
    return thr, cx, fx


def holds(op: str, a, b) -> bool:
    return a < b if op == "below" else a <= b if op == "at most" else a == b if op == "equal to" else a >= b if op == "at least" else a > b


def objects(x: dict, a: dict, variants: list) -> list:
    o, who = a.get("object") or {}, a.get("subject") or {}
    if "variant" in o:
        return [{"variant": o["variant"]}]
    if "competitor" in o:
        return [{"competitor": o["competitor"]}]
    if o.get("every") == "other variant":
        return [{"variant": i} for i in variants if i != who.get("variant")]
    kind = o.get("kind").strip().casefold() if isinstance(o.get("kind"), str) else None
    return [{"competitor": c["id"]} for c in x.get("competitors", []) if isinstance(c, dict) and (kind is None or str(c.get("kind", "")).strip().casefold() == kind)]


def tab_sentences(tabs: list) -> list:
    """(tab, sentence) for every sentence of every tab."""
    out = []
    for t in tabs:
        for s in t["text"]:
            for p in SENTENCE.split(s.strip()):
                if p.strip():
                    out.append((t["id"], p.strip()))
    return out


def judge_words(x: dict, v: V, counts: dict) -> list:
    """What only the words of a page can show, checked on them: claims evaluated, every variant losing somewhere, budgets,
    one point said once, comparisons outside the claims, the glossary, the names of the walkthroughs. Returns lines to print."""
    report = []
    variants = [r.get("id") for r in x.get("variants", []) if isinstance(r, dict)]
    names = {r.get("id"): r.get("name", r.get("id")) for r in x.get("variants", []) if isinstance(r, dict)}
    comps = {c.get("id"): c for c in x.get("competitors", []) if isinstance(c, dict)}
    a = x.get("assumptions") if isinstance(x.get("assumptions"), dict) else None
    states = [s.get("id") for s in a.get("states", [])] if a else [None]
    # claims: every one evaluated, under every state it is shown in
    for c in x.get("claims", []) if isinstance(x.get("claims"), list) else []:
        a_ = c.get("assert") or {}
        for si, sid in enumerate(states):
            if c.get("under") not in (None, sid):
                continue
            left = subject_value(x, a_.get("subject") or {}, a_.get("metric") or {}, si, counts)
            objs = objects(x, a_, variants)
            right = [(o, subject_value(x, o, a_.get("metric") or {}, si, counts)) for o in objs]
            where = f"claim '{safe(c.get('id'), 40)}'" + (f" under '{safe(sid, 40)}'" if sid else "")
            if not objs:
                v.err(where, "compares with nothing: the object names no variant or competitor")
            elif left is None or any(r is None for _, r in right):
                v.err(where, "cannot be evaluated: a walkthrough it measures is not applicable on one side")
            else:
                bad = [(o, r) for o, r in right if not holds(a_.get("op"), left, r)]
                if bad:
                    o, r = bad[0]
                    v.err(where, f"is false: {left:g} is not {a_.get('op')} {r:g} ({safe(o.get('variant') or o.get('competitor'), 40)}). The sentence goes, or the data changes; the build is refused")
                else:
                    report.append(f"claim    {safe(c.get('id'), 40)}{' (' + safe(sid, 40) + ')' if sid else ''}: holds, {left:g} {a_.get('op')} {', '.join(f'{r:g}' for _, r in right)}")
    # threats: every variant loses at least one row, in every state
    th = x.get("threats") if isinstance(x.get("threats"), dict) else None
    if th:
        rows = [r for r in th.get("rows", []) if isinstance(r, dict)]
        for si, sid in enumerate(states):
            thr = overlay(x, si)[0]
            for vid in variants:
                lost = sum(1 for r in rows if verdict(r, vid, thr) in ("fails", "partial"))
                if not lost:
                    v.err("threats", f"the variant '{safe(vid, 40)}' holds on every row{' under ' + repr(sid) if sid else ''}: every way loses somewhere, and a table that says otherwise is missing a threat")
                report.append(f"threats  {safe(vid, 40)}{' (' + safe(sid, 40) + ')' if sid else ''}: loses {lost} of {len(rows)}")
    # the walkthroughs are named by the point in the lifecycle
    for f in x.get("flows", []) if isinstance(x.get("flows"), list) else []:
        t = words(f.get("title", ""))
        if t and t[0] in GENERIC_VERBS:
            v.err(f"walkthrough '{safe(f.get('id'), 40)}'", f"the title '{safe(f.get('title'), 40)}' starts with '{t[0]}': name the point in the lifecycle ('First launch', 'Add a second wallet'), not a generic verb")
    tabs = [t for t in x.get("tabs", []) if isinstance(t, dict)]
    claims_on = {}
    for c in x.get("claims", []) if isinstance(x.get("claims"), list) else []:
        claims_on.setdefault(c.get("tab"), []).append(c.get("text", ""))
    budget = x.get("budget") if isinstance(x.get("budget"), dict) else {}
    line = []
    for t in tabs:
        n = sum(len(words(s)) for s in t["text"] + claims_on.get(t["id"], []))
        cap = budget.get(t["id"], BUDGET.get(t["id"], OTHER_BUDGET))
        line.append(f"{t['id']} {n}/{cap}")
        if n > cap:
            v.err(f"tab '{safe(t['id'], 40)}'", f"holds {n} words, over its budget of {cap}: cut, or move the detail behind a click. A budget is raised in 'budget' only with a reason")
    report.append("words    " + ", ".join(line))
    # one point, said once
    allowed = {" ".join(words(r.get("text", ""))) for r in x.get("repeats", []) if isinstance(r, dict)}
    sents = [(tid, s, set(words(s)), " ".join(words(s))) for tid, s in tab_sentences(tabs)]
    sents = [z for z in sents if len(z[2]) >= SAY_MIN and z[3] not in allowed]
    twice = 0
    for i in range(len(sents)):
        for j in range(i + 1, len(sents)):
            a1, b1 = sents[i], sents[j]
            if a1[0] != b1[0] and len(a1[2] & b1[2]) / len(a1[2] | b1[2]) >= SIMILAR:
                twice += 1
                if twice <= 6:
                    v.err(f"tabs '{safe(a1[0], 40)}' and '{safe(b1[0], 40)}'", f"say the same point twice: '{safe(a1[1], 90)}'. Say it once; an intended repeat is listed in 'repeats'")
    report.append(f"said twice across tabs: {twice}")
    # comparisons outside the claims
    who = [n for n in names.values() if isinstance(n, str)] + [c.get("name") for c in comps.values() if isinstance(c.get("name"), str)] + [c.get("kind") for c in comps.values() if isinstance(c.get("kind"), str)]
    pats = [re.compile(r"(?<![^\W_])" + re.escape(n.strip()) + r"(?![^\W_])", re.I) for n in who if n.strip()]
    for tid, s in tab_sentences(tabs):
        if COMPARE_WORDS.search(s) and any(p.search(s) for p in pats):
            v.err(f"tab '{safe(tid, 40)}'", f"compares in prose: '{safe(s, 90)}'. A sentence that compares scores or counts is a claim with its assertion, which the engine evaluates")
    # the glossary: the terms watched are defined before they are used
    terms = {g.get("term", "").strip().casefold() for g in x.get("glossary", []) if isinstance(g, dict)}
    for wt in x.get("watch", []) if isinstance(x.get("watch"), list) else []:
        k = wt.strip().casefold()
        p = re.compile(r"(?<![^\W_])" + re.escape(k) + r"s?(?![^\W_])", re.I)
        used = [t["id"] for t in tabs if any(p.search(s) for s in t["text"] + claims_on.get(t["id"], []))]
        if used and k not in terms:
            v.err("glossary", f"the term '{safe(wt, 40)}' is used on {', '.join(used)} and the glossary does not define it")
    report.append(f"glossary: {len(terms)} terms | watched terms used without a definition: {sum(1 for e in v.P if e.startswith('glossary: the term'))}")
    return report


# The tabs of a prototype and the words of the data each one shows. Labels of the engine are not counted.
def proto_tabs(d: dict) -> list:
    b = d.get("brief") if isinstance(d.get("brief"), dict) else {}
    vs = [x for x in d.get("variants", []) if isinstance(x, dict)]
    multi = len(vs) > 1

    def ss(*xs):
        return [x for x in xs if isinstance(x, str) and x.strip()]
    brief = ss(b.get("headline"), *(b.get("context") or []))
    brief += [s.get("caption") for s in b.get("screens", []) if isinstance(s, dict) and isinstance(s.get("caption"), str)]
    for c in d.get("thirty", []) if isinstance(d.get("thirty"), list) else []:
        if isinstance(c, dict):
            brief += ss(c.get("title"), c.get("line"))
    for var in vs:
        brief += ss(var.get("name"), var.get("line"))
    j = d.get("judge") if isinstance(d.get("judge"), dict) else {}
    brief += ss(j.get("this"), j.get("not_this"))
    if isinstance(j.get("assumes"), dict):
        brief += ss(*(j["assumes"].get(k) for k in ("decision", "owner", "held_in")))
    if isinstance(j.get("if_it_changes"), dict):
        brief += ss(*(j["if_it_changes"].get("changes") or []), *(j["if_it_changes"].get("stays") or []))
    proto = [f.get("title") for f in d.get("flows", []) if isinstance(f, dict) and isinstance(f.get("title"), str)]
    for var in vs:
        proto += ss(var.get("status_note"))
        for r in var.get("facts", []) if isinstance(var.get("facts"), list) else []:
            if isinstance(r, dict):
                proto += ss(r.get("label"), r.get("value") if isinstance(r.get("value"), str) else None, r.get("note"))
        for n in var.get("not_applicable", []) if isinstance(var.get("not_applicable"), list) else []:
            if isinstance(n, dict):
                proto += ss(n.get("reason"))
    a = d.get("assumptions") if isinstance(d.get("assumptions"), dict) else {}
    proto += [o.get("text") for o in a.get("open_items", []) if isinstance(o, dict) and isinstance(o.get("text"), str)]
    tabs = [{"id": "brief", "title": "Brief", "text": brief}, {"id": "prototype", "title": "Prototype" if multi else (vs[0].get("name", "") if vs else ""), "text": proto}]
    cx = d.get("complexity") if isinstance(d.get("complexity"), dict) else None
    if cx:
        t = ss(cx.get("note")) + [r.get("label") for r in cx.get("rows", []) if isinstance(r, dict) and isinstance(r.get("label"), str)]
        for c in d.get("competitors", []) if isinstance(d.get("competitors"), list) else []:
            if isinstance(c, dict):
                t += ss(c.get("name"), c.get("kind"))
        tabs.append({"id": "complexity", "title": "Complexity", "text": t})
    th = d.get("threats") if isinstance(d.get("threats"), dict) else None
    if th:
        t = [r.get("threat") for r in th.get("rows", []) if isinstance(r, dict) and isinstance(r.get("threat"), str)]
        t += [o.get("reason") for o in th.get("omitted", []) if isinstance(o, dict) and isinstance(o.get("reason"), str)]
        tabs.append({"id": "threats", "title": "Threats", "text": t})
    if d.get("trail"):
        t = []
        for e in d["trail"] if isinstance(d["trail"], list) else []:
            if isinstance(e, dict):
                t += ss(e.get("tried"), e.get("why"))
        tabs.append({"id": "trail", "title": "How we got here", "text": t})
    q = d.get("decision") if isinstance(d.get("decision"), dict) else None
    if q:
        t = ss(q.get("ask"), q.get("of"), q.get("by"), q.get("default"))
        for o in q.get("options", []) if isinstance(q.get("options"), list) else []:
            if isinstance(o, dict):
                t += ss(o.get("label"), o.get("text"))
        tabs.append({"id": "decision", "title": "Decision", "text": t})
    return tabs


SOURCE_SKIP = ("assets", "theme", "feature", "labels")


def numbered_sources(d) -> list:
    """Every source the data names, numbered in the order the page numbers them: a walk of the data, once each."""
    out, seen = [], set()

    def walk(x, key=""):
        if isinstance(x, dict):
            if isinstance(x.get("source"), str):
                k = (x["source"], x.get("checked") if isinstance(x.get("checked"), str) else "")
                if k not in seen:
                    seen.add(k)
                    out.append({"n": len(out) + 1, "source": k[0], **({"checked": k[1]} if k[1] else {})})
            for k2, y in x.items():
                if k2 not in SOURCE_SKIP:
                    walk(y, k2)
        elif isinstance(x, list):
            for y in x:
                walk(y, key)
    walk(d)
    return out


def counts_of(v: V) -> dict:
    """What the validator counted by playing every walkthrough, keyed (variant, walkthrough)."""
    return {(vid, fid): {"user actions": c["actions"], "screens": c["screens"], "things typed": c["typed"]} for vid, cs, never in v.counts for fid, c in cs.items()}


def export_of(d: dict, v: V) -> dict:
    """The export of a prototype built here: what --check-export reads from a page built by hand, made from the data."""
    vs = [x for x in d.get("variants", []) if isinstance(x, dict)]
    counts = counts_of(v)
    flows = []
    for f in d.get("flows", []) if isinstance(d.get("flows"), list) else []:
        if isinstance(f, dict):
            na = {var.get("id"): n.get("reason") for var in vs for n in var.get("not_applicable", []) if isinstance(n, dict) and n.get("flow") == f.get("id")}
            flows.append({"id": f.get("id"), "title": f.get("title"), "counts": {var.get("id"): counts[(var.get("id"), f.get("id"))] for var in vs if (var.get("id"), f.get("id")) in counts},
                          **({"not_applicable": na} if na else {})})
    x = {"export": EXPORT, "mode": "prototype", "product": d.get("product"), "variants": [{k: var.get(k) for k in ("id", "name", "status")} for var in vs],
         "flows": flows, "facts": {var.get("id"): var.get("facts", []) for var in vs}, "sources": numbered_sources(d), "tabs": proto_tabs(d)}
    for k in ("judge", "competitors", "complexity", "claims", "threats", "assumptions", "glossary", "watch", "budget", "repeats"):
        if k in d:
            x[k] = d[k]
    if "thirty" in d:
        x["thirty"] = [dict(c, shown=card_values(d, c, counts)) for c in d["thirty"] if isinstance(c, dict)]
    return x


def card_values(x: dict, c: dict, counts: dict, state: int = 0) -> dict:
    """The headline of a card of the first tab, per variant: computed, never typed."""
    out = {}
    for var in x.get("variants", []):
        if isinstance(var, dict):
            val = subject_value(x, {"variant": var.get("id")}, c.get("figure") or {}, state, counts)
            out[var.get("id")] = val
    return out


def check_export(x, v: V) -> list:
    """An export of a page built by hand: the same rules as a page built here, on what the page says it shows."""
    if not v.obj(x, "export", ("export", "mode", "variants", "flows", "tabs"), ("product", "facts", "sources", "judge", "competitors", "complexity", "claims", "threats", "assumptions",
                                                                            "thirty", "glossary", "watch", "budget", "repeats")):
        return []
    if x.get("export") != EXPORT:
        v.err("export", f"'export' is {EXPORT}: the format this engine reads")
    v.enum(x, "mode", "export", MODES)
    vrows = v.rows(x, "variants", "export", 1, 4)
    variants = v.ids(vrows, "variant")
    for r, rw in vrows:
        if v.obj(r, rw, ("id", "name", "status")):
            v.text(r, "name", rw, 60)
            v.enum(r, "status", rw, STATUSES)
    frows = v.rows(x, "flows", "export", 1, 8)
    flows = v.ids(frows, "walkthrough")
    counts = {}
    for f, fw in frows:
        if not v.obj(f, fw, ("id", "title", "counts"), ("not_applicable",)):
            continue
        v.text(f, "title", fw, 40)
        na = f.get("not_applicable") if isinstance(f.get("not_applicable"), dict) else {}
        if "not_applicable" in f:
            v.obj(f["not_applicable"], fw + ".not_applicable", (), tuple(variants))
        if v.obj(f.get("counts"), fw + ".counts", (), tuple(variants)):
            for vid in variants:
                c = f["counts"].get(vid)
                if c is None and vid not in na:
                    v.err(fw, f"no counts for the variant '{safe(vid, 40)}' and not declared not applicable there: every walkthrough exists on every side, or says why not")
                elif c is not None and vid in na:
                    v.err(fw, f"'{safe(vid, 40)}' has counts and is declared not applicable: one of the two")
                elif c is not None and v.obj(c, f"{fw}.counts.{safe(vid, 40)}", FLOW_COUNTS):
                    if all(v.num(c, k, f"{fw}.counts.{safe(vid, 40)}", 0, 999, whole=True) for k in FLOW_COUNTS):
                        counts[(vid, f["id"])] = c
    trows = v.rows(x, "tabs", "export", 1, 12)
    tabs = v.ids([(t, tw) for t, tw in trows if not (isinstance(t, dict) and t.get("id") == "prototype")], "tab")
    if any(isinstance(t, dict) and t.get("id") == "prototype" for t, _ in trows):
        tabs = {"prototype": 1, **tabs}
    for t, tw in trows:
        if v.obj(t, tw, ("id", "title", "text")):
            v.text(t, "title", tw, 60)
            if not isinstance(t.get("text"), list) or any(not isinstance(s, str) or len(s) > 4000 for s in t["text"]) or len(t.get("text", [])) > 400:
                v.err(tw, "'text' is the list of what the tab shows, as texts: at most 400, each at most 4000 characters")
                t["text"] = []
    multi = len(variants) > 1
    tables = []
    for vid in variants:
        rows = facts_of(x, vid)
        if not rows and multi:
            v.err("export.facts", f"no facts for the variant '{safe(vid, 40)}': every variant of a comparison carries its facts")
            continue
        if rows:
            t = check_facts({"facts": rows}, f"export.facts.{safe(vid, 40)}", v)
            tables.append((vid, t))
            if multi and ("built today", None) not in t:
                v.err(f"export.facts.{safe(vid, 40)}", "no row 'built today': what exists of this way today is never left out of a comparison")
    if isinstance(x.get("facts"), dict):
        stray = [k for k in x["facts"] if k not in variants]
        if stray:
            v.err("export.facts", f"facts for a variant the export does not list: {', '.join(safe(k, 40) for k in stray)}")
    j = x.get("judge")
    if multi and not isinstance(j, dict):
        v.err("export", "two or more variants are compared and 'judge' is missing: a comparison says what to judge and what not to judge")
    elif isinstance(j, dict):
        v.obj(j, "export.judge", ("this", "not_this"), ("assumes", "if_it_changes"))
    nobody_wins(tables, j, v)
    srcs = v.rows(x, "sources", "export", 0, 99)
    known = set()
    for s, sw in srcs:
        if v.obj(s, sw, ("n", "source"), ("checked",)):
            v.num(s, "n", sw, 1, 99, whole=True)
            v.text(s, "source", sw, M)
            known.add(s.get("source"))
    if [s.get("n") for s, _ in srcs if isinstance(s, dict)] != list(range(1, len(srcs) + 1)):
        v.err("export.sources", "the sources are numbered 1, 2, 3 in order, once each: one numbered list")
    for vid, t in tables:
        for r in t.values():
            if isinstance(r.get("source"), str) and r["source"] not in known:
                v.err(f"export.facts.{safe(vid, 40)}", f"the source '{safe(r['source'], 60)}' is not in the numbered list of sources")
    n = len(v.P)
    check_words(x, v, variants, flows, tuple(tabs), export=True)
    for c in x.get("thirty", []) if isinstance(x.get("thirty"), list) else []:
        if isinstance(c, dict) and "shown" in c:
            want = card_values(x, c, counts)
            got = c["shown"] if isinstance(c["shown"], dict) else {}
            if any(got.get(k) != want[k] for k in want):
                v.err(f"card '{safe(c.get('title'), 40)}'", f"shows {safe(got, 80)}, and the figures computed from the export are {want}: a headline is computed, never typed")
    if len(v.P) > n:
        return []
    x["tabs"] = [t for t, _ in trows if isinstance(t, dict) and isinstance(t.get("text"), list)]
    return judge_words(x, v, counts)


def nobody_wins(tables: list, j, v: V) -> None:
    """A comparison where one variant is never beaten on a weighed row and beats another is refused, unless a row was decided elsewhere."""
    marked = [r for _, t in tables for r in t.values() if r.get("decided_elsewhere") is True]
    if marked and not (isinstance(j, dict) and "assumes" in j):
        v.err("judge", "a fact is marked 'decided_elsewhere': 'judge.assumes' names that decision, its owner and the document that holds it")
    rank = {"for": 3, "neutral": 2, "against": 1}
    keys = [k for k in {k for _, t in tables for k in t} if sum(k in t for _, t in tables) >= 2
            and all(t[k].get("weighs") in rank and t[k].get("decided_elsewhere") is not True for _, t in tables if k in t)]
    if len(tables) >= 2 and not marked:
        if not keys:
            v.err("variants", "no fact is stated and weighed on two sides: a comparison holds at least one row that two variants share")
        for i, t in tables:
            beaten = any(rank[o[k]["weighs"]] > rank[t[k]["weighs"]] for k in keys if k in t for oi, o in tables if oi != i and k in o)
            beats = any(rank[o[k]["weighs"]] < rank[t[k]["weighs"]] for k in keys if k in t for oi, o in tables if oi != i and k in o)
            if beats and not beaten:
                v.err("variants", f"the variant '{safe(i, 40)}' is better or equal on every row of the facts: keep the rows where another way is stronger, or mark the row that was "
                                  "'decided_elsewhere'. A table with no weakness is not believed")


# ---------------------------------------------------------------- a theme file, and the lint of the page's own code

CSS_MAX = 100_000
PROTECTED = ("stp", "st", "tag", "fixed", "pv", "bt", "bmark", "sref", "srcl", "tv", "oi", "asm", "cnt", "na", "stamp", "pi-mk", "lt", "ec")   # what says what is real is styled by the engine only
CSS_BANNED = (("@import", "imports another file"), ("@font-face", "loads a font, which the page's policy blocks"), ("@namespace", "is not a theme"), ("expression(", "evaluates"),
              ("javascript:", "is an address that runs"), ("behavior", "binds code"), ("-moz-binding", "binds code"), ("</", "could close the style element"), ("<!--", "is markup"),
              ("-->", "is markup"), ("\\", "is an escape, which could hide any of these"), ("!important", "overrides the engine, which keeps what says what is real visible"))
GUARD = (".stp,.st,.tag.q,.fixed,.pv.fix,.bt,.sref,.tv,.oi,.asm{visibility:visible!important;opacity:1!important;clip-path:none!important;filter:none!important;"
         "mask:none!important;transform:none!important;letter-spacing:normal!important}")


def css_blocks(css: str) -> list:
    """(context, selectors, declarations) for every rule; the prelude of @media or @supports is the context of what it holds."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []

    def parse(s, ctx):
        j = 0
        while j < len(s):
            k = s.find("{", j)
            if k < 0:
                break
            head, depth, m = s[j:k].strip(), 1, k + 1
            while m < len(s) and depth:
                depth += {"{": 1, "}": -1}.get(s[m], 0)
                m += 1
            body = s[k + 1:m - 1]
            if head.startswith("@"):
                if re.match(r"@(media|supports)\b", head):
                    parse(body, head)
                else:
                    out.append((head, [head], []))
            else:
                decls = [(p.split(":", 1)[0].strip().lower(), p.split(":", 1)[1].strip().lower()) for p in body.split(";") if ":" in p]
                out.append((ctx, [x.strip() for x in head.split(",") if x.strip()], decls))
            j = m
    parse(css, "")
    return out


def class_meanings(blocks: list) -> dict:
    """A class whose own rules, outside any media query, lay it out inline in one context and as a block in another: one name, two meanings."""
    seen: dict = {}
    for ctx, sels, decls in blocks:
        disp = [x for p, x in decls if p == "display"]
        if ctx or not disp:
            continue
        x = disp[-1]
        fam = "inline" if x.startswith("inline") else None if x in ("none", "contents") or x.startswith(("var", "revert", "inherit", "initial", "unset")) else "block"
        if fam is None:
            continue
        for s in sels:
            subj = re.split(r"\s*[>+~]\s*|\s+", re.sub(r"\([^)]*\)|\[[^\]]*\]", lambda m: m.group(0).replace(" ", ""), s.strip()))[-1]
            if re.search(r"[:\[]", subj):                  # a state of the element, not what it is
                continue
            for c in re.findall(r"\.([A-Za-z0-9_-]+)", subj):
                seen.setdefault(c, set()).add((fam, s))
    return {k: sorted(x) for k, x in seen.items() if len({f for f, _ in x}) > 1}


def check_css(css: str) -> list:
    """A theme file, inlined after the engine's styles. It may restyle; it may not load anything, run anything, hide what
    says what is real, or give a class of the engine a second meaning."""
    P = []
    if len(css.encode("utf-8")) > CSS_MAX:
        return [f"--css: {len(css.encode('utf-8')) // 1000} KB is over the cap of {CSS_MAX // 1000} KB for a theme"]
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Zl", "Zp") and ch not in "\n\r\t" for ch in css):
        P.append("--css: holds a control or invisible character")
    low = re.sub(r"/\*.*?\*/", "", css, flags=re.S).lower()
    if "/*" in low or "*/" in low:
        P.append("--css: a comment that does not close")
    for word, why in CSS_BANNED:
        if word in low:
            P.append(f"--css: '{word}' {why}: refused")
    for m in re.finditer(r"url\(\s*([^)]*)\)", low):
        u = m.group(1).strip().strip("'\"")
        if not re.fullmatch(r"data:image/(png|jpeg|webp);base64,[a-z0-9+/]+=*", u):
            P.append(f"--css: url({safe(u, 40)}) is not an image embedded as data (png, jpeg or webp): the page loads nothing")
    if re.search(r"url\s+\(|\burl\b(?!\()", low) and "url(" not in low:
        P.append("--css: 'url' written in a way the check cannot read")
    for ctx, sels, decls in css_blocks(css):
        if ctx.startswith("@") and not re.match(r"@(media|supports)\b", ctx) and not ctx.startswith("@keyframes"):
            P.append(f"--css: the at-rule {safe(ctx.split()[0], 30)} is not part of a theme")
        for s in sels:
            hit = [c for c in re.findall(r"\.([A-Za-z0-9_-]+)", s) if c in PROTECTED or c.startswith(("st-", "tv-", "stp"))]
            if hit:
                P.append(f"--css: the selector '{safe(s, 60)}' styles '.{hit[0]}', which says what is real: the engine styles it, a theme does not")
        for p, x in decls:
            if p == "content" or p.startswith("mask") or p in ("clip", "clip-path", "visibility"):
                P.append(f"--css: the property '{safe(p, 30)}' can add or hide words: refused")
            elif p == "display" and x.startswith("none"):
                P.append("--css: 'display: none' hides what the engine shows: refused")
            elif p == "opacity" and re.fullmatch(r"0*\.?[0-5]\d*%?|0", x.replace(" ", "")):
                P.append("--css: an opacity this low hides what the engine shows: refused")
            elif p == "font-size" and re.fullmatch(r"0[a-z%]*", x):
                P.append("--css: a font size of zero hides words: refused")
            elif p == "color" and "transparent" in x:
                P.append("--css: transparent text hides words: refused")
            elif re.search(r"scale[xy]?\(\s*0*\.?0*\s*[,)]", x) or any(abs(float(n)) >= 2000 or float(n) <= -500 for n in re.findall(r"(-?\d+(?:\.\d+)?)px", x)):
                P.append(f"--css: '{safe(p, 30)}: {safe(x, 40)}' moves or shrinks something out of sight: refused")
            elif p == "font-size" and any(float(n) < 6 for n in re.findall(r"(\d+(?:\.\d+)?)px", x)):
                P.append("--css: a font size under 6 px hides words: refused")
    engine = PAGE[PAGE.index("<style>") + 7:PAGE.index("</style>")]
    mine = {k for k in class_meanings(css_blocks(engine))}
    for k, uses in class_meanings(css_blocks(engine + "\n" + css)).items():
        if k not in mine:
            P.append(f"--css: the class '.{safe(k, 40)}' is laid out inline in one place and as a block in another ({safe('; '.join(s for _, s in uses[:2]), 120)}): one class, one meaning")
    return P


def js_top(js: str) -> tuple:
    """The names declared at depth one of the page's own scope (function declarations, var declarators), and whether the
    script is one function that wraps everything."""
    s, names, probs = js.strip(), [], []
    if not (s.startswith("(function(){") and s.endswith("})();")):
        probs.append("the page script is not one function that wraps everything: (function(){ ... })();")
    i, n, curly, paren, prev, word, mode, at = 0, len(s), 0, 0, "(", "", None, None
    idc = re.compile(r"[A-Za-z0-9_$]")
    while i < n:
        c = s[i]
        if c in "\"'`":
            q, i = c, i + 1
            while i < n and s[i] != q:
                i += 2 if s[i] == "\\" else 1
            i, prev, word = i + 1, q, ""
            continue
        if s.startswith("//", i):
            i = s.find("\n", i)
            i = n if i < 0 else i
            continue
        if s.startswith("/*", i):
            i = s.find("*/", i + 2)
            i = n if i < 0 else i + 2
            continue
        if c == "/" and (prev in "(,=:[!&|?{};+-*%<>~^" or word in ("return", "typeof", "case", "in", "of", "void")):
            i, cls = i + 1, False
            while i < n and (s[i] != "/" or cls):
                if s[i] == "\\":
                    i += 1
                elif s[i] == "[":
                    cls = True
                elif s[i] == "]":
                    cls = False
                i += 1
            i += 1
            while i < n and s[i].isalpha():
                i += 1
            prev, word = "/", ""
            continue
        if idc.match(c):
            j = i
            while j < n and idc.match(s[j]):
                j += 1
            w, top = s[i:j], curly == 1 and paren == 1
            if top and mode == "name":
                names.append(w)
                mode = "init"
            elif top and w == "var" and mode is None:
                mode, at = "name", (curly, paren)
            elif top and w == "function" and mode is None:
                m = re.match(r"function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\(", s[i:])
                if m:
                    names.append(m.group(1))
            word, prev, i = w, w[-1], j
            continue
        curly += {"{": 1, "}": -1}.get(c, 0)
        paren += {"(": 1, "[": 1, ")": -1, "]": -1}.get(c, 0)
        if c == "," and mode == "init" and (curly, paren) == at:
            mode = "name"
        elif c == ";" and mode is not None and (curly, paren) == at:
            mode = None
        if not c.isspace():
            prev, word = c, ""
        i += 1
    return names, sorted({x for x in names if names.count(x) > 1}), probs


def lint_page(css: str = "") -> list:
    """The page's own code: every name at the top of its one scope declared once, one class one meaning, and a theme file within its rules."""
    js = PAGE[PAGE.index("<script>\n(function") + 9:PAGE.index("</script>\n</body>")]
    names, dup, probs = js_top(js)
    P = [f"page script: {p}" for p in probs] + [f"page script: the name '{x}' is declared twice at the top of the page's scope" for x in dup]
    engine = PAGE[PAGE.index("<style>") + 7:PAGE.index("</style>")]
    P += [f"page styles: the class '.{k}' is laid out inline in one place and as a block in another: one class, one meaning" for k in class_meanings(css_blocks(engine))]
    if css:
        P += check_css(css)
    return P


def validate(d) -> list[str]:
    return read(d).P


def read(d) -> V:
    """Validate a data file. Returns the reader: its problems, and for a prototype what each walkthrough counts."""
    v = V()
    if not isinstance(d, dict):
        v.err("data", "must be an object")
        return v
    scan(d, v)
    if d.get("mode") == "film":
        v.err("data", "'mode' is film: a film is checked and rendered by scripts/render_film.py (--outline, --check-only), on this engine's reader, features and stamps")
        return v
    if d.get("mode") not in MODES:
        v.err("data", "'mode' is demonstration, direction, clip or prototype")
        return v
    if v.obj(d.get("product"), "product", ("name",), ("line",)):
        v.text(d["product"], "name", "product", 60)
        v.text(d["product"], "line", "product", 140)
    if not (isinstance(d.get("generated"), str) and DAY.fullmatch(d["generated"])):
        v.err("data", "'generated' is the day the page was written: YYYY-MM-DD")
    if not v.enum(d, "audience", "data", AUDIENCES) and "audience" not in d:
        v.err("data", f"'audience' is required: who watches ({', '.join(AUDIENCES)})")
    if "lang" in d and not (isinstance(d["lang"], str) and LANG.fullmatch(d["lang"])):
        v.err("data", "'lang' is a language code such as en or it")
    if "labels" in d:
        lb = d["labels"]
        mine = sorted(safe(k, 40) for k in lb if k in OWN_WORDS) if isinstance(lb, dict) else []
        if mine:
            v.err("labels", f"cannot translate a word that says what is real ({', '.join(mine)}): a status, a basis, a stamp and the rendering tag are the engine's, "
                            "taken from its own table for the page's 'lang' and never softened by the data")
        if not isinstance(lb, dict) or any(k not in LABEL_KEYS + OWN_WORDS or not isinstance(x, str) or not x.strip() or len(x) > 90 for k, x in lb.items()):
            v.err("labels", "maps a fixed word of the page to its translation, at most 90 characters; the fixed words are listed in references/data-schema.md")
    if "theme" in d:
        check_theme(d["theme"], v)
    {"demonstration": check_demo, "direction": check_direction, "clip": check_clip, "prototype": check_prototype}[d["mode"]](d, v)
    return v


def image_size(b: bytes):
    """(mime, width, height) of a PNG, a JPEG or a WebP, read from its own bytes; None for anything else. A name proves nothing."""
    if b[:8] == b"\x89PNG\r\n\x1a\n" and b[12:16] == b"IHDR" and len(b) >= 24:
        return "image/png", int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                return None
            m = b[i + 1]
            if m == 0xFF:
                i += 1
            elif m == 0x01 or 0xD0 <= m <= 0xD8:
                i += 2
            elif 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                return "image/jpeg", int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            else:
                n = int.from_bytes(b[i + 2:i + 4], "big")
                if n < 2:
                    return None
                i += 2 + n
        return None
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP" and len(b) >= 30:
        c = b[12:16]
        if c == b"VP8X":
            return "image/webp", 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if c == b"VP8L" and b[20] == 0x2F:
            n = int.from_bytes(b[21:25], "little")
            return "image/webp", 1 + (n & 0x3FFF), 1 + ((n >> 14) & 0x3FFF)
        if c == b"VP8 " and b[23:26] == b"\x9d\x01\x2a":
            return "image/webp", int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    return None


def read_assets(d: dict, folder: Path) -> tuple[dict, list[str]]:
    """The images of the page, read from the assets folder and turned into data URIs by this script. Each file is opened
    without following a link, must sit in the folder itself, stay under the size cap, and be a PNG, a JPEG or a WebP by its
    own bytes: an SVG, a page or anything else is refused whatever its name."""
    out, P, total = {}, [], 0
    rows = [a for a in d.get("assets", []) if isinstance(a, dict)] if isinstance(d.get("assets"), list) else []
    if not rows:
        return out, P
    if folder.is_symlink() or not folder.is_dir():
        return out, [f"assets: the assets folder is missing, is not a folder, or is a symbolic link: {safe(folder)}"]
    root = folder.resolve()
    for a in rows:
        name, i = a.get("file"), a.get("id")
        if not (isinstance(name, str) and ASSET_FILE.fullmatch(name) and ".." not in name and isinstance(i, str) and ID.fullmatch(i) and i not in RESERVED):
            continue                                        # the validator has said so
        w, p = f"assets '{i}'", folder / name
        try:
            if p.is_symlink() or p.resolve().parent != root:
                P.append(f"{w}: the file is a symbolic link, or lies outside the assets folder: {safe(name)}")
                continue
            fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as f:
                st = os.fstat(f.fileno())
                if not (st.st_mode & 0o170000) == 0o100000:
                    P.append(f"{w}: not a regular file: {safe(name)}")
                    continue
                if st.st_size > MAX_ASSET:
                    P.append(f"{w}: {st.st_size // 1000} KB is over the cap of {MAX_ASSET // 1000} KB for one image: export it smaller")
                    continue
                b = f.read(MAX_ASSET + 1)
        except OSError as e:
            P.append(f"{w}: no such file in the assets folder, or it cannot be read: {safe(name)} ({safe(e.strerror or e)})")
            continue
        info = image_size(b)
        if info is None or not (1 <= info[1] <= MAX_SIDE and 1 <= info[2] <= MAX_SIDE):
            P.append(f"{w}: {safe(name)} is not a PNG, a JPEG or a WebP by its own bytes, or is over {MAX_SIDE} pixels on a side: an SVG or any other file is refused whatever its name")
            continue
        total += len(b)
        out[i] = {"uri": f"data:{info[0]};base64," + base64.b64encode(b).decode("ascii"), "w": info[1], "h": info[2]}
    if total > MAX_ASSETS:
        P.append(f"assets: {total // 1000} KB of images is over the cap of {MAX_ASSETS // 1000} KB for one page")
    return out, P


def stale(d: dict, register) -> list[str]:
    """The rows of a clip register that no longer match the feature as the data file now states it: a state or a release
    that changed after the render, a source that changed. It reports; it never re-renders and never rewrites the register."""
    f, out = d.get("feature", {}), []
    rows = register.get("clips") if isinstance(register, dict) else None
    now = {"state": f.get("state"), "release": f.get("release"), "sources": sorted([str(a.get("kind")), str(a.get("source")), str(a.get("captured"))] for a in d.get("assets", []))}
    theme = d.get("theme") if isinstance(d.get("theme"), dict) else {}
    if "source" in theme:
        now["sources"].append(["design tokens", str(theme["source"]), str(theme.get("checked"))])
        now["sources"].sort()
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict) or r.get("feature") != f.get("id"):
            continue
        why = []
        if r.get("state") != now["state"]:
            why.append(f"state was {safe(r.get('state'), 20)} at the render, is {now['state']} now")
        if r.get("release") != now["release"]:
            why.append(f"release was {safe(r.get('release'), 40)}, is {safe(now['release'], 40)} now")
        was = sorted([str(x.get("kind")), str(x.get("source")), str(x.get("date"))] for x in r.get("sources", []) if isinstance(x, dict)) if isinstance(r.get("sources"), list) else []
        if was != now["sources"]:
            why.append("a source it was built from changed")
        if why:
            out.append(f"stale  {safe(f.get('id'), 40)} {safe(r.get('aspect'), 8)} rendered {safe(r.get('rendered'), 12)}: {'; '.join(why)}")
    return out


def embed(obj) -> str:
    """JSON that cannot close or open a tag inside the page, whatever the data holds."""
    s = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        s = s.replace(a, b)
    return s


def render(d: dict, assets: dict | None = None, css: str = "") -> str:
    """The page for one data file. The data, the images and a theme file go in, in one pass: they are never scanned again.
    A theme file was checked by check_css; the engine's guard follows it, so that what says what is real stays visible."""
    name = d.get("product", {}).get("name", "") if isinstance(d.get("product"), dict) else ""
    title = f"{name}: {d.get('mode') if d.get('mode') in MODES else 'demonstration'}"
    lang = d.get("lang") if isinstance(d.get("lang"), str) and LANG.fullmatch(d["lang"]) else "en"
    parts = {"TITLE": re.sub(r"[<>&\"']", "", safe(title, 120)), "LANG": lang, "DATA": embed(d), "ASSETS": embed(assets or {}),
             "CSS": f"/* the theme file, after the engine's styles */\n{css}\n/* the engine's guard */\n{GUARD}\n" if css else ""}
    return re.sub(r"__(TITLE|LANG|DATA|ASSETS|CSS)__", lambda k: parts[k.group(1)], PAGE)


# ---------------------------------------------------------------- the page

PAGE = r"""<!doctype html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
/* Tokens. One neutral ramp (graphite; warm and ink for a product that asks), one accent, three semantic colours that
   mean a result. Spacing on a 4px grid. Surfaces never carry a hue. */
:root{--font:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;--display:var(--font);
--ease:cubic-bezier(0.22,1,0.36,1);--r-tag:6px;--r-ctl:8px;--r-card:12px;
--sb:#0f0f10;--bg:#141415;--card:#19191b;--raised:#232325;--canvas:#0f0f10;--txc:237,237,237;--tx:#ededed;--tx2:#a1a1a6;--tx3:#85858b;
--accent:#c6f24e;--accent-on:#141415;--accent-ink:#c6f24e;--pos:#4cc38a;--neg:#e5484d;--warn:#e0b23c;
--scrim:rgba(0,0,0,.56);--dot-a:.1;--sh:none;
--line:rgba(var(--txc),.08);--line2:rgba(var(--txc),.16);--hover:rgba(var(--txc),.05);--dot:rgba(var(--txc),var(--dot-a));--wk:rgba(var(--txc),.16);color-scheme:dark}
html[data-neutral="warm"]{--sb:#12110f;--bg:#161513;--card:#1c1a18;--raised:#262421;--canvas:#12110f;--txc:239,233,222;--tx:#efe9de;--tx2:#aaa398;--tx3:#8a847a}
html[data-neutral="ink"]{--sb:#07080d;--bg:#0b0d14;--card:#11141c;--raised:#1a1e28;--canvas:#07080d;--txc:238,240,245;--tx:#eef0f5;--tx2:#a3a9b8;--tx3:#7a8296}
html[data-theme="light"]{--sb:#fafafa;--bg:#fafafa;--card:#ffffff;--raised:#f4f4f5;--canvas:#f4f4f5;--txc:23,23,23;--tx:#171717;--tx2:#525252;--tx3:#737373;
--accent-on:#171717;--accent-ink:#4d7c0f;--pos:#16a34a;--neg:#dc2626;--warn:#a16207;--scrim:rgba(23,23,23,.28);--dot-a:.16;--sh:0 1px 2px rgba(0,0,0,.05);color-scheme:light}
html[data-theme="light"][data-neutral="warm"]{--sb:#f7f4ee;--bg:#f7f4ee;--card:#fdfbf7;--raised:#efe9df;--canvas:#efe9df;--txc:31,27,22;--tx:#1f1b16;--tx2:#5e554a;--tx3:#7b7266}
html[data-theme="light"][data-neutral="ink"]{--sb:#f5f7fa;--bg:#f5f7fa;--card:#ffffff;--raised:#eceff4;--canvas:#eceff4;--txc:17,24,39;--tx:#111827;--tx2:#4b5565;--tx3:#6b7487}

*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font:400 14px/20px var(--font);color:var(--tx);background:var(--bg);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
h1,h2,h3,p,ul,ol,dl,dd,dt,figure{margin:0}
ul,ol{padding:0;list-style:none}
button{font:inherit;color:inherit;cursor:pointer}
[hidden]{display:none!important}
:focus:not(:focus-visible){outline:none}
:focus-visible{outline:2px solid var(--accent-ink);outline-offset:2px}
.i{flex:none;width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.m{font:400 12px/16px var(--mono);color:var(--tx3)}
.ns{padding:32px;color:var(--tx2)}
.src{margin-top:12px;font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.ib{display:inline-flex;align-items:center;justify-content:center;flex:none;width:32px;height:32px;padding:0;border:1px solid var(--line);border-radius:var(--r-ctl);background:none;color:var(--tx2);transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease)}
.ib:hover{background:var(--hover);color:var(--tx);border-color:var(--line2)}
.ib:disabled{opacity:.35;cursor:default}
.ib.key{background:var(--accent);border-color:transparent;color:var(--accent-on)}
.seg{display:flex;flex:none;gap:2px;padding:2px;border:1px solid var(--line);border-radius:var(--r-ctl)}
.seg button{height:26px;padding:0 10px;border:0;border-radius:6px;background:none;color:var(--tx3);font-size:12px;line-height:16px;white-space:nowrap;transition:background-color 140ms var(--ease),color 140ms var(--ease)}
.seg button:hover{color:var(--tx)}
.seg button[aria-pressed="true"]{background:var(--raised);color:var(--tx)}

/* a result: four tones, a dot and a word. A status: six states, six marks that read without colour */
.chip{display:inline-flex;align-items:center;gap:6px;flex:none;height:20px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
.chip::before{content:"";flex:none;width:6px;height:6px;border-radius:50%;background:var(--tx3)}
.chip.t-ok::before{background:var(--pos)}
.chip.t-warn::before{background:var(--warn)}
.chip.t-stop::before{background:var(--neg)}
.chip.t-info::before{background:var(--tx)}
.chip.bare::before{display:none}
.tc-ok{color:var(--pos)}.tc-warn{color:var(--warn)}.tc-stop{color:var(--neg)}.tc-info{color:var(--tx)}.tc-dim{color:var(--tx2)}
.st{display:inline-flex;align-items:center;gap:6px;flex:none;font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
.st i{flex:none;width:8px;height:8px;border-radius:50%;border:1.5px solid var(--tx2)}
.st-live i{background:var(--pos);border-color:var(--pos)}
.st-built i{background:var(--tx2)}
.st-in-test i{background:linear-gradient(90deg,var(--tx2) 50%,transparent 50%)}
.st-simulated i{border-style:dashed}
.st-planned i{border-style:dotted;border-color:var(--tx3)}
.tag{display:inline-flex;align-items:center;height:20px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
.tag.q{font-family:var(--mono);color:var(--tx3);height:18px;padding:0 6px;font-size:11px}

/* demonstration: top bar, tabs, the switch between the target product and what is built today */
.top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:16px;min-height:56px;padding:8px 20px;background:var(--sb);border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:baseline;gap:12px;min-width:0;flex:1 1 0}
.brand b{flex:none;font-size:16px;line-height:24px;font-weight:600}
.brand span{color:var(--tx3);font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tabs{display:flex;flex:none;gap:2px}
.tab{height:32px;padding:0 12px;border:1px solid transparent;border-radius:var(--r-ctl);background:none;color:var(--tx2);font-size:13px;white-space:nowrap;transition:background-color 140ms var(--ease),color 140ms var(--ease)}
.tab:hover{color:var(--tx);background:var(--hover)}
.tab[aria-selected="true"]{background:var(--raised);border-color:var(--line);color:var(--tx)}
.tools{display:flex;align-items:center;justify-content:flex-end;gap:12px;flex:1 1 0;min-width:0}
.fixed{font-size:12px;line-height:16px;color:var(--tx3);text-align:right}
section[data-v]{display:none}
section[data-v].on{display:block}
.bt{flex:none;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:16px 32px;padding:16px 20px;border-bottom:1px solid var(--line);background:var(--card)}
.bt h2{font-size:13px;line-height:20px;font-weight:600}
.bt p{margin-top:4px;max-width:72ch;color:var(--tx2);font-size:13px}
.bt .cnt{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:12px}
.bt .cnt b{font:500 12px/16px var(--mono);color:var(--tx);margin-right:6px}
.bt ul{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 24px;align-content:start}
.bt li{display:grid;grid-template-columns:88px minmax(0,1fr);gap:8px;font-size:12px;line-height:16px;color:var(--tx2)}
.bt li b{font-weight:500;color:var(--tx)}
.bt .nv{margin-top:12px;font-size:12px;line-height:16px;color:var(--tx2)}
.bt .nv b{font-weight:500;color:var(--tx)}

/* the main screen: scenarios and brief, the stage with its player, what the operator sees */
section[data-v="main"].on{display:flex;flex-direction:column;height:calc(100vh - 57px);min-height:660px}
.demo{flex:1 1 auto;min-height:0;display:grid;grid-template-columns:296px minmax(0,1fr) 344px}
.col{min-height:0;overflow-y:auto;padding:16px}
.col-l{border-right:1px solid var(--line)}
.col-r{border-left:1px solid var(--line)}
.col-c{display:flex;flex-direction:column;min-width:0;padding:16px 20px}
.hd{margin-bottom:8px;font-size:12px;line-height:16px;color:var(--tx3)}
.sc{position:relative;display:block;width:100%;margin-top:2px;padding:8px 12px;border:1px solid transparent;border-radius:var(--r-ctl);background:none;text-align:left;transition:background-color 140ms var(--ease)}
.sc:hover{background:var(--hover)}
.sc[aria-current="true"]{background:var(--raised);border-color:var(--line)}
.sc[aria-current="true"]::before{content:"";position:absolute;left:-1px;top:10px;bottom:10px;width:2px;border-radius:1px;background:var(--accent-ink)}
.sc b{display:block;font-size:13px;line-height:20px;font-weight:500}
.sc .cx{display:block;font-size:12px;line-height:16px;color:var(--tx3)}
.sc .sl{display:flex;flex-wrap:wrap;gap:2px 8px;margin-top:6px;font-size:12px;line-height:16px;color:var(--tx3)}
.brief{margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}
.brief dt{font-size:12px;line-height:16px;color:var(--tx3)}
.brief dd{margin:2px 0 12px;font-size:13px;line-height:20px;color:var(--tx2)}
.brief dd.lim{padding-left:10px;border-left:2px solid var(--line2);color:var(--tx)}
.strip{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 20px;min-height:32px;margin-bottom:12px}
.strip h2{flex:1 1 240px;min-width:0;font-size:16px;line-height:24px;font-weight:500}
.strip .meta{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 20px}
.strip .clk{font:500 13px/20px var(--mono)}
.ro{display:flex;align-items:baseline;gap:8px;font-size:12px;line-height:20px;color:var(--tx3);white-space:nowrap}
.ro b{font:500 13px/20px var(--mono);color:var(--tx)}
.stage{position:relative;flex:1 1 auto;min-height:300px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--canvas);overflow:hidden}
.stage.k-map{background-image:radial-gradient(var(--dot) 1px,transparent 1px);background-size:16px 16px}
.sth > svg{position:absolute;inset:0;width:100%;height:100%;display:block}
.cap{display:flex;align-items:flex-start;min-height:76px;padding:12px 2px 0;font-size:14px;line-height:20px;color:var(--tx)}
.cap.idle{color:var(--tx3)}
.out{flex:1;padding:8px 12px;border:1px solid var(--line2);border-left:3px solid var(--tx2);border-radius:var(--r-ctl);background:var(--card)}
.out.t-ok{border-left-color:var(--pos)}.out.t-warn{border-left-color:var(--warn)}.out.t-stop{border-left-color:var(--neg)}
.out b{display:block;font-weight:500}
.out span{display:block;font-size:13px;color:var(--tx2)}
.player{display:flex;align-items:center;gap:8px;margin-top:8px}
.track{position:relative;flex:1;height:32px;margin:0 8px;touch-action:none;cursor:pointer}
.track::before{content:"";position:absolute;left:0;right:0;top:15px;height:2px;border-radius:1px;background:var(--line2)}
.track .fill{position:absolute;left:0;top:15px;height:2px;border-radius:1px;background:var(--tx2)}
.track .tk{position:absolute;top:8px;width:12px;height:16px;margin-left:-6px;padding:0;border:0;background:none}
.track .tk::before{content:"";position:absolute;left:5px;top:3px;width:2px;height:10px;border-radius:1px;background:var(--tx3)}
.track .tk.t-ok::before{background:var(--pos)}.track .tk.t-warn::before{background:var(--warn)}.track .tk.t-stop::before{background:var(--neg)}
.track .tk.past::before{background:var(--tx)}
.track .tk.past.t-ok::before{background:var(--pos)}.track .tk.past.t-warn::before{background:var(--warn)}.track .tk.past.t-stop::before{background:var(--neg)}
.track .tk:hover::before{top:0;height:16px}
.track .head{position:absolute;top:10px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 3px var(--canvas);pointer-events:none}
.player .tm{font:400 12px/16px var(--mono);color:var(--tx3);white-space:nowrap}
.player .spd{width:auto;min-width:44px;padding:0 8px;font:400 12px/16px var(--mono)}
.pn + .pn{margin-top:20px}
.en{display:flex;align-items:center;gap:8px;min-height:36px;padding:6px 0;border-top:1px solid var(--line)}
.en .nm{flex:1;min-width:0}
.en .nm b{display:block;font-size:13px;line-height:20px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.en .nm span{display:block;font:400 11px/16px var(--mono);color:var(--tx3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dc{padding:16px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh)}
.dc.none{color:var(--tx3);font-size:13px}
.dc.enter{animation:rise 220ms var(--ease)}
@keyframes rise{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.vd{display:inline-flex;align-items:center;height:22px;padding:0 8px;border:1px solid currentColor;border-radius:var(--r-tag);font-size:12px;line-height:16px;font-weight:500}
.dc h3{margin-top:10px;font-size:15px;line-height:20px;font-weight:500}
.dc .wy{margin-top:6px;font-size:13px;line-height:20px;color:var(--tx2)}
.dc .ev{margin-top:12px;display:grid;gap:4px}
.dc .ev li{display:flex;align-items:flex-start;gap:8px;font-size:13px;line-height:20px;color:var(--tx2)}
.dc .ev .i{margin-top:2px;width:16px;height:16px}
.dc .ev .y .i{color:var(--pos)}.dc .ev .n .i{color:var(--neg)}
.dc .ky{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px;margin-top:12px;padding-top:12px;border-top:1px solid var(--line)}
.dc .ky b{font:500 24px/28px var(--mono)}
.dc .ky span{flex:1 1 120px;font-size:12px;line-height:16px;color:var(--tx2)}
.dc .ky .tag{flex:none;color:var(--tx3)}
.dc .rc{margin-top:8px}
.lg{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 10px;width:100%;padding:6px 0;border:0;border-top:1px solid var(--line);background:none;text-align:left;font-size:12px;line-height:16px;color:var(--tx2)}
.lg:hover{color:var(--tx)}
.lg .tm{font-family:var(--mono);color:var(--tx3)}
.lg .ln{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px}
.lg.enter{animation:rise 220ms var(--ease)}
.lg0{padding:6px 0;border-top:1px solid var(--line);font-size:12px;color:var(--tx3)}

/* the map stage: zones, paths, sites, actors that move, notes that appear */
.mz{fill:rgba(var(--txc),.03);stroke:var(--line2);stroke-width:1}
.mz.s-watch{stroke:var(--tx2);stroke-dasharray:4 3}
.mz.s-alert{stroke:var(--neg);fill:rgba(229,72,77,.08)}
.mz.s-ok{stroke:var(--pos)}
.mzl{fill:var(--tx3);font:400 11px var(--font)}
.mp{fill:none;stroke:var(--line2);stroke-width:1.5;stroke-linejoin:round;stroke-linecap:round}
.ms{fill:var(--canvas);stroke:var(--tx3);stroke-width:1.25}
.msl,.mal{font:400 11px var(--mono);paint-order:stroke;stroke:var(--canvas);stroke-width:3px;stroke-linejoin:round}
.msl{fill:var(--tx3);text-anchor:middle}
.mal{fill:var(--tx2)}
.ma .g{fill:var(--tx);stroke:var(--canvas);stroke-width:2;transition:fill 180ms var(--ease)}
.ma.t-ok .g{fill:var(--pos)}.ma.t-warn .g{fill:var(--warn)}.ma.t-stop .g{fill:var(--neg)}.ma.t-dim .g{fill:var(--tx3)}
.ma .f{fill:none;stroke:var(--accent-ink);stroke-width:1.5;opacity:0;transition:opacity 180ms var(--ease)}
.ma.focus .f{opacity:1}
.ma.focus .mal{fill:var(--tx)}
.mn line{stroke:var(--tx3);stroke-width:1}
.mn rect{fill:var(--card);stroke:var(--line2);stroke-width:1}
.mn text{fill:var(--tx);font:400 11px var(--mono)}
.mn .b{fill:var(--tx2);stroke:none}
.mn.t-ok .b{fill:var(--pos)}.mn.t-warn .b{fill:var(--warn)}.mn.t-stop .b{fill:var(--neg)}
.mn.enter{animation:fade 220ms var(--ease)}
@keyframes fade{from{opacity:0}to{opacity:1}}

/* boxes and labelled links: the flow stage and the diagram of how it works */
.dg{position:relative}
.dg.fill{position:absolute;inset:0}
.dg > svg{position:absolute;inset:0;width:100%;height:100%;display:block;overflow:visible}
.dk{stroke:var(--line2);stroke-width:1.5;fill:none}
.dh{fill:var(--tx3)}
.dk.r-ok{stroke:var(--pos);stroke-width:2}.dk.r-warn{stroke:var(--warn);stroke-width:2}.dk.r-stop{stroke:var(--neg);stroke-width:2}.dk.r-info{stroke:var(--tx);stroke-width:2}
.dh.r-ok{fill:var(--pos)}.dh.r-warn{fill:var(--warn)}.dh.r-stop{fill:var(--neg)}.dh.r-info{fill:var(--tx)}
.dm{fill:var(--accent)}
.dn{position:absolute;display:flex;flex-direction:column;justify-content:center;gap:2px;padding:6px 10px;border:1px solid var(--line2);border-radius:var(--r-ctl);background:var(--card);box-shadow:var(--sh);transition:border-color 180ms var(--ease)}
.dn b{font-size:13px;line-height:16px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dn span{font:400 11px/14px var(--mono);color:var(--tx3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dn.em{border-color:var(--accent-ink);box-shadow:inset 0 0 0 1px var(--accent-ink)}
.dn.t-ok{border-color:var(--pos)}.dn.t-warn{border-color:var(--warn)}.dn.t-stop{border-color:var(--neg)}.dn.t-info{border-color:var(--tx2)}
.dn .ds{position:absolute;right:8px;top:-9px;height:18px;padding:0 6px;border:1px solid var(--line2);border-radius:var(--r-tag);background:var(--card);font:400 11px/16px var(--mono);color:var(--tx)}
.dn.t-ok .ds{border-color:var(--pos)}.dn.t-warn .ds{border-color:var(--warn)}.dn.t-stop .ds{border-color:var(--neg)}
.dl{position:absolute;transform:translate(-50%,-50%);display:flex;align-items:center;gap:4px;max-width:150px;padding:0 4px;background:var(--canvas);font-size:11px;line-height:14px;color:var(--tx3);text-align:center;border-radius:4px}
.dl.on{color:var(--tx)}
.dl.sr{transform:translate(0,-50%)}
.dl .i{width:12px;height:12px;stroke-width:2}
.dl.r-ok .i{color:var(--pos)}.dl.r-warn .i{color:var(--warn)}.dl.r-stop .i{color:var(--neg)}

/* wireframes: a device frame and blocks drawn in em, so one drawing serves a stage and a small card */
.devs{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:28px;padding:16px}
.dev{display:flex;flex-direction:column;align-items:center;gap:8px;min-width:0}
.dev > span{font-size:12px;line-height:16px;color:var(--tx3)}
.wf{position:relative;display:flex;flex-direction:column;flex:none;font-size:var(--wfs,11px);line-height:1.45;color:var(--tx2);background:var(--card);border:1px solid var(--line2);overflow:hidden;text-align:left}
.wf-phone{width:23em;height:45em;border-radius:2.4em;padding:1em 1em .9em}
.wf-desktop{width:50em;height:33em;border-radius:.9em}
.wf-panel{width:28em;height:33em;border-radius:1.1em;padding:1em}
.wf-ear{flex:none;width:4.6em;height:.42em;margin:0 auto .9em;border-radius:1em;background:var(--line2)}
.wf-chrome{flex:none;display:flex;align-items:center;gap:.45em;height:2.5em;padding:0 .9em;border-bottom:1px solid var(--line)}
.wf-chrome i{width:.66em;height:.66em;border-radius:50%;background:var(--line2)}
.wf-chrome span{flex:1;max-width:20em;height:1.2em;margin-left:.9em;border-radius:.6em;background:var(--hover)}
.wf-body{flex:1;min-height:0;display:flex;flex-direction:column;gap:.95em;overflow:hidden}
.wf-desktop .wf-body{padding:1.2em 1.5em}
.wf-desktop .wb-tabs{margin:0 1.5em;padding-bottom:.8em}
.wb{position:relative;flex:none;min-width:0}
.wb p{color:var(--tx2)}
.wbar,.wl i{display:block;height:.62em;border-radius:.31em;background:var(--wk)}
.wl{display:grid;gap:.6em}
.wl i:last-child:not(:first-child){width:62%}
.w40{width:40%}.w60{width:60%}
.is-dim{opacity:.4}
.is-accent{--wk:var(--accent-ink)}
.wb-bar{display:flex;align-items:center;gap:.7em;min-height:2.2em}
.wb-bar b{flex:1;min-width:0;font-size:1.15em;font-weight:600;color:var(--tx);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wb-bar .wbar{flex:1;max-width:45%;height:.8em}
.wg-back{flex:none;width:.7em;height:.7em;margin-left:.2em;border-left:.16em solid var(--tx2);border-bottom:.16em solid var(--tx2);transform:rotate(45deg)}
.wact{flex:none;margin-left:auto;font-size:.95em;color:var(--tx2)}
.is-accent .wact,.wb-title.is-accent b,.wb-text.is-accent p,.wb-figure.is-accent b{color:var(--accent-ink)}
.wb-title b{display:block;font-size:1.5em;line-height:1.25;font-weight:600;color:var(--tx)}
.wb-title .wbar{height:1em;border-radius:.4em}
.wb-title span{display:block;margin-top:.25em;color:var(--tx3)}
.wrow{display:flex;align-items:center;gap:.8em;padding:.7em 0;border-top:1px solid var(--line)}
.wrow:first-child{border-top:0}
.wrow.is-accent{padding-left:.8em;box-shadow:inset .2em 0 0 var(--accent-ink)}
.wav{flex:none;width:2.2em;height:2.2em;border-radius:50%;background:var(--wk)}
.wrm{flex:1;min-width:0;display:grid;gap:.3em}
.wrm b{font-weight:500;color:var(--tx);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wrm span{font-size:.92em;color:var(--tx3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.wrm .wbar + .wbar{width:40%;opacity:.6}
.wamt{flex:none;font-family:var(--mono);color:var(--tx);white-space:nowrap}
.wrow.is-accent .wamt{color:var(--accent-ink)}
.wb-card{display:grid;gap:.7em;padding:1em;border:1px solid var(--line2);border-radius:.9em;background:var(--raised)}
.wb-card.is-accent{border-color:var(--accent-ink)}
.wb-card > b{font-weight:600;color:var(--tx)}
.wb-button{display:flex;align-items:center;justify-content:center;min-height:3em;padding:0 1em;border-radius:.8em;background:var(--tx);color:var(--bg);font-weight:600;text-align:center}
.wb-button.ghost{background:none;border:1px solid var(--line2);color:var(--tx)}
.wb-button.is-accent{background:var(--accent);color:var(--accent-on)}
.wb-button.ghost.is-accent{background:none;border-color:var(--accent-ink);color:var(--accent-ink)}
.wb-chips{display:flex;flex-wrap:wrap;gap:.5em}
.wb-chips span{padding:.25em .8em;border:1px solid var(--line2);border-radius:1.2em;font-size:.92em;white-space:nowrap}
.wb-chips span:empty{width:3.6em;height:1.8em;padding:0}
.wb-button .wbar{background:var(--bg);opacity:.55}
.wb-button.ghost .wbar{background:var(--wk);opacity:1}
.wb-chips span.on{border-color:var(--tx2);background:var(--raised);color:var(--tx)}
.wb-chips.is-accent span.on{border-color:var(--accent-ink);color:var(--accent-ink)}
.wb-input{display:grid;gap:.4em}
.wb-input > span{font-size:.92em;color:var(--tx3)}
.wb-input > div{display:flex;align-items:center;min-height:2.8em;padding:0 .9em;border:1px solid var(--line2);border-radius:.7em;color:var(--tx);overflow:hidden;white-space:nowrap}
.wb-input > div.ph{color:var(--tx3)}
.wb-input.is-accent > div{border-color:var(--accent-ink)}
.wb-toggle{display:flex;align-items:center;justify-content:space-between;gap:1em;color:var(--tx)}
.wsw{position:relative;flex:none;width:2.8em;height:1.6em;border-radius:1em;background:var(--line2)}
.wsw::after{content:"";position:absolute;top:.2em;left:.2em;width:1.2em;height:1.2em;border-radius:50%;background:var(--tx3);transition:left 160ms var(--ease)}
.wsw.on{background:var(--tx2)}
.wsw.on::after{left:1.4em;background:var(--card)}
.is-accent .wsw.on{background:var(--accent)}
.wb-figure b{display:block;font:600 2.3em/1.15 var(--mono);color:var(--tx)}
.wb-figure span{display:block;margin-top:.2em;color:var(--tx3)}
.wb-chart svg{display:block;width:100%;height:6.5em}
.wb-chart rect{fill:var(--wk)}
.wb-chart polyline{fill:none;stroke:var(--tx2);stroke-width:1.5;vector-effect:non-scaling-stroke;stroke-linejoin:round}
.wb-chart.is-accent polyline{stroke:var(--accent-ink)}
.wb-chart span{display:block;margin-top:.4em;font-size:.92em;color:var(--tx3)}
.wb-tabs{flex:none;display:flex;justify-content:space-around;margin-top:.6em;padding-top:.8em;border-top:1px solid var(--line)}
.wb-tabs span{display:grid;justify-items:center;gap:.35em;font-size:.82em;color:var(--tx3)}
.wb-tabs span::before{content:"";width:1.5em;height:1.5em;border-radius:.4em;background:var(--line2)}
.wb-tabs span.on{color:var(--tx)}
.wb-tabs span.on::before{background:var(--tx2)}
.wb-tabs.is-accent span.on{color:var(--accent-ink)}
.wb-tabs.is-accent span.on::before{background:var(--accent-ink)}
.wf-over{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;gap:.6em;padding:1.2em 1.2em 4.6em;pointer-events:none}
.wf-desktop .wf-over,.wf-panel .wf-over{padding-bottom:1.2em}
.wf-over.scrim{justify-content:center;padding:1.4em;background:var(--scrim)}
.wb-toast{padding:.7em 1em;border:1px solid var(--line2);border-left:.25em solid var(--tx2);border-radius:.7em;background:var(--raised);color:var(--tx)}
.wb-toast.r-ok{border-left-color:var(--pos)}.wb-toast.r-warn{border-left-color:var(--warn)}.wb-toast.r-stop{border-left-color:var(--neg)}
.wb-modal{display:grid;gap:.6em;padding:1.3em;border:1px solid var(--line2);border-radius:1.1em;background:var(--card)}
.wb-toast.enter,.wb-modal.enter{animation:rise 220ms var(--ease)}
.wb-modal b{font-size:1.15em;font-weight:600;color:var(--tx)}
.wma{display:flex;gap:.6em;margin-top:.5em}
.wma span{flex:1;display:flex;align-items:center;justify-content:center;min-height:2.7em;border:1px solid var(--line2);border-radius:.7em;color:var(--tx);font-weight:500}
.wma span:last-child{background:var(--tx);border-color:transparent;color:var(--bg)}
.wb-modal.is-accent .wma span:last-child{background:var(--accent);color:var(--accent-on)}
.tapped{outline:.16em solid var(--accent-ink);outline-offset:.3em;border-radius:.5em}
.tapped::after{content:"";position:absolute;left:50%;top:50%;width:2em;height:2em;margin:-1em 0 0 -1em;border-radius:50%;border:.16em solid var(--accent-ink);background:rgba(var(--txc),.14);animation:tap 320ms var(--ease)}
@keyframes tap{from{transform:scale(1.8);opacity:0}to{transform:none;opacity:1}}

/* how it works, why it matters, compared */
.view{max-width:1120px;margin:0 auto;padding:40px 32px 64px}
.view h1,.pg h1{font-weight:600;letter-spacing:-.01em;overflow-wrap:anywhere}
.view h1{max-width:28ch;font-size:32px;line-height:40px}
.lead{margin-top:16px;max-width:72ch;font-size:16px;line-height:24px;color:var(--tx2)}
.box{margin-top:32px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--canvas);padding:8px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:24px}
.card{min-width:0;padding:20px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh)}
.card h3{font-size:15px;line-height:20px;font-weight:500}
.card p{margin-top:6px;font-size:13px;line-height:20px;color:var(--tx2)}
.card .no{display:block;margin-bottom:12px;font:500 12px/16px var(--mono);color:var(--accent-ink)}
.duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:32px}
.bl{margin-top:12px;display:grid;gap:8px}
.bl li{position:relative;padding-left:16px;font-size:14px;line-height:20px;color:var(--tx2)}
.bl li::before{content:"";position:absolute;left:0;top:9px;width:8px;height:1.5px;background:var(--tx3)}
.card.key{border-color:var(--line2)}
.card.key .bl li::before{background:var(--accent-ink)}
.msr{margin-top:32px}
.msr > h2{font-size:13px;line-height:20px;font-weight:400;color:var(--tx3)}
.fig .l{font-size:13px;line-height:20px;color:var(--tx2)}
.fig .n{margin-top:4px;font:500 56px/64px var(--mono);letter-spacing:-.02em;overflow-wrap:anywhere}
.fig.key .n{color:var(--accent-ink)}
.fig p{margin-top:8px;max-width:44ch;font-size:14px;line-height:20px;color:var(--tx2)}
.tw{margin-top:32px;overflow-x:auto;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card)}
table{width:100%;border-collapse:collapse;font-size:13px;line-height:20px}
th,td{padding:12px 16px;border-top:1px solid var(--line);text-align:left;vertical-align:top}
thead th{border-top:0;font-size:12px;line-height:16px;font-weight:400;color:var(--tx3);vertical-align:bottom}
.mx th:not(:first-child),.mx td:not(:first-child){width:112px;text-align:center}
.mx td:first-child{min-width:220px}
.mx td:first-child b{display:block;font-weight:500}
.mx td:first-child span{display:block;margin-top:2px;font-size:12px;line-height:16px;color:var(--tx3)}
.mx tr.us td{background:var(--raised)}
.mx tr.us td:first-child{box-shadow:inset 2px 0 0 var(--accent-ink)}
.cg{display:inline-block;width:14px;height:14px;border-radius:50%;border:1.5px solid var(--tx);vertical-align:-2px}
.cg.c-full{background:var(--tx)}
.cg.c-partial{background:linear-gradient(90deg,var(--tx) 50%,transparent 50%)}
.cg.c-none{border-color:var(--tx3)}
.cg.c-unknown{border:0;width:auto;height:auto;border-radius:0;font:400 13px/14px var(--mono);color:var(--tx3)}
.lgd{display:flex;flex-wrap:wrap;gap:8px 20px;margin-top:12px;font-size:12px;line-height:16px;color:var(--tx3)}
.lgd span{display:inline-flex;align-items:center;gap:6px}
.lgd .cg{width:10px;height:10px;vertical-align:0}
.note{margin-top:16px;max-width:80ch;font-size:13px;line-height:20px;color:var(--tx2)}

/* direction: a paged deck. Larger type, one page at a time, the chapter and the counter always in sight */
.deck{display:flex;flex-direction:column;height:100vh}
.dkt{flex:none;display:flex;align-items:center;gap:16px;min-height:56px;padding:8px 32px;border-bottom:1px solid var(--line)}
.dkt .eb{flex:1;min-width:0;font:400 12px/16px var(--mono);color:var(--tx3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dkt .ps{font:400 12px/16px var(--mono);color:var(--tx2);white-space:nowrap}
.stamp{flex:none;display:inline-flex;align-items:center;height:22px;padding:0 8px;border:1.5px solid var(--warn);border-radius:4px;font:600 11px/16px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--warn)}
.stamp.final{border-color:var(--tx3);color:var(--tx3)}
.dkm{flex:1;min-height:0;overflow-y:auto}
.pgh{display:none;align-items:center;gap:16px;font:400 12px/16px var(--mono);color:var(--tx3)}
.pgh span:first-child{flex:1}
.pg{display:none;max-width:1280px;margin:0 auto;padding:48px 56px 40px;font-size:18px;line-height:28px}
.pg.on{display:block}
.pg.cover.on{display:flex;flex-direction:column;justify-content:center;min-height:100%}
.pg h1{max-width:32ch;font-size:44px;line-height:50px}
.pg.cover h1{max-width:20ch;font-size:68px;line-height:72px;letter-spacing:-.02em}
.pg .lead{max-width:60ch;font-size:21px;line-height:30px}
.pg .cards{grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin-top:40px}
.pg .card{padding:24px}
.pg .card h3{font-size:20px;line-height:26px}
.pg .card p{font-size:15px;line-height:22px}
.pg .note{font-size:15px;line-height:22px}
.pg .src{font-size:13px;line-height:20px}
.ch{display:flex;flex-direction:column;align-items:flex-start;width:100%;text-align:left;transition:border-color 140ms var(--ease)}
.ch:hover{border-color:var(--line2)}
.ch .lt{font:500 15px/20px var(--mono);color:var(--accent-ink)}
.ch h3{margin-top:12px}
.ch p{flex:1}
.ch .tag{margin-top:16px}
.pg table{font-size:17px;line-height:24px}
.pg th,.pg td{padding:16px 24px}
.pg thead th{font-size:15px;line-height:22px;font-weight:500}
.pg td:first-child{width:22%;color:var(--tx2)}
.pg th.pk,.pg td.pk{background:var(--raised)}
.pg th.pk{color:var(--tx);box-shadow:inset 0 2px 0 var(--accent-ink)}
.pg td .tag{margin-left:8px;vertical-align:1px}
.ob{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr) 200px;gap:8px 32px;padding:20px 0;border-top:1px solid var(--line)}
.obs{margin-top:32px;border-bottom:1px solid var(--line)}
.ob .k{display:block;margin-bottom:4px;font-size:13px;line-height:20px;color:var(--tx3)}
.ob .sd{font-size:20px;line-height:28px}
.ob .an{font-size:17px;line-height:26px;color:var(--tx2)}
.ob .stt{font-size:14px;line-height:20px;color:var(--tx2)}
.ob .stt .chip{margin-bottom:6px}
.pat{display:flex;flex-direction:column}
.pat .wf,.scr .wf{align-self:center}
.pat .wfh{display:flex;justify-content:center;padding:0 0 20px}
.pat .wf-phone{height:35em}
.pat .ct{margin-top:6px;font:400 13px/16px var(--mono);color:var(--tx3)}
.pat .nm{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.opt.rec{border-color:var(--accent-ink);box-shadow:inset 0 0 0 1px var(--accent-ink)}
.opt .rc{display:inline-flex;align-items:center;height:20px;margin-bottom:12px;padding:0 8px;border-radius:var(--r-tag);background:var(--accent);color:var(--accent-on);font-size:12px;line-height:16px;font-weight:500}
.opt h4{margin:20px 0 0;font-size:13px;line-height:20px;font-weight:400;color:var(--tx3)}
.opt .bl{margin-top:8px}
.opt .bl.g li::before{background:var(--pos)}
.opt .bl.c li::before{background:var(--neg)}
.scrs{display:flex;flex-wrap:wrap;justify-content:center;gap:16px 12px;margin-top:40px}
.scr{display:flex;flex-direction:column;align-items:center;gap:12px;flex:0 1 250px;min-width:0}
.scr p{font-size:15px;line-height:22px;color:var(--tx2);text-align:center}
.scr .no{font:500 13px/16px var(--mono);color:var(--accent-ink)}
.ask{margin-top:32px;display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:12px}
.pg .ask .q{font-size:24px;line-height:32px;font-weight:500;color:var(--tx)}
.kv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 24px;font-size:16px;line-height:24px}
.kv dt{color:var(--tx3)}
.ask .q{margin-top:12px}
.ask .kv{margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}
.cards.col{margin-top:0;grid-template-columns:minmax(0,1fr);align-content:start}
.rm{margin-top:32px;display:grid;gap:0}
.rm li{display:grid;grid-template-columns:40px minmax(0,1.3fr) minmax(0,1fr);gap:8px 24px;padding:20px 0;border-top:1px solid var(--line)}
.rm .no{font:500 13px/24px var(--mono);color:var(--accent-ink)}
.rm b{font-weight:500;font-size:20px;line-height:26px}
.rm .hd2{display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px}
.rm p{margin-top:4px;font-size:15px;line-height:22px;color:var(--tx2)}
.rm li{font-size:17px;line-height:26px}
.rm .er .k{display:block;font-size:13px;line-height:20px;color:var(--tx3)}
.prose{margin-top:24px;max-width:66ch;display:grid;gap:16px;font-size:19px;line-height:30px;color:var(--tx2)}
.pg .bl li{font-size:16px;line-height:24px}
.pg .bl li::before{top:11px}
.pg .fig p{font-size:15px;line-height:22px}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:32px;margin-top:40px}
.dkn{flex:none;display:flex;align-items:center;justify-content:center;gap:16px;height:56px;padding:0 16px;border-top:1px solid var(--line)}
.dots{display:flex;align-items:center;gap:6px;min-width:0;overflow:hidden}
.dot{flex:none;width:8px;height:8px;padding:0;border:0;border-radius:50%;background:var(--line2)}
.dot.g{margin-left:8px}
.dot.on{background:var(--accent-ink)}
.cnt-b{height:32px;padding:0 12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:none;font:400 13px/16px var(--mono);color:var(--tx2);white-space:nowrap}
.cnt-b:hover{border-color:var(--line2);color:var(--tx)}
.ix{position:fixed;inset:0;z-index:40;overflow-y:auto;padding:32px 48px;background:var(--bg)}
.ix .ixh{display:flex;align-items:center;justify-content:space-between;max-width:960px;margin:0 auto 16px}
.ix h2{font-size:20px;line-height:28px;font-weight:600}
.ix .grp{max-width:960px;margin:24px auto 0}
.ix .grp > span{display:block;margin-bottom:4px;font:400 12px/16px var(--mono);color:var(--tx3)}
.ixr{display:grid;grid-template-columns:40px minmax(0,1fr);gap:12px;width:100%;padding:10px 0;border:0;border-top:1px solid var(--line);background:none;text-align:left;font-size:15px;line-height:22px;color:var(--tx2)}
.ixr:hover,.ixr[aria-current="true"]{color:var(--tx)}
.ixr .m{line-height:22px}

/* the stage is a camera over a host. The camera zooms and pans; the cursor, its ripple and the rings ride on it.
   None of these moves by a style rule: each position is computed from the time, so a frame can be rebuilt exactly */
.cam{position:absolute;inset:0;transform-origin:0 0}
.sth{position:absolute;inset:0}
.cur{position:absolute;left:0;top:0;width:0;height:0;z-index:6;pointer-events:none}
.cur svg{position:absolute;left:-3px;top:-2px;width:22px;height:22px;overflow:visible}
.cur svg path{fill:#141415;stroke:#fff;stroke-width:1.4;stroke-linejoin:round}
.cur i{display:none;position:absolute;left:-13px;top:-13px;width:26px;height:26px;border-radius:50%;background:rgba(20,20,21,.3);border:2px solid rgba(255,255,255,.92);box-shadow:0 0 0 1.5px rgba(20,20,21,.5)}
.cur.k-touch svg{display:none}
.cur.k-touch i{display:block}
.rip{position:absolute;z-index:5;border-radius:50%;border:2px solid var(--accent-ink);background:rgba(var(--txc),.1);pointer-events:none}
.ring{position:absolute;z-index:4;border:2px solid var(--accent-ink);border-radius:8px;box-shadow:0 0 0 4px rgba(var(--txc),.08);pointer-events:none}
html[data-still] *,html[data-still] *::before,html[data-still] *::after{animation:none!important;transition:none!important}

/* a real image on a screen: a frame exported from the design tool, a screenshot of a build. Regions are named in
   percent of it; a rendering carries its tag on its face, and that tag has no switch */
.wf-scr{position:relative;flex:1;min-height:0;display:flex;flex-direction:column;overflow:hidden}
.wf-in{flex:1;min-height:0;display:flex;flex-direction:column}
.wf-in.leave{position:absolute;inset:0;background:var(--card)}
.wf-fill{padding:.5em!important}
.wf-desktop.wf-fill{padding:0!important}
.wf-phone.wf-fill .wf-scr{border-radius:1.95em}
.wf-panel.wf-fill .wf-scr{border-radius:.7em}
.wb-image.full{flex:1;min-height:0}
.wim{position:relative;width:100%;overflow:hidden;border-radius:.5em;background:var(--raised)}
.wb-image.full .wim{height:100%;border-radius:0;aspect-ratio:auto!important}
.wim img{display:block;width:100%;height:100%;object-fit:cover;object-position:top;-webkit-user-select:none;user-select:none}
.wim0{display:flex;align-items:center;justify-content:center;width:100%;height:100%;min-height:6em;padding:1em;color:var(--tx3);text-align:center}
.wrg{position:absolute;display:flex;align-items:center;overflow:hidden;white-space:nowrap;container-type:size;color:transparent}
.wrg.on{padding:0 .5em;background:var(--paper,#ffffff);color:var(--ink,#171717)}
.wrg span{font-size:1em;font-size:46cqh}
.wcar{display:inline-block;width:1px;height:1.1em;margin-left:1px;background:currentColor;vertical-align:-.15em}
.pv{display:none;position:absolute;left:.5em;bottom:.5em;z-index:2;max-width:calc(100% - 1em);padding:.15em .5em;border-radius:.3em;background:rgba(0,0,0,.74);color:#fff;font:400 .8em/1.4 var(--mono);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html[data-prov] .pv{display:block}
.pv.fix{display:block;left:auto;right:.5em;bottom:auto;top:.5em;letter-spacing:.08em;text-transform:uppercase}

/* the same blocks wearing the product's own tokens: its surface, its accent on the primary action, a radius per block */
html[data-skin] .wf{--card:var(--wf-card);--bg:var(--wf-card);--raised:var(--wf-raised);--tx:var(--wf-tx);--tx2:var(--wf-tx2);--tx3:var(--wf-tx3);--txc:var(--wf-txc);--accent-ink:var(--wf-ink);
--line:rgba(var(--txc),.08);--line2:rgba(var(--txc),.16);--hover:rgba(var(--txc),.05);--wk:rgba(var(--txc),.16);color:var(--tx2)}
html[data-fid="styled"] .wb-button:not(.ghost){background:var(--accent);color:var(--accent-on)}
html[data-fid="styled"] .wb-title b,html[data-fid="styled"] .wb-bar b{font-family:var(--display)}
.wb-button{border-radius:var(--rb-button,.8em)}
.wb-card{border-radius:var(--rb-card,.9em)}
.wb-input > div{border-radius:var(--rb-input,.7em)}
.wb-chips span{border-radius:var(--rb-chip,1.2em)}
.wb-modal{border-radius:var(--rb-modal,1.1em)}
.wb-toast{border-radius:var(--rb-toast,.7em)}

/* the object stage: a physical product as a clean technical drawing. Thin strokes, fills from the neutral ramp, one
   accent; dashed guides when the parts move apart, callouts with a leader, dimension lines */
.stage.k-object{background-image:radial-gradient(var(--dot) 1px,transparent 1px);background-size:16px 16px}
.obj{position:absolute;inset:0;width:100%;height:100%;display:block}
.os{fill:var(--raised);stroke:var(--tx2);stroke-width:1.5;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.os.ln{fill:none}
.f-shell .os{fill:var(--card)}
.f-dark .os{fill:var(--tx);stroke:var(--tx)}
.f-accent .os{fill:var(--accent);stroke:var(--accent-ink)}
.f-glass .os{fill:rgba(var(--txc),.06);stroke:var(--tx3)}
.f-metal .os{fill:rgba(var(--txc),.24)}
.f-none .os{fill:none}
.op.l-ok .os{fill:var(--pos);stroke:var(--pos)}.op.l-warn .os{fill:var(--warn);stroke:var(--warn)}.op.l-stop .os{fill:var(--neg);stroke:var(--neg)}.op.l-info .os{fill:var(--tx);stroke:var(--tx)}
.op.l-ok{filter:drop-shadow(0 0 5px var(--pos))}.op.l-warn{filter:drop-shadow(0 0 5px var(--warn))}.op.l-stop{filter:drop-shadow(0 0 5px var(--neg))}.op.l-info{filter:drop-shadow(0 0 5px var(--tx))}
.og{fill:none;stroke:var(--tx3);stroke-width:1;stroke-dasharray:3 4;vector-effect:non-scaling-stroke}
.ox{fill:none;stroke:var(--accent-ink);stroke-width:1.5;vector-effect:non-scaling-stroke}
.ot{fill:#fff;stroke:rgba(0,0,0,.74);paint-order:stroke;stroke-linejoin:round;text-anchor:end;font-family:var(--mono);letter-spacing:.08em;text-transform:uppercase}
.oc line{stroke:var(--tx2);stroke-width:1}
.oc circle{fill:var(--tx)}
.oc text,.od text{font:400 11px var(--mono);paint-order:stroke;stroke:var(--canvas);stroke-width:4px;stroke-linejoin:round}
.oc text{fill:var(--tx)}
.od line{stroke:var(--tx3);stroke-width:1}
.od .ah{fill:var(--tx3)}
.od text{fill:var(--tx2);text-anchor:middle;dominant-baseline:central}

/* demonstration: presenter notes (never printed), the tour, where what is shown came from, every scenario at its decision */
.ib[aria-pressed="true"]{background:var(--raised);color:var(--tx);border-color:var(--line2)}
.nt{margin-top:8px;padding:8px 12px;border:1px dashed var(--line2);border-radius:var(--r-ctl);font-size:13px;line-height:20px;color:var(--tx2)}
.nt b{display:block;font:400 11px/16px var(--mono);color:var(--tx3)}
.srcs{flex:none;display:flex;flex-wrap:wrap;gap:2px 20px;padding:8px 20px;border-top:1px solid var(--line);font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.srcs b{font-weight:400;color:var(--tx2)}
.bmark{display:none;position:absolute;right:16px;top:14px;z-index:7;align-items:center;height:24px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);background:var(--canvas)}
.pall{display:none;padding:24px 20px}
.pall h2{font-size:20px;line-height:28px;font-weight:600}
.pall .card h3{margin-top:8px}
.pall .dc{margin-top:12px;box-shadow:none}
.pall .plim{margin-top:12px;padding-left:10px;border-left:2px solid var(--line2);color:var(--tx)}

/* a scenario stepped by the renderer: the stage alone, its caption as a lower third, its status in the corner, the
   decision card when it comes */
html[data-bare] .top,html[data-bare] .col-l,html[data-bare] .strip,html[data-bare] .player,html[data-bare] .bt,html[data-bare] .srcs,html[data-bare] .nt,html[data-bare] .pall,html[data-bare] .col-r .hd,html[data-bare] .col-r .pn:not(.pd),html[data-bare] .dc.none{display:none!important}
html[data-bare] body{overflow:hidden}
html[data-bare] .stage{position:fixed;inset:0;height:auto!important;min-height:0;border:0;border-radius:0}
html[data-bare] .stage::after{content:"";position:absolute;left:0;right:0;bottom:0;height:150px;z-index:3;background:linear-gradient(to bottom,transparent,var(--canvas) 72%);pointer-events:none}
html[data-bare] .sth{inset:20px 20px 104px}
html[data-bare] .cap{position:fixed;left:28px;right:28px;bottom:24px;z-index:8;min-height:0;padding:0;font-size:20px;line-height:26px;font-weight:600}
html[data-bare] .cap.idle{color:var(--tx2);font-weight:400}
html[data-bare] .cap .out span{font-weight:400}
html[data-bare] .col-r{display:block!important;position:fixed;right:20px;top:52px;z-index:8;width:min(300px,46vw);padding:0;border:0;overflow:visible}
html[data-bare] .bmark{display:inline-flex}

/* clip: one frame of a fixed aspect, laid out at a fixed size and scaled to the window. The stage fills it, the
   caption is a lower third, the stamp sits in a corner of every frame of a feature that is not released */
body.cl{overflow:hidden}
.cw{position:fixed;inset:0;overflow:hidden;background:var(--sb)}
.cf{position:absolute;left:50%;top:50%;overflow:hidden;background:var(--canvas)}
.cf .stage{position:absolute;inset:0;min-height:0;border:0;border-radius:0}
.cf .sth{inset:18px 24px 84px}
.cf.a-1x1 .sth{inset:44px 22px 112px}
.cf.a-4x5 .sth{inset:48px 22px 132px}
.cf.a-9x16 .sth{inset:64px 20px 178px}
.cf .wf{box-shadow:0 14px 44px rgba(0,0,0,.3)}
.cf .dev > span{display:none}
.cfs,.lt,.stp,.ec{will-change:transform}
.cfs{position:absolute;left:0;right:0;bottom:0;height:140px;z-index:6;background:linear-gradient(to bottom,transparent,var(--canvas) 68%);pointer-events:none}
.cf.a-9x16 .cfs{height:210px}
.lt{position:absolute;left:32px;right:32px;bottom:28px;z-index:7;padding-left:14px;border-left:3px solid var(--accent)}
.lt b{display:block;font:600 24px/30px var(--display);letter-spacing:-.01em;color:var(--tx);overflow-wrap:anywhere}
.cf.a-1x1 .lt,.cf.a-4x5 .lt{left:24px;right:24px;bottom:30px}
.cf.a-9x16 .lt{left:24px;right:24px;bottom:72px}
.cf.a-9x16 .lt b{font-size:26px;line-height:32px}
.stp{position:absolute;right:18px;top:16px;z-index:10;display:inline-flex;align-items:center;height:24px;padding:0 10px;border:1.5px solid var(--tx);border-radius:4px;background:var(--canvas);font:600 11px/16px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--tx);white-space:nowrap}
.stp.concept{border-style:dashed}
.ec{position:absolute;inset:0;z-index:9;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:48px 40px;background:var(--canvas);text-align:center}
.ec .wm{font:700 46px/50px var(--display);letter-spacing:-.02em;color:var(--tx);overflow-wrap:anywhere}
.ec i{flex:none;width:44px;height:3px;border-radius:2px;background:var(--accent)}
.ec .fl{max-width:22em;font:400 21px/29px var(--font);color:var(--tx2)}
.ec .stp{position:static;height:28px;margin-top:8px;font-size:12px}
.cf.a-16x9 .ec .wm{font-size:56px;line-height:60px}
.cf.a-16x9 .ec .fl{font-size:24px;line-height:32px}
.cc{position:fixed;left:0;right:0;bottom:0;z-index:30;padding:8px 16px 12px;background:var(--sb);border-top:1px solid var(--line)}
.cc .player{margin-top:0}
.cc .track .head{box-shadow:0 0 0 3px var(--sb)}
.ci{display:flex;flex-wrap:wrap;gap:2px 20px;margin-top:6px;font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}

/* prototype: a product to try. A numbered bar of sections; in each variant's section a device the viewer taps, the
   walkthroughs that play it and the viewer's switches; a compare view with two devices on one clock and the facts
   as a table. What moves on a device is set from the machine's time: no rule here moves anything by itself */
.tab .tn{margin-right:8px;font:400 11px/16px var(--mono);color:var(--tx3)}
.tab[aria-selected="true"] .tn{color:var(--accent-ink)}
.pvw{max-width:1280px;margin:0 auto;padding:32px 32px 64px}
.pvw h1{font-size:30px;line-height:38px;font-weight:600;letter-spacing:-.01em;overflow-wrap:anywhere}
.pbr{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:32px 56px;align-items:start}
.pbr h1{max-width:17ch;font-size:44px;line-height:50px;letter-spacing:-.02em}
.pbr.one{grid-template-columns:minmax(0,1fr)}
.pbr.one h1{max-width:24ch}
.pbr.one .pvs{max-width:720px}
.pbr .lead{font-size:17px;line-height:26px}
.pbr .lead + .lead{margin-top:10px}
.pvs{display:grid;gap:8px;margin-top:28px}
.pvc{display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:4px 12px;align-items:center;width:100%;padding:14px 16px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh);text-align:left;transition:border-color 140ms var(--ease)}
.pvc:hover{border-color:var(--line2)}
.pvc .no,.pvh .no{font:500 13px/20px var(--mono);color:var(--accent-ink)}
.pvc b{font-size:15px;line-height:20px;font-weight:500}
.pvc .pvm{display:flex;align-items:center;gap:10px}
.pvc p{grid-column:2 / -1;font-size:13px;line-height:20px;color:var(--tx2)}
.refs{display:flex;justify-content:center;align-items:flex-start;gap:24px;padding:24px 16px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--canvas)}
.ref{display:flex;flex-direction:column;align-items:center;gap:12px;min-width:0}
.ref .rk{display:flex;align-items:center;gap:10px;min-height:20px;font-size:12px;line-height:16px}
.ref .rk b{font-weight:500}
.ref p{max-width:24ch;font-size:12px;line-height:16px;color:var(--tx2);text-align:center}
.ref .wfh{--wfs:7.6px}
.ref .wfh.f-desktop{--wfs:5.2px}
.ref .wf{box-shadow:0 8px 28px rgba(0,0,0,.2)}
.jg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:32px;border:1px solid var(--line2);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh);overflow:hidden}
.jg > div{padding:20px 24px;border-top:1px solid var(--line)}
.jg > div:nth-child(-n+2){border-top:0}
.jg > div:nth-child(even){border-left:1px solid var(--line)}
.jg .k{display:block;margin-bottom:6px;font-size:12px;line-height:16px;color:var(--tx3)}
.jg .yes{box-shadow:inset 0 2px 0 var(--accent-ink)}
.jg .q{font-size:18px;line-height:26px;font-weight:500}
.jg .not .q{font-weight:400;color:var(--tx2)}
.jg .q2{margin-bottom:10px;font-size:15px;line-height:22px;font-weight:500}
.jg dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 16px;font-size:13px;line-height:20px;color:var(--tx2)}
.jg dt{color:var(--tx3)}
.jg .bl{margin:0;gap:4px}
.jg .bl li{font-size:13px}
.pvh{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px}
.pvh h1,.pvh h2{flex:0 1 auto;min-width:0}
.pvh h2{font-size:16px;line-height:24px;font-weight:500}
.pvh .lead{flex:0 0 100%;max-width:none;margin-top:2px;font-size:15px;line-height:22px}
.pvg{display:grid;grid-template-columns:minmax(0,1fr) 348px;grid-template-rows:auto minmax(0,1fr);gap:20px 24px;margin-top:20px;align-items:start}
.pvg > .pi{grid-column:1;grid-row:1 / span 2}
.pvg > .ctl{grid-column:2;grid-row:1}
.pvg > .inf{grid-column:2;grid-row:2}
.pi{display:flex;flex-direction:column;min-width:0}
.pi-stage{position:relative;display:flex;align-items:center;justify-content:center;height:calc(100vh - 236px);min-height:300px;max-height:900px;padding-top:28px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--canvas);overflow:hidden}
.pi-dev{position:relative;flex:none;display:flex}
.pi-hold{display:flex}
.pi-dev .wf{box-shadow:0 12px 40px rgba(0,0,0,.24);font-family:var(--pfont,var(--font));-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}
.pi-mk{position:absolute;left:12px;top:10px;z-index:7;display:flex;align-items:center;gap:6px;max-width:calc(100% - 130px);overflow:hidden;pointer-events:none}
.pi-mk > *{height:22px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);background:var(--canvas)}
.pi .stp{right:12px;top:10px;height:22px}
.stp.in{position:static;height:20px;font-size:10px}
.pi-cap{display:flex;align-items:baseline;gap:12px;min-height:48px;padding:10px 2px 0;font-size:14px;line-height:20px}
.pi-cap .m{flex:none}
.pi-cap.idle{color:var(--tx3);font-size:13px}
.pp{display:grid;grid-template-columns:minmax(0,1fr);gap:20px;min-width:0;align-content:start}
.fbs{display:grid;gap:6px}
.fb{display:flex;align-items:center;gap:10px;width:100%;min-height:40px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);text-align:left;font-size:13px;line-height:20px;transition:background-color 140ms var(--ease),border-color 140ms var(--ease)}
.fb:hover{border-color:var(--line2)}
.fb .i{color:var(--tx3)}
.fb > span{flex:1;min-width:0}
.fb small{display:block;font-size:12px;line-height:16px;color:var(--tx3)}
.fb[aria-pressed="true"]{border-color:var(--accent-ink);box-shadow:inset 0 0 0 1px var(--accent-ink)}
.fb[aria-pressed="true"] .i{color:var(--accent-ink)}
.fb:disabled{cursor:default;color:var(--tx3);background:none}
.fb:disabled:hover{border-color:var(--line)}
.prow{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.prow .pk{display:flex;align-items:center;gap:8px;margin-right:12px}
.prow.pks{margin-top:14px}
.pb2{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:none;color:var(--tx2);font-size:13px;line-height:16px;white-space:nowrap;transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease)}
.pb2:hover{background:var(--hover);color:var(--tx);border-color:var(--line2)}
.pb2:disabled{opacity:.4;cursor:default}
.pb2[aria-pressed="true"]{background:var(--raised);color:var(--tx);border-color:var(--line2)}
.ctl.row{display:flex;flex-wrap:wrap;align-items:center;gap:8px 20px;margin-top:16px}
.ctl.row > *{min-width:0;max-width:100%}
.ctl.row .hd{display:none}
.ctl.row .fbs{display:flex;flex-wrap:wrap}
.ctl.row .fb{width:auto;min-height:32px;padding:4px 12px}
.ft{font-size:13px;line-height:20px}
.ft th,.ft td{padding:10px 14px}
.ft td:first-child{width:28%;min-width:104px;color:var(--tx2)}
.ft .fv{display:grid;grid-template-columns:10px minmax(0,1fr);gap:0 8px;align-items:start}
.ft .fv > i{margin-top:7px}
.ft .fv > i.wg:not(.w-for):not(.w-against){margin-top:9px}
.ft .fv b{margin-right:8px;font-weight:500}
.ft .fn,.ft .fs{padding-left:18px}
.ft .fn{margin-top:2px;font-size:12px;line-height:16px;color:var(--tx2)}
.ft .fs{margin-top:2px;font:400 11px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.ft tr.gh td{padding:8px 14px;background:var(--raised);font-size:12px;line-height:16px;color:var(--tx2)}
.ft .fn.nb{padding-left:0}
.ft .cn{display:flex;flex-wrap:wrap;gap:2px 14px;color:var(--tx2)}
.ft .cn b{font:500 13px/20px var(--mono);color:var(--tx)}
.inf .tw,.cmpf .tw{margin-top:0}
.cmpf{margin-top:32px}
.wg{flex:none;display:inline-block;width:8px;height:2px;border-radius:1px;background:var(--tx3)}
.wg.w-for{width:0;height:0;border-radius:0;background:none;border-left:5px solid transparent;border-right:5px solid transparent;border-bottom:8px solid var(--pos)}
.wg.w-against{width:0;height:0;border-radius:0;background:none;border-left:5px solid transparent;border-right:5px solid transparent;border-top:8px solid var(--neg)}
.srcs.in{padding:0;border:0;flex-direction:column;gap:2px}
.jl{display:flex;flex-wrap:wrap;gap:4px 28px;margin-top:10px;max-width:none;font-size:14px;line-height:20px;color:var(--tx2)}
.jl b{font-weight:500;color:var(--tx)}
.cmpg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:16px}
.cmpc{min-width:0}
.cmpc .pvh{min-height:28px;margin-bottom:10px}
.cmpg .pi-stage{height:calc(100vh - 322px)}
.rm.trl li{grid-template-columns:96px minmax(0,1.5fr) minmax(0,1fr)}
.rm.trl b{font-size:17px;line-height:24px}
.rm.trl .er{font-size:13px;line-height:20px;color:var(--tx2)}
/* the device: what answers a tap, a sheet over the screen, a toast, the two screens of a transition */
.hot{cursor:pointer}
.wb.hot:active,.wrow.hot:active,.wb .hot:active{opacity:.72}
.wrg.hot:active{background:rgba(127,127,127,.24)}
.wrg.on.hot:active{opacity:.8}
.wg-back.hot{position:relative}
.wg-back.hot::after{content:"";position:absolute;inset:-1.1em;transform:rotate(-45deg)}
html[data-hint] .hot{outline:2px solid var(--accent-ink);outline-offset:-2px;animation:hint 1200ms var(--ease) 1 both}
@keyframes hint{0%{outline-color:transparent}25%{outline-color:var(--accent-ink)}70%{outline-color:var(--accent-ink)}100%{outline-color:transparent}}
.wrg.al{justify-content:flex-start}.wrg.ac{justify-content:center}.wrg.ar{justify-content:flex-end}
.wrg.pr{background:none}
.wrg.pr::before{content:"";position:absolute;inset:0;background:var(--paper,#ffffff);border-radius:calc(var(--rr,0) * 1cqh)}
.wrg.pr.np::before{display:none}
.wrg.pr span{position:relative;font-family:var(--display)}
.wf-in.pin{position:relative;z-index:2;background:var(--card)}
.wf-in.leave{z-index:1}
.psh{position:absolute;inset:0;z-index:5;display:flex;flex-direction:column;justify-content:flex-end}
.psh.dlg{justify-content:center;padding:1.4em}
.psh-s{position:absolute;inset:0;background:var(--scrim)}
.psh-p{position:relative;display:flex;flex-direction:column;gap:.95em;max-height:88%;padding:.7em 1.2em 1.4em;border-radius:1.5em 1.5em 0 0;background:var(--card);box-shadow:0 -.4em 2em rgba(0,0,0,.2);overflow:hidden}
.psh-p::before{content:"";flex:none;align-self:center;width:3em;height:.34em;border-radius:1em;background:var(--line2)}
.psh.dlg .psh-p{padding:1.3em;border-radius:var(--rb-modal,1.1em);box-shadow:0 .6em 2.4em rgba(0,0,0,.3)}
.psh.dlg .psh-p::before,.psh-p.img::before{display:none}
.psh .psh-p.img,.psh.dlg .psh-p.img{padding:0;gap:0;background:none;box-shadow:none;filter:drop-shadow(0 .2em 1.2em rgba(0,0,0,.28))}
.psh.dlg .psh-p.one{padding:0;background:none;box-shadow:none;overflow:visible}
.psh-p.one .wb-modal{box-shadow:0 .6em 2.4em rgba(0,0,0,.3)}
.pstyled .wb-modal .wma span:last-child{background:var(--accent);border-color:transparent;color:var(--accent-on)}
.psh-p.img .wim{border-radius:0;background:none}
.pto{position:absolute;left:1.1em;right:1.1em;top:1em;z-index:6;pointer-events:none}
.wf-fill .pto{top:.8em;left:.8em;right:.8em}
.pto .wb-toast{box-shadow:0 .5em 1.6em rgba(0,0,0,.22)}
.wf-desktop .pto{left:auto;top:auto;right:1.4em;bottom:1.4em;max-width:26em}
.pskin .wf{--card:var(--wf-card);--bg:var(--wf-card);--raised:var(--wf-raised);--tx:var(--wf-tx);--tx2:var(--wf-tx2);--tx3:var(--wf-tx3);--txc:var(--wf-txc);--accent-ink:var(--wf-ink);
--line:rgba(var(--txc),.08);--line2:rgba(var(--txc),.16);--hover:rgba(var(--txc),.05);--wk:rgba(var(--txc),.16);--scrim:rgba(0,0,0,.4);color:var(--tx2)}
.pstyled .wb-button:not(.ghost){background:var(--accent);color:var(--accent-on)}
.pstyled .wb-title b,.pstyled .wb-bar b{font-family:var(--display)}
/* the pair of grids that fill the window, and the device alone for the renderer */
.pvg.px{position:fixed;inset:0;z-index:50;margin:0;padding:16px;background:var(--bg);overflow:auto}
.pvg.px .pi{height:100%}
.pvg.px .pi-stage{flex:1;height:auto;max-height:none}
.pvg.px .inf{display:none}
.cmpw.px{position:fixed;inset:0;z-index:50;margin:0;padding:8px 16px 16px;background:var(--bg);overflow:auto}
.cmpw.px .pi-stage{height:calc(100vh - 170px);max-height:none}
html[data-px] body{overflow:hidden}
html[data-pbare] .top,html[data-pbare] .pvh,html[data-pbare] .pp,html[data-pbare] .pi-cap .m{display:none!important}
html[data-pbare] body{overflow:hidden}
html[data-pbare] .pi-stage{position:fixed;inset:0;z-index:40;height:auto!important;min-height:0;max-height:none;padding:0 0 112px;border:0;border-radius:0}
html[data-pbare] .pi-stage::after{content:"";position:absolute;left:0;right:0;bottom:0;height:130px;z-index:3;background:linear-gradient(to bottom,transparent,var(--canvas) 70%);pointer-events:none}
html[data-pbare] .pi-cap{position:fixed;left:28px;right:28px;bottom:26px;z-index:42;min-height:0;padding:0 0 0 14px;border-left:3px solid var(--accent);font:600 22px/28px var(--display);color:var(--tx)}
html[data-pbare] .pi-cap.idle,html[data-pbare] .pi-cap:empty{display:none}
html[data-pbare] .pi-mk{left:18px;top:16px}
html[data-pbare] .pi .stp{right:18px;top:16px;height:24px}

/* sources: one numbered list on one tab, and only a number where a figure or a fact stands */
.sref{display:inline-flex;align-items:center;justify-content:center;min-width:16px;height:15px;margin-left:4px;padding:0 3px;border:1px solid var(--line2);border-radius:4px;background:none;color:var(--tx3);font:500 10px/13px var(--mono);vertical-align:super;cursor:pointer;transition:color 140ms var(--ease),border-color 140ms var(--ease)}
.sref:hover{color:var(--accent-ink);border-color:var(--accent-ink)}
.srcl{display:grid;gap:2px;margin-top:20px;max-width:920px}
.srcl li{display:grid;grid-template-columns:40px minmax(0,1fr);gap:12px;padding:10px 12px;border-radius:var(--r-ctl);font-size:14px;line-height:20px;overflow-wrap:anywhere}
.srcl .sn{font:500 13px/20px var(--mono);color:var(--accent-ink)}
.srcl li.hl{background:var(--raised);animation:srchl 1600ms var(--ease) 1 both}
@keyframes srchl{0%{box-shadow:inset 0 0 0 2px var(--accent-ink)}100%{box-shadow:inset 0 0 0 2px transparent}}
.wis{margin-top:36px;max-width:920px}
.wis h2{margin-bottom:8px;font-size:16px;line-height:24px;font-weight:500}
.wisv{margin-top:12px;font-size:13px;line-height:20px;color:var(--tx2)}
.wisv b{font-weight:500;color:var(--tx)}
.wisv .bl{margin-top:4px;gap:2px}
/* the first tab: thirty seconds to try it, and the words it uses */
.t30{margin-top:36px}
.t30 .hd2,.fob .hd2{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-bottom:12px}
.t30 h2,.glw h2{font-size:18px;line-height:26px;font-weight:600}
.t30c{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.t30b{display:flex;flex-direction:column;align-items:flex-start;gap:8px;min-width:0;padding:16px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh);text-align:left;transition:border-color 140ms var(--ease)}
.t30b:hover{border-color:var(--accent-ink)}
.t30t{font-size:15px;line-height:20px;font-weight:600}
.t30b p{font-size:13px;line-height:20px;color:var(--tx2)}
.t30f{display:grid;grid-template-columns:repeat(auto-fit,minmax(56px,1fr));gap:4px 12px;width:100%;margin-top:4px}
.t30f > span{display:flex;flex-direction:column;min-width:0}
.t30f b{font:500 24px/30px var(--mono);letter-spacing:-.02em}
.t30f span span{font-size:12px;line-height:16px;color:var(--tx3);overflow-wrap:anywhere}
.t30p{display:flex;align-items:center;gap:6px;margin-top:auto;padding-top:6px;font-size:13px;line-height:20px;color:var(--accent-ink)}
.glw{margin-top:36px}
.gls{display:grid;grid-template-columns:minmax(120px,max-content) minmax(0,1fr);gap:8px 24px;margin-top:12px;max-width:920px;font-size:14px;line-height:20px}
.gls dt{font-weight:600}
.gls dd{color:var(--tx2)}
/* claims: each sentence that compares, with what the page computed for it */
.clm{display:grid;gap:8px;margin-top:20px;max-width:920px}
.clm li{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;padding:10px 14px;border-left:2px solid var(--accent-ink);background:var(--card);font-size:14px;line-height:20px}
.clm .cv{font:400 12px/16px var(--mono);color:var(--tx3)}
/* the assumption switch, the state each table is judged in, what it changed, the open items */
.aswr{display:flex;align-items:center;gap:8px}
.asm{display:inline-flex;align-items:center;height:20px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font:400 11px/16px var(--mono);color:var(--tx3);white-space:nowrap}
.asm.on{border-color:var(--warn);color:var(--warn)}
.ft td.chg,.ft td.n.chg{box-shadow:inset 2px 0 0 var(--warn)}
.fob{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:24px;align-items:start;margin-top:24px}
.fob.one{grid-template-columns:minmax(0,1fr)}
.oi{padding:16px;border:1px solid var(--line2);border-radius:var(--r-card);background:var(--card)}
.oi .bl{margin-top:8px;gap:6px}
.oi .bl li{font-size:13px;line-height:20px}
/* the two phones: each with its own picker */
.cmpc .pvh .seg{flex-wrap:wrap;max-width:100%}
.cmpc .seg button{max-width:100%;overflow:hidden;text-overflow:ellipsis}
.pvn{display:flex;align-items:center;gap:10px;min-height:20px;margin-bottom:8px}
/* complexity and threats: rows of what is counted or feared, a column per way */
.cxt th small{display:block;font:400 11px/16px var(--mono);color:var(--tx3)}
.cxt td.n,.cxt th.w,.cxt td.w{font-family:var(--mono);text-align:right}
.cxt td.w,.cxt th.w{color:var(--tx3)}
.cxt tr.cxs td{background:var(--raised);font-weight:600}
.tht .thb{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;padding:0;border:0;background:none;text-align:left;font:inherit;color:var(--tx)}
.tht .thb .i{transition:transform 140ms var(--ease);color:var(--tx3)}
.tht .thb[aria-expanded="true"] .i{transform:rotate(90deg)}
.tvb{padding:0;border:0;background:none}
.tv{display:inline-flex;align-items:center;gap:6px;height:22px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font-size:12px;line-height:16px;white-space:nowrap}
.tv::before{content:"";flex:none;width:8px;height:8px;border-radius:50%;border:1.5px solid var(--tx3)}
.tv-holds::before{background:var(--pos);border-color:var(--pos)}
.tv-partial::before{background:linear-gradient(90deg,var(--warn) 50%,transparent 50%);border-color:var(--warn)}
.tv-fails::before{background:var(--neg);border-color:var(--neg)}
.tv-not-applicable{color:var(--tx3)}
.tht tr.thd td{background:var(--raised)}
.thx{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.thi{display:grid;gap:6px;padding:12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);font-size:13px;line-height:20px}
.thi.hit{border-color:var(--accent-ink)}
.thn{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.ths{color:var(--tx2)}
.ths .k{color:var(--tx3)}
.thp{margin-top:8px}
.thom{margin-top:20px;font-size:13px;line-height:20px;color:var(--tx2)}
.thom .bl{margin-top:6px}
html[data-pbare] .pi:not(.sel){display:none!important}
html[data-pbare] .cmpg .pi-stage{padding-top:0}
html[data-pbare] .cmpg .pi .stp{left:auto;right:18px;top:16px;height:24px;padding:0 10px;font-size:12px}
@media screen and (max-width:1100px){
 .demo{grid-template-columns:260px minmax(0,1fr) 300px}
 .brand span{display:none}
}
@media screen and (max-width:860px){
 .top{flex-wrap:wrap;gap:8px 12px;padding:8px 16px}
 .brand{flex:1 1 auto}
 .tools{flex:0 0 auto}
 .tools .xb{display:none}
 .tabs{order:3;flex:1 1 100%;overflow-x:auto;margin:0 -16px;padding:0 16px;scrollbar-width:none}
 .fixed{flex:1 1 100%;order:4;text-align:left}
 section[data-v="main"].on{display:block;height:auto;min-height:0}
 .demo{display:flex;flex-direction:column}
 .col{overflow:visible;padding:16px}
 .col-l,.col-r{border:0}
 .col-l{display:contents}
 .col-l .pick{order:1;padding:12px 16px 0;display:flex;gap:8px;overflow-x:auto;scrollbar-width:none}
 .col-l .pick .hd{display:none}
 .sc{flex:none;width:240px;margin:0;border-color:var(--line)}
 .col-c{order:2;padding:12px 16px 0}
 .col-r{order:3}
 .col-l .brief{order:4;margin:0 16px 32px}
 .stage{flex:none}
 .bt{grid-template-columns:minmax(0,1fr);padding:16px}
 .bt ul{grid-template-columns:minmax(0,1fr)}
 .devs{gap:12px;padding:12px}
 .view{padding:24px 16px 48px}
 .view h1{font-size:26px;line-height:32px}
 .duo,.ask{grid-template-columns:minmax(0,1fr)}
 .fig .n{font-size:40px;line-height:48px}
 .mx td:first-child{min-width:150px}
 .mx th:not(:first-child),.mx td:not(:first-child){width:auto;min-width:76px;padding:12px 8px}
 .dkt{padding:8px 16px;gap:8px 12px;flex-wrap:wrap}
 .dkt .eb{flex:1 1 100%;order:3}
 .dkt .ps{flex:1;order:1}
 .dkt .stamp,.dkt .ib{order:2}
 .pg{padding:24px 16px 32px}
 .pg h1{font-size:28px;line-height:34px}
 .pg.cover h1{font-size:38px;line-height:42px}
 .pg.cover.on{justify-content:flex-start}
 .pg{font-size:16px;line-height:24px}
 .ob .sd{font-size:18px;line-height:26px}
 .scr .wfh{--wfs:7px!important}
 .pg .lead{font-size:16px;line-height:24px}
 .ob{grid-template-columns:minmax(0,1fr)}
 .rm li{grid-template-columns:32px minmax(0,1fr)}
 .rm .er{grid-column:2}
 .pg th,.pg td{padding:10px 12px}
 .pg table{font-size:14px;line-height:20px}
 .dots{display:none}
 .ix{padding:16px}
 .scr{flex-basis:150px}
 .pvw{padding:20px 16px 48px}
 .pvw h1{font-size:24px;line-height:30px}
 .pbr{grid-template-columns:minmax(0,1fr)}
 .pbr h1{font-size:32px;line-height:38px}
 .pbr .lead{font-size:16px;line-height:24px}
 .refs{gap:12px;padding:16px 8px}
 .ref .wfh{--wfs:6.2px}
 .ref .wfh.f-desktop{--wfs:3.1px}
 .jg{grid-template-columns:minmax(0,1fr)}
 .jg > div:nth-child(even){border-left:0}
 .jg > div:nth-child(2){border-top:1px solid var(--line)}
 .pvg{grid-template-columns:minmax(0,1fr);grid-template-rows:none;gap:14px}
 .pvg > .pi,.pvg > .ctl,.pvg > .inf{grid-column:1;grid-row:auto}
 .pvg > .ctl .fbs,.ctl.row .fbs{display:flex;flex-wrap:nowrap;gap:6px;margin:0 -16px;padding:0 16px;overflow-x:auto;scrollbar-width:none}
 .pvg > .ctl .fb,.ctl.row .fb{flex:none;width:auto;white-space:nowrap}
 .pvg > .ctl .hd{display:none}
 .pp{gap:12px}
 .pi-stage,.cmpg .pi-stage{height:auto;min-height:0}
 .pi-cap{min-height:40px}
 .cmpg{gap:8px}
 .cmpg.f-desktop,.cmpg.f-panel{grid-template-columns:minmax(0,1fr)}
 .cmpc .pvh h2{font-size:13px;line-height:20px}
 .cmpg .pi-stage{padding-top:58px}
 .cmpg .pi-mk{left:6px;top:6px;max-width:calc(100% - 12px)}
 .cmpg .pi .stp{right:auto;left:6px;top:32px;height:20px;padding:0 6px;font-size:10px}
 .pi-mk > *{height:20px;padding:0 6px;font-size:11px}
 .ft td:first-child{width:auto;min-width:88px}
 .ft th,.ft td{padding:8px 10px}
 .rm.trl li{grid-template-columns:minmax(0,1fr)}
 .rm.trl .er{grid-column:1}
 .pvg.px{padding:8px}
 .fob{grid-template-columns:minmax(0,1fr)}
 .t30c{grid-template-columns:minmax(0,1fr)}
 .gls{grid-template-columns:minmax(0,1fr);gap:2px 0}
 .gls dd{margin-bottom:8px}
 .aswr .m{display:none}
 .tools{flex-wrap:wrap}
 .cxt th,.cxt td,.tht th,.tht td{padding:8px 6px}
 .thx{grid-template-columns:minmax(0,1fr)}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@page{size:A4 landscape;margin:12mm}
@media print{
 html,html[data-theme],html[data-neutral]{--sb:#fff!important;--bg:#fff!important;--card:#fff!important;--raised:#f4f4f5!important;--canvas:#fff!important;--txc:23,23,23!important;--tx:#171717!important;--tx2:#374151!important;--tx3:#4b5563!important;--sh:none!important;--accent-ink:#3f6212!important;--pos:#15803d!important;--neg:#b91c1c!important;--warn:#92400e!important;color-scheme:light}
 .top{position:static;min-height:0;padding:0 0 8px;border:0;zoom:.71}
 .tabs,.seg,.ib,.player,.dkn,.dkt,.ix,.nt,.cc{display:none!important}
 .pall{display:block!important;break-before:page;page-break-before:always}
 /* one view per sheet: each is laid out at a desktop width and scaled to the paper */
 section[data-v]{display:block!important;break-before:page;page-break-before:always;break-inside:avoid;zoom:.8}
 section[data-v]:first-of-type{break-before:auto;page-break-before:auto}
 section[data-v="main"],section[data-v="main"].on{display:block!important;width:1440px;height:auto;min-height:0;zoom:.71}
 .bt[hidden]{display:grid!important}
 .sc .sl[hidden]{display:flex!important}
 .demo{height:700px}
 .col{overflow:hidden}
 .sc:not([aria-current="true"]) .cx{display:none}
 .stage{background-image:none}
 .view{width:1240px;max-width:none;margin:0;padding:0}
 .tw{overflow:visible}
 /* one page per sheet, with the line that says where it sits */
 .deck{display:block;height:auto}
 .dkm{overflow:visible}
 .pg,.pg.on,.pg.cover.on{display:block!important;min-height:0;max-width:none;padding:0;zoom:.76;break-after:page;page-break-after:always;break-inside:avoid}
 .pg:last-child{break-after:auto;page-break-after:auto}
 .pgh{display:flex!important;margin-bottom:28px}
 .card,.ob,.rm li,tr,.scr,.dc{break-inside:avoid}
 /* a prototype on paper: every section, each device as it stands, the facts and the counts; no control */
 .pp.ctl,.pi-cap,.cur,.rip{display:none!important}
 .pvw{max-width:none;padding:0}
 .pi-stage{height:600px!important;max-height:none;background:none}
 .pvg{grid-template-columns:minmax(0,1fr) 420px}
 .pvg > .inf{grid-row:1 / span 2}
 .jg,.ref,.pi,.ft tr{break-inside:avoid}
 .tht tr.thd[hidden]{display:table-row!important}
 .sref{border:0;padding:0;min-width:0}
 h1,h2,h3{break-after:avoid}
}
__CSS__</style>
</head>
<body>
<div id="app"></div>
<noscript><p class="ns">This page draws its content with a script. Open it in a browser with scripts enabled.</p></noscript>
<script id="data" type="application/json">__DATA__</script>
<script id="assets" type="application/json">__ASSETS__</script>
<script>
(function(){
"use strict";
/* The data is read as text and drawn with createElement, textContent and setAttribute on names fixed here.
   Nothing from it becomes markup, a class name, a style rule or an address. Maps keyed by its ids have no prototype. */
var D = JSON.parse(document.getElementById("data").textContent);
var NS = "http://www.w3.org/2000/svg", root = document.documentElement, app = document.getElementById("app");
function arr(x){ return Array.isArray(x) ? x : []; }
function O(){ return Object.create(null); }
function own(o, k){ return o !== null && typeof o === "object" && Object.prototype.hasOwnProperty.call(o, k); }
function isRec(x){ return x !== null && typeof x === "object" && !Array.isArray(x); }
function rec(x){ return isRec(x) ? x : O(); }
function recs(x){ return arr(x).filter(isRec); }
function S(v){ return typeof v === "string" ? v : typeof v === "number" && isFinite(v) ? String(v) : ""; }
function N(v, d){ return typeof v === "number" && isFinite(v) ? v : d; }
function pick(list, v, d){ return typeof v === "string" && list.indexOf(v) >= 0 ? v : d; }
function clamp(v, a, b){ return Math.max(a, Math.min(b, v)); }
function el(tag, cls, text){
  var e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = S(text);
  return e;
}
function add(p){ for (var i = 1; i < arguments.length; i++) if (arguments[i]) p.appendChild(arguments[i]); return p; }
function sv(tag, cls, attrs){
  var e = document.createElementNS(NS, tag), k;
  if (cls) e.setAttribute("class", cls);
  if (attrs) for (k in attrs) if (own(attrs, k)) e.setAttribute(k, String(attrs[k]));
  return e;
}
function clear(e){ while (e.firstChild) e.removeChild(e.firstChild); }
function byId(list){ var m = O(); recs(list).forEach(function(x){ if (typeof x.id === "string") m[x.id] = x; }); return m; }
function btn(cls, label){ var b = el("button", cls); b.type = "button"; if (label) b.setAttribute("aria-label", label); return b; }
var LBL = rec(D.labels);
function T(s){ return own(LBL, s) && typeof LBL[s] === "string" ? LBL[s] : s; }
/* The words that say what is real (a status, a basis, the stamp of a feature that is not released, the tag of a
   rendering) are the page's own, in the language of the page. They are never read from the data, so no data file
   can turn "simulated" or "coming soon" into something softer. */
var OWN = {
  it: {"live": "in uso", "built": "costruito", "in test": "in test", "simulated": "simulato", "designed": "progettato", "planned": "pianificato", "estimate": "stima",
       "Everything shown is the target product, simulated.": "Tutto ciò che è mostrato è il prodotto obiettivo, simulato.", "Coming soon": "In arrivo", "Concept": "Concept", "Rendering": "Rendering",
       "in build": "in sviluppo", "merged": "integrato", "released": "rilasciato",
       "counted from the prototype": "contato dal prototipo", "decided elsewhere": "deciso altrove", "not applicable": "non applicabile",
       "holds": "regge", "holds in part": "regge in parte", "fails": "cede", "computed by the page": "calcolato dalla pagina"},
  de: {"live": "im Einsatz", "built": "gebaut", "in test": "im Test", "simulated": "simuliert", "designed": "entworfen", "planned": "geplant", "estimate": "Schätzung",
       "Everything shown is the target product, simulated.": "Alles Gezeigte ist das Zielprodukt, simuliert.", "Coming soon": "Demnächst", "Concept": "Konzept", "Rendering": "Rendering",
       "in build": "in Arbeit", "merged": "integriert", "released": "veröffentlicht",
       "counted from the prototype": "am Prototyp gezählt", "decided elsewhere": "anderswo entschieden", "not applicable": "nicht anwendbar",
       "holds": "hält", "holds in part": "hält teilweise", "fails": "versagt", "computed by the page": "von der Seite berechnet"},
  fr: {"live": "en service", "built": "construit", "in test": "en test", "simulated": "simulé", "designed": "conçu", "planned": "prévu", "estimate": "estimation",
       "Everything shown is the target product, simulated.": "Tout ce qui est montré est le produit cible, simulé.", "Coming soon": "Bientôt", "Concept": "Concept", "Rendering": "Rendu",
       "in build": "en développement", "merged": "intégré", "released": "publié",
       "counted from the prototype": "compté sur le prototype", "decided elsewhere": "décidé ailleurs", "not applicable": "sans objet",
       "holds": "tient", "holds in part": "tient en partie", "fails": "cède", "computed by the page": "calculé par la page"},
  es: {"live": "en uso", "built": "construido", "in test": "en pruebas", "simulated": "simulado", "designed": "diseñado", "planned": "planificado", "estimate": "estimación",
       "Everything shown is the target product, simulated.": "Todo lo mostrado es el producto objetivo, simulado.", "Coming soon": "Próximamente", "Concept": "Concepto", "Rendering": "Render",
       "in build": "en desarrollo", "merged": "integrado", "released": "publicado",
       "counted from the prototype": "contado en el prototipo", "decided elsewhere": "decidido en otro lugar", "not applicable": "no aplicable",
       "holds": "resiste", "holds in part": "resiste en parte", "fails": "falla", "computed by the page": "calculado por la página"},
  pt: {"live": "em uso", "built": "construído", "in test": "em teste", "simulated": "simulado", "designed": "desenhado", "planned": "planeado", "estimate": "estimativa",
       "Everything shown is the target product, simulated.": "Tudo o que é mostrado é o produto alvo, simulado.", "Coming soon": "Em breve", "Concept": "Conceito", "Rendering": "Render",
       "in build": "em desenvolvimento", "merged": "integrado", "released": "publicado",
       "counted from the prototype": "contado no protótipo", "decided elsewhere": "decidido noutro lugar", "not applicable": "não aplicável",
       "holds": "resiste", "holds in part": "resiste em parte", "fails": "falha", "computed by the page": "calculado pela página"}
};
var LANG = pick(["it","de","fr","es","pt"], S(D.lang).slice(0, 2), "en");
function W(s){ var t = own(OWN, LANG) ? OWN[LANG] : null; return t && own(t, s) ? t[s] : s; }

/* The images of the page. The builder embedded each from the bytes of a file it checked; the data only names it.
   An image is shown only if it is a data URI of one of three image types, and nothing else is ever put in a src. */
var A = (function(){ var e = document.getElementById("assets"), o = null; try { o = JSON.parse(e ? e.textContent : "{}"); } catch (x) {} return rec(o); })();
var URI = /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+\/]+={0,2}$/, ASSETS = byId(D.assets), AKINDS = ["design frame","build screenshot","rendering","photo"];
function assetOf(id){
  var a = typeof id === "string" ? ASSETS[id] : null, f = a && own(A, id) ? rec(A[id]) : null;
  return a ? {a: a, uri: f && typeof f.uri === "string" && URI.test(f.uri) ? f.uri : null, w: f ? clamp(N(f.w, 4), 1, 8000) : 4, h: f ? clamp(N(f.h, 3), 1, 8000) : 3} : null;
}
/* Every image is loaded and decoded once before the page says it is ready, and kept: a frame drawn later shows its
   image at once, so a frame asked for at a time never depends on how long the browser took to decode. */
var PENDING = 0, KEPT = [];
(function(){
  var id, u, im;
  function done(){ PENDING--; }
  for (id in A) if (own(A, id)){
    u = rec(A[id]).uri;
    if (typeof u !== "string" || !URI.test(u)) continue;
    im = new window.Image(); im.setAttribute("decoding", "sync"); im.setAttribute("src", u); KEPT.push(im); PENDING++;
    if (typeof im.decode === "function") im.decode().then(done, done); else { im.onload = done; im.onerror = done; }
  }
})();
function provText(a){ var k = pick(AKINDS, a.kind, "photo"); return (k === "rendering" ? W("Rendering") : T(k)) + " · " + S(a.source) + " · " + S(a.captured); }
function picture(b, reg){                              /* an image block: the image, its regions, where it came from */
  var m = assetOf(b.asset), box = el("div", "wim"), a = m ? m.a : O(), img;
  if (m && m.uri){
    img = IMGPOOL ? IMGPOOL(b.asset, null) : null;                     /* a prototype redraws its screen often: it keeps its image elements and moves them */
    if (!img){
      img = el("img"); img.setAttribute("alt", S(a.alt)); img.setAttribute("draggable", "false"); img.setAttribute("decoding", "sync"); img.setAttribute("src", m.uri);
      if (IMGPOOL) IMGPOOL(b.asset, img);
    }
    box.appendChild(img);
  }
  else box.appendChild(el("div", "wim0", S(a.alt)));
  if (!m) return box;
  box.style.aspectRatio = m.w + " / " + m.h;
  recs(b.regions).slice(0, 16).forEach(function(r){
    var e = el("div", "wrg"), x = clamp(N(r.x, 0), 0, 100), y = clamp(N(r.y, 0), 0, 100);
    if (typeof r.id !== "string") return;
    e.style.left = x + "%"; e.style.top = y + "%"; e.style.width = clamp(N(r.w, 0), 0, 100 - x) + "%"; e.style.height = clamp(N(r.h, 0), 0, 100 - y) + "%";
    if (hexOf(r.paper)) e.style.setProperty("--paper", r.paper);
    if (hexOf(r.ink)) e.style.setProperty("--ink", r.ink);
    box.appendChild(e);
    if (typeof b.id === "string" && reg) reg[b.id + "\u0000" + r.id] = e;
  });
  if (a.kind === "rendering") box.appendChild(el("span", "pv fix", W("Rendering")));
  box.appendChild(el("span", "pv", provText(a)));
  return box;
}
var STATUSES = ["live","built","in test","simulated","designed","planned"], TONES = ["ok","warn","stop","info","dim"], VERD = ["ok","warn","stop","info"];
var REDUCED = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var ICONS = {play:"M5 3.5v9l7.5-4.5z", pause:"M5.5 3.5v9M10.5 3.5v9", restart:"M3.2 8a4.8 4.8 0 1 0 1.5-3.5M3 2.8v2.9h2.9", prev:"M10 3.5 5.5 8l4.5 4.5", next:"M6 3.5 10.5 8 6 12.5",
  yes:"M3.5 8.5l3 3 6-7", no:"M4 4l8 8M12 4l-8 8", warn:"M8 3.5v5.5M8 12v.4", dot:"M8 7.6v.8", list:"M3 4.5h10M3 8h10M3 11.5h10",
  sun:"M8 5.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6zM8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1",
  moon:"M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5z", tour:"M2.5 4v8l5-4zM8.5 4v8l5-4z", note:"M4 2.8h8v10.4H4zM6.2 6h3.6M6.2 8.2h3.6M6.2 10.4h2",
  info:"M8 2.8a5.2 5.2 0 1 0 0 10.4A5.2 5.2 0 0 0 8 2.8zM8 7.4v3.4M8 5.2v.4",
  stop:"M4.5 4.5h7v7h-7z", expand:"M3 6.2V3h3.2M13 6.2V3H9.8M3 9.8V13h3.2M13 9.8V13H9.8", tap:"M8 5.6a2.4 2.4 0 1 0 0 4.8 2.4 2.4 0 0 0 0-4.8zM8 2.4a5.6 5.6 0 1 0 0 11.2A5.6 5.6 0 0 0 8 2.4z"};
function icon(name){ var s = sv("svg", "i", {viewBox:"0 0 16 16", "aria-hidden":"true"}); s.appendChild(sv("path", null, {d: ICONS[name]})); return s; }
function status(s){
  s = pick(STATUSES, s, null);
  if (!s) return null;
  return add(el("span", "st st-" + s.replace(" ", "-")), el("i"), el("span", null, W(s)));
}
function chip(text, tone){ return el("span", "chip t-" + pick(TONES, tone, "dim"), text); }
function basisTag(o){ var b = pick(["estimate","simulated"], rec(o).basis, null); return b ? el("span", "tag q", W(b)) : null; }
/* ---- sources: one numbered list on one tab, and only a number where a figure or a fact stands. The list is every
   source the data names, numbered in the order the data names them (the builder numbers them the same way); the
   number is a button that opens the list at that line. An estimate says so where it stands ---- */
var SRC = (function(){
  var list = [], at = O(), skip = ["assets","theme","feature","labels"];
  (function walk(x, d){
    var k;
    if (d > 16) return;
    if (Array.isArray(x)){ x.forEach(function(y){ walk(y, d + 1); }); return; }
    if (!isRec(x)) return;
    if (typeof x.source === "string"){
      k = x.source + "\u0000" + (typeof x.checked === "string" ? x.checked : "");
      if (!own(at, k)){ list.push({source: x.source, checked: typeof x.checked === "string" ? x.checked : ""}); at[k] = list.length; }
    }
    for (k in x) if (own(x, k) && skip.indexOf(k) < 0) walk(x[k], d + 1);
  })(D, 0);
  return {list: list, at: at, els: [], go: null};
})();
function srcLine(o){
  o = rec(o);
  var b = pick(["estimate","simulated"], o.basis, null), k, n, e;
  if (typeof o.source === "string"){
    k = o.source + "\u0000" + (typeof o.checked === "string" ? o.checked : ""); n = own(SRC.at, k) ? SRC.at[k] : 0;
    if (!n) return null;
    e = btn("sref", T("Source") + " " + n); e.textContent = String(n);
    e.addEventListener("click", function(ev){ ev.stopPropagation(); if (SRC.go) SRC.go(n); });
    return e;
  }
  return b ? el("span", "tag q", W(b)) : null;
}
function sourceList(){                                 /* the one numbered list: what was read, and when */
  var ol = el("ol", "srcl");
  SRC.els = [];
  SRC.list.forEach(function(x, i){
    var li = add(el("li"), el("span", "sn", String(i + 1)), add(el("span"), el("span", null, x.source), x.checked ? el("span", "m", " · " + T("checked") + " " + x.checked) : null));
    ol.appendChild(li); SRC.els.push(li);
  });
  return ol;
}
function flashSrc(n){
  var e = SRC.els[n - 1];
  if (!e) return;
  try { e.scrollIntoView({block: "center"}); } catch (x) {}
  e.classList.remove("hl"); void e.offsetWidth; e.classList.add("hl");
}
function onSrc(e, o){ var x = srcLine(o); if (e && x) e.appendChild(x); return e; }
var FAST = 1;                                          /* quality checks only: window.productDemo.fast(true) runs every clock this many times faster, and changes no frame */
function setFast(on){ FAST = on === true ? 24 : 1; return FAST > 1; }
function bullets(items, cls){ var u = el("ul", "bl" + (cls ? " " + cls : "")); arr(items).forEach(function(x){ if (typeof x === "string") u.appendChild(el("li", null, x)); }); return u; }

/* ---- theme: dark, light or the system's, kept in a variable and nowhere else. A product's own tokens may skin
   the page: each value was checked when the page was built, is checked again here, and goes to one of a fixed
   list of variables ---- */
var THEME = rec(D.theme), HEX = /^#[0-9a-fA-F]{6}$/, FONTS = /^[A-Za-z0-9 ,'"-]{1,120}$/;
var mode = pick(["dark","light","auto"], THEME.mode, "dark"), ramp = pick(["graphite","warm","ink"], THEME.neutral, "graphite");
var SURFACE = {graphite:{dark:"#19191b", light:"#ffffff"}, warm:{dark:"#1c1a18", light:"#fdfbf7"}, ink:{dark:"#11141c", light:"#ffffff"}};
var darkQ = typeof window.matchMedia === "function" ? window.matchMedia("(prefers-color-scheme: dark)") : null, printing = false, themeBtn = null;
function hexOf(v){ return typeof v === "string" && HEX.test(v) ? v : null; }
function rgb(h){ return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
function toHex(c){ return "#" + c.map(function(v){ v = clamp(Math.round(v), 0, 255); return (v < 16 ? "0" : "") + v.toString(16); }).join(""); }
function lum(c){ var a = c.map(function(v){ v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * a[0] + .7152 * a[1] + .0722 * a[2]; }
function contrast(a, b){ var x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }
function legible(h, surface, min){                  /* a colour moved toward white or black until it reads on its surface */
  var c = rgb(h), s = rgb(surface), to = lum(s) < .4 ? 255 : 0, i;
  for (i = 0; i < 24 && contrast(c, s) < min; i++) c = c.map(function(v){ return v + (to - v) * .12; });
  return toHex(c);
}
function resolved(){ return printing ? "light" : mode === "auto" ? (darkQ && !darkQ.matches ? "light" : "dark") : mode; }
function applyTheme(){
  var t = resolved(), st = root.style, accent = hexOf(THEME.accent), on = hexOf(THEME.accent_ink);
  root.setAttribute("data-theme", t); root.setAttribute("data-neutral", ramp);
  if (accent){
    st.setProperty("--accent", accent);
    st.setProperty("--accent-ink", legible(accent, SURFACE[ramp][t], 4.5));
    st.setProperty("--accent-on", on || (contrast(rgb(accent), [20, 20, 21]) >= contrast(rgb(accent), [255, 255, 255]) ? "#141415" : "#ffffff"));
  }
  var sf = hexOf(THEME.surface), c, dk;
  if (sf && D.mode !== "prototype"){                  /* a screen wears the product's own surface, whatever the page around it does; a prototype dresses each variant in its own box */
    c = rgb(sf); dk = lum(c) < .4;
    st.setProperty("--wf-card", sf); st.setProperty("--wf-raised", toHex(c.map(function(v){ return v + ((dk ? 255 : 0) - v) * .07; })));
    st.setProperty("--wf-tx", dk ? "#f2f2f2" : "#171717"); st.setProperty("--wf-tx2", dk ? "#b4b4b8" : "#525252"); st.setProperty("--wf-tx3", dk ? "#8e8e94" : "#737373");
    st.setProperty("--wf-txc", dk ? "242,242,242" : "23,23,23"); st.setProperty("--wf-ink", legible(accent || (dk ? "#c6f24e" : "#4d7c0f"), sf, 3.2));
    root.setAttribute("data-skin", "1");
  }
  if (themeBtn){ clear(themeBtn); themeBtn.appendChild(icon(t === "dark" ? "sun" : "moon")); themeBtn.setAttribute("aria-label", T(t === "dark" ? "Light" : "Dark")); }
  SKINS.forEach(function(f){ f(); });
}
function themeButton(){
  themeBtn = btn("ib");
  themeBtn.addEventListener("click", function(){ mode = resolved() === "dark" ? "light" : "dark"; applyTheme(); });
  return themeBtn;
}
(function(){
  var st = root.style, r = THEME.radius;
  if (typeof THEME.font === "string" && FONTS.test(THEME.font)) st.setProperty("--font", THEME.font + ", ui-sans-serif, system-ui, sans-serif");
  if (typeof THEME.mono === "string" && FONTS.test(THEME.mono)) st.setProperty("--mono", THEME.mono + ", ui-monospace, monospace");
  if (typeof r === "number" && isFinite(r) && r >= 0 && r <= 20){
    r = Math.round(r);
    st.setProperty("--r-card", r + "px"); st.setProperty("--r-ctl", Math.round(r * 2 / 3) + "px"); st.setProperty("--r-tag", Math.round(r / 2) + "px");
  }
  var rr = rec(THEME.radii);
  if (typeof THEME.display === "string" && FONTS.test(THEME.display)) st.setProperty("--display", THEME.display + ", ui-sans-serif, system-ui, sans-serif");
  ["button", "card", "input", "chip", "modal", "toast"].forEach(function(k){
    if (own(rr, k) && typeof rr[k] === "number" && isFinite(rr[k]) && rr[k] >= 0 && rr[k] <= 40) st.setProperty("--rb-" + k, (rr[k] / 14).toFixed(3) + "em");
  });
  root.setAttribute("data-fid", D.mode === "prototype" ? "wireframe" : pick(["wireframe","styled","captured"], D.fidelity, "wireframe"));
  if (darkQ && typeof darkQ.addEventListener === "function") darkQ.addEventListener("change", applyTheme);
  window.addEventListener("beforeprint", function(){ printing = true; applyTheme(); });
  window.addEventListener("afterprint", function(){ printing = false; applyTheme(); });
})();

/* ---- wireframes: a device frame and a closed set of blocks. Text where the data gives it, grey bars where it
   does not; any block may be the accent or dimmed. `seen` holds the overlays already on screen, so they do not
   animate in twice ---- */
var BLOCKS = ["bar","title","text","list","card","button","chips","input","toggle","figure","chart","tabs","toast","modal","image"], FRAMES = ["phone","desktop","panel"];
function tone(b){ return b.tone === "accent" ? " is-accent" : b.tone === "dim" ? " is-dim" : ""; }
function lines(n){ var w = el("div", "wl"), i; for (i = 0; i < n; i++) w.appendChild(el("i")); return w; }
function items(e, b){
  var list = Array.isArray(b.items) ? b.items.slice(0, 6) : [], n = list.length || clamp(Math.round(N(b.count, 0)), 0, 6), active = Math.round(N(b.active, -1)), i;
  for (i = 0; i < n; i++) e.appendChild(el("span", i === active ? "on" : null, typeof list[i] === "string" ? list[i] : null));
}
function chart(b){
  var vals = arr(b.values).filter(function(v){ return typeof v === "number" && isFinite(v) && v >= 0; }).slice(0, 24), n = vals.length, max = Math.max.apply(null, vals.concat([1e-9]));
  var s = sv("svg", null, {viewBox:"0 0 100 40", preserveAspectRatio:"none", "aria-hidden":"true"}), w = 100 / Math.max(n, 1), pts = [];
  vals.forEach(function(v, i){
    var h = Math.max(1, v / max * 38);
    if (b.kind === "line") pts.push((i * (100 / Math.max(n - 1, 1))).toFixed(2) + "," + (40 - h).toFixed(2));
    else s.appendChild(sv("rect", null, {x:(i * w + w * .15).toFixed(2), y:(40 - h).toFixed(2), width:(w * .7).toFixed(2), height:h.toFixed(2), rx:1}));
  });
  if (b.kind === "line") s.appendChild(sv("polyline", null, {points: pts.join(" ")}));
  return s;
}
function block(b, reg, nested){
  var t = pick(BLOCKS, b.type, null), e, m, h;
  if (!t || b.hidden === true || (t === "image" && nested)) return null;
  e = el("div", "wb wb-" + t + tone(b));
  if (t === "bar"){
    m = b.back === true ? el("i", "wg-back") : null; h = typeof b.action === "string" ? el("span", "wact", b.action) : null;
    add(e, m, typeof b.title === "string" ? el("b", null, b.title) : el("i", "wbar"), h);
    if (typeof b.id === "string" && reg){ if (m) reg[b.id + "\u0001b"] = m; if (h) reg[b.id + "\u0001a"] = h; }
  } else if (t === "title"){
    add(e, typeof b.text === "string" ? el("b", null, b.text) : el("i", "wbar w60"), typeof b.sub === "string" ? el("span", null, b.sub) : null);
  } else if (t === "text"){
    e.appendChild(typeof b.text === "string" ? el("p", null, b.text) : lines(clamp(Math.round(N(b.lines, 2)), 1, 6)));
  } else if (t === "list"){
    recs(b.rows).slice(0, 8).forEach(function(r, i){
      var row = el("div", "wrow" + tone(r)), mid = el("div", "wrm");
      if (typeof b.id === "string" && reg) reg[b.id + "\u0001r" + i] = row;
      add(mid, typeof r.title === "string" ? el("b", null, r.title) : el("i", "wbar w60"), typeof r.sub === "string" ? el("span", null, r.sub) : typeof r.title === "string" ? null : el("i", "wbar"));
      add(e, add(row, r.avatar === true ? el("i", "wav") : null, mid, typeof r.amount === "string" ? el("span", "wamt", r.amount) : null));
    });
  } else if (t === "card"){
    add(e, typeof b.title === "string" ? el("b", null, b.title) : null, typeof b.text === "string" ? el("p", null, b.text) : null);
    if (!nested) recs(b.blocks).slice(0, 8).forEach(function(x){ add(e, block(x, reg, true)); });
    if (!e.firstChild) e.appendChild(lines(2));
  } else if (t === "button"){
    if (typeof b.label === "string") e.textContent = b.label; else e.appendChild(el("i", "wbar w40"));
    if (b.kind === "ghost") e.classList.add("ghost");
  } else if (t === "chips" || t === "tabs"){
    items(e, b);
    if (typeof b.id === "string" && reg) for (h = 0; h < e.children.length; h++) reg[b.id + "\u0001i" + h] = e.children[h];
  } else if (t === "input"){
    m = typeof b.value === "string"; h = el("div", m ? null : "ph", m ? b.value : S(b.placeholder));
    add(e, typeof b.label === "string" ? el("span", null, b.label) : null, h);
    if (typeof b.id === "string" && reg) reg[b.id + "\u0000"] = h;               /* where typed text goes */
  } else if (t === "toggle"){
    add(e, typeof b.label === "string" ? el("span", null, b.label) : el("i", "wbar w40"), el("i", "wsw" + (b.on === true ? " on" : "")));
  } else if (t === "figure"){
    add(e, el("b", null, b.value), typeof b.label === "string" ? el("span", null, b.label) : null);
  } else if (t === "chart"){
    add(e, chart(b), typeof b.label === "string" ? el("span", null, b.label) : null);
  } else if (t === "toast"){
    e.textContent = S(b.text);
    e.classList.add("r-" + pick(VERD, b.result, "info"));
  } else if (t === "modal"){
    add(e, el("b", null, b.title), typeof b.text === "string" ? el("p", null, b.text) : null);
    m = el("div", "wma");
    arr(b.actions).slice(0, 2).forEach(function(x, i){ if (typeof x !== "string") return; m.appendChild(el("span", null, x)); if (typeof b.id === "string" && reg) reg[b.id + "\u0001i" + i] = m.lastChild; });
    if (m.firstChild) e.appendChild(m);
  } else if (t === "image"){
    if (b.fill === true) e.classList.add("full");
    e.appendChild(picture(b, reg));
  }
  if (typeof b.id === "string" && reg) reg[b.id] = e;
  return e;
}
function wire(frame, blocks, seen){
  frame = pick(FRAMES, frame, "phone");
  var list = recs(blocks).slice(0, 16), full = null, f, reg = O(), scr = el("div", "wf-scr"), inner = el("div", "wf-in"), body = el("div", "wf-body"), over = el("div", "wf-over"), foot = null, now = O(), em = null, m, ratio;
  list.forEach(function(b){ if (!full && b.type === "image" && b.fill === true && b.hidden !== true) full = b; });
  f = el("div", "wf wf-" + frame + (full ? " wf-fill" : ""));
  if (frame === "desktop") f.appendChild(add(el("div", "wf-chrome"), el("i"), el("i"), el("i"), el("span")));
  if (frame === "phone" && !full) f.appendChild(el("div", "wf-ear"));
  list.forEach(function(b, i){
    var e = block(b, reg, false), key = typeof b.id === "string" ? b.id : "#" + i;
    if (!e) return;
    if (b === full) inner.appendChild(e);
    else if (b.type === "toast" || b.type === "modal"){
      now[key] = 1;
      if (seen && !seen[key]) e.classList.add("enter");
      if (b.type === "modal") over.classList.add("scrim");
      over.appendChild(e);
    } else if (full) return;
    else if (b.type === "tabs") foot = e;
    else body.appendChild(e);
  });
  if (full){                                          /* a screen that is one image: the frame takes the proportions of the image, so a region is where it says */
    m = assetOf(full.asset); ratio = m ? clamp(m.h / m.w, .3, 2.4) : 1.5;
    em = frame === "phone" ? [23, 1.1 + 21.9 * ratio] : frame === "desktop" ? [50, 2.6 + 49.9 * ratio] : [28, 1.1 + 26.9 * ratio];
    f.style.height = em[1].toFixed(3) + "em";
  } else add(inner, body, foot);
  add(f, add(scr, inner), over.firstChild ? over : null);
  return {el: f, reg: reg, over: now, em: em, scr: scr, inner: inner};
}

/* ---- boxes and labelled links, on a small grid. Drawn once and laid out to the width it is given: on a narrow
   page the grid turns, columns become rows. Live, a link takes the result of the hop that crossed it and a dot
   travels along it; the position of the dot is a function of the time, so scrubbing shows it too ---- */
function diagram(def, live){
  var nodes = recs(def.nodes).slice(0, 14), host = el("div", "dg"), g = sv("svg", null, {"aria-hidden":"true"}), ne = O(), le = [], twin = O(), dots = [], cols = 1, rows = 1, NH = 52;
  host.appendChild(g);
  nodes.forEach(function(n){
    if (typeof n.id !== "string" || ne[n.id]) return;
    var c = clamp(Math.round(N(n.col, 0)), 0, 5), r = clamp(Math.round(N(n.row, 0)), 0, 3), d = el("div", "dn" + (n.emphasis === true ? " em" : ""));
    cols = Math.max(cols, c + 1); rows = Math.max(rows, r + 1);
    host.appendChild(add(d, el("b", null, n.label), typeof n.sub === "string" ? el("span", null, n.sub) : null));
    ne[n.id] = {el: d, c: c, r: r, em: n.emphasis === true, x: 0, y: 0};
  });
  recs(def.links).slice(0, 24).forEach(function(k){
    if (typeof k.from !== "string" || typeof k.to !== "string" || !ne[k.from] || !ne[k.to] || k.from === k.to) return;
    var o = {k: k, a: ne[k.from], b: ne[k.to], line: sv("path", "dk"), head: sv("path", "dh"), lab: el("div", "dl"), p: [0, 0, 0, 0]};
    add(g, o.line, o.head); host.appendChild(o.lab); le.push(o); twin[k.from + "\u0000" + k.to] = 1;
  });
  function label(o, hop){
    var r = hop ? pick(VERD, hop.result, "info") : null, text = hop && typeof hop.note === "string" ? hop.note : S(o.k.label);
    o.line.setAttribute("class", "dk" + (r ? " r-" + r : "")); o.head.setAttribute("class", "dh" + (r ? " r-" + r : ""));
    clear(o.lab); o.lab.className = "dl" + (r ? " on r-" + r : "") + (o.side || ""); o.lab.hidden = !text && !r;
    add(o.lab, r ? icon(r === "ok" ? "yes" : r === "stop" ? "no" : r === "warn" ? "warn" : "dot") : null, text ? el("span", null, text) : null);
  }
  le.forEach(function(o){ label(o, null); });
  function layout(W, H){
    W = W || host.clientWidth;
    if (!W) return;
    var turn = W / cols < 132, C = turn ? rows : cols, R = turn ? cols : rows, cw = W / C, nw = Math.min(188, cw - (turn ? 16 : 22));
    var ch = H ? Math.min(H / R, 168) : (turn ? 108 : 132), top = H ? (H - ch * R) / 2 : 0, id, n;
    if (!H) host.style.height = Math.round(ch * R) + "px";
    for (id in ne){
      n = ne[id];
      n.x = ((turn ? n.r : n.c) + .5) * cw; n.y = top + ((turn ? n.c : n.r) + .5) * ch;
      n.el.style.width = nw + "px"; n.el.style.height = NH + "px"; n.el.style.left = (n.x - nw / 2) + "px"; n.el.style.top = (n.y - NH / 2) + "px";
    }
    le.forEach(function(o){
      var dx = o.b.x - o.a.x, dy = o.b.y - o.a.y, len = Math.sqrt(dx * dx + dy * dy) || 1, ux = dx / len, uy = dy / len, lx = uy, ly = -ux;
      var both = twin[o.k.to + "\u0000" + o.k.from] === 1, off = both ? 7 : 0, k = Math.min(nw / 2 / Math.abs(dx || 1e-9), NH / 2 / Math.abs(dy || 1e-9));
      var x1 = o.a.x + dx * k + lx * off, y1 = o.a.y + dy * k + ly * off, x2 = o.b.x - dx * k + lx * off - ux * 3, y2 = o.b.y - dy * k + ly * off - uy * 3;
      var gap = Math.sqrt((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1)), flat = Math.abs(uy) < .2, tight = flat && gap < 96, lift = tight ? NH / 2 + 12 : both ? 13 : 0;
      o.p = [x1, y1, x2, y2];
      o.line.setAttribute("d", "M" + x1.toFixed(1) + " " + y1.toFixed(1) + "L" + (x2 - ux * 5).toFixed(1) + " " + (y2 - uy * 5).toFixed(1));
      o.head.setAttribute("d", "M" + x2.toFixed(1) + " " + y2.toFixed(1) + "L" + (x2 - ux * 8 + lx * 4).toFixed(1) + " " + (y2 - uy * 8 + ly * 4).toFixed(1) + "L" + (x2 - ux * 8 - lx * 4).toFixed(1) + " " + (y2 - uy * 8 - ly * 4).toFixed(1) + "Z");
      var beside = both && !flat;                    /* two links between the same boxes, one above the other: both labels to the right, stacked */
      o.side = beside ? " sr" : "";
      o.lab.className = o.lab.className.replace(" sr", "") + o.side;
      o.lab.style.left = (beside ? Math.max(o.a.x, o.b.x) + 14 : (x1 + x2) / 2 + lx * lift).toFixed(1) + "px";
      o.lab.style.top = (beside ? (y1 + y2) / 2 + (lx > 0 ? -9 : 9) : (y1 + y2) / 2 + ly * lift).toFixed(1) + "px";
      o.lab.style.maxWidth = (tight ? Math.max(cw - 8, 60) : flat ? Math.max(gap - 12, 60) : 150) + "px";
    });
  }
  function paint(st){                                 /* st: links and nodes, each a map from an id of the definition */
    le.forEach(function(o){ label(o, typeof o.k.id === "string" && st.links[o.k.id] ? st.links[o.k.id] : null); });
    var id, n, s, old;
    for (id in ne){
      n = ne[id]; s = st.nodes[id]; old = n.el.querySelector(".ds");
      if (old) n.el.removeChild(old);
      n.el.className = "dn" + (n.em ? " em" : "") + (s && pick(TONES, s.tone, null) ? " t-" + s.tone : "");
      if (s && typeof s.state === "string") n.el.appendChild(el("span", "ds", s.state));
    }
  }
  function frame(time, hops){                         /* a dot per hop of the step just applied, for under a second */
    var used = 0;
    if (!REDUCED) arr(hops).forEach(function(h){
      var p = (time - h.t) / .9, o = null, i, q, c;
      for (i = 0; i < le.length; i++) if (le[i].k.id === h.link) o = le[i];
      if (!o || p < 0 || p >= 1) return;
      q = 1 - Math.pow(1 - p, 3);
      c = dots[used] || (dots[used] = g.appendChild(sv("circle", "dm", {r: 4})));
      c.setAttribute("cx", (o.p[0] + (o.p[2] - o.p[0]) * q).toFixed(1)); c.setAttribute("cy", (o.p[1] + (o.p[3] - o.p[1]) * q).toFixed(1));
      used++;
    });
    while (dots.length > used) g.removeChild(dots.pop());
  }
  return {el: host, layout: layout, paint: paint, frame: frame, height: function(W){ return W / cols < 132 ? cols * 108 : Math.max(rows * 132, 300); },
          node: function(id){ return ne[id] ? ne[id].el : null; }};
}

/* ---- the map stage: a plane with zones, paths and sites, and actors whose position is a function of the time.
   Each actor has keyframes, one per step that places it; between two it moves in a straight line, or along a
   path when both name the same one ---- */
function mapStage(host, def){
  var PW = clamp(N(def.width, 100), 10, 2000), PH = clamp(N(def.height, 60), 10, 2000), g = sv("svg", null, {role:"img"}), s = 1, ox = 0, oy = 0, vw = 0, vh = 0;
  var zones = O(), paths = O(), actors = O(), sites = [], kf = O(), notes = [], gZ = sv("g"), gP = sv("g"), gS = sv("g"), gN = sv("g"), gA = sv("g"), lastT = 0, seen = O(), GLYPH = ["circle","square","triangle","diamond"];
  add(g, gZ, gP, gS, gA, gN); host.appendChild(g);
  function pts(list){ return arr(list).filter(function(q){ return Array.isArray(q) && q.length === 2 && typeof q[0] === "number" && typeof q[1] === "number" && isFinite(q[0]) && isFinite(q[1]); }).slice(0, 24); }
  recs(def.zones).slice(0, 12).forEach(function(z){
    if (typeof z.id !== "string") return;
    var o = {z: z, r: sv("rect", "mz", {rx: 6}), t: sv("text", "mzl")};
    o.t.textContent = S(z.label); add(gZ, o.r, o.t); zones[z.id] = o;
  });
  recs(def.paths).slice(0, 16).forEach(function(p){
    if (typeof p.id !== "string") return;
    var o = {pts: pts(p.points), l: sv("polyline", "mp")};
    if (o.pts.length > 1){ gP.appendChild(o.l); paths[p.id] = o; }
  });
  recs(def.sites).slice(0, 16).forEach(function(x){
    var o = {x: x, r: sv("rect", "ms", {width: 8, height: 8, rx: 1.5}), t: sv("text", "msl")};
    o.t.textContent = S(x.label); add(gS, o.r, o.t); sites.push(o);
  });
  recs(def.actors).slice(0, 24).forEach(function(a){
    if (typeof a.id !== "string" || actors[a.id]) return;
    var k = pick(GLYPH, a.shape, "circle"), grp = sv("g", "ma"), t = sv("text", "mal", {x: 11, y: 4});
    var shape = k === "square" ? sv("rect", "g", {x: -5, y: -5, width: 10, height: 10, rx: 1.5}) : k === "triangle" ? sv("path", "g", {d: "M0 -6.5 6 4.5 -6 4.5Z"})
      : k === "diamond" ? sv("path", "g", {d: "M0 -6.5 6.5 0 0 6.5 -6.5 0Z"}) : sv("circle", "g", {r: 5.5});
    t.textContent = S(a.label);
    gA.appendChild(add(grp, sv("circle", "f", {r: 11}), shape, t));
    actors[a.id] = {a: a, g: grp, s: shape, x: 0, y: 0};
  });
  function along(p, f){
    var i, total = 0, seg = [], d, want;
    for (i = 1; i < p.length; i++){ d = Math.sqrt(Math.pow(p[i][0] - p[i - 1][0], 2) + Math.pow(p[i][1] - p[i - 1][1], 2)); seg.push(d); total += d; }
    want = clamp(f, 0, 1) * total;
    for (i = 0; i < seg.length; i++){
      if (want <= seg[i] || i === seg.length - 1){ d = seg[i] ? clamp(want / seg[i], 0, 1) : 0; return [p[i][0] + (p[i + 1][0] - p[i][0]) * d, p[i][1] + (p[i + 1][1] - p[i][1]) * d]; }
      want -= seg[i];
    }
    return p[0];
  }
  function onPath(k){ return typeof k.path === "string" && paths[k.path] ? paths[k.path] : null; }
  function place(k){ var p = onPath(k); return p ? along(p.pts, N(k.at, 0)) : [clamp(N(k.x, 0), 0, PW), clamp(N(k.y, 0), 0, PH)]; }
  function posAt(id, time){
    var list = kf[id], i = 0, a, b, p, pa, pb;
    if (!list) return place(actors[id].a);
    while (i + 1 < list.length && list[i + 1].t <= time) i++;
    a = list[i]; b = list[i + 1];
    if (!b || time <= a.t) return place(a);
    p = clamp((time - a.t) / (b.t - a.t), 0, 1);
    if (onPath(a) && a.path === b.path) return along(onPath(a).pts, N(a.at, 0) + (N(b.at, 0) - N(a.at, 0)) * p);
    pa = place(a); pb = place(b);
    return [pa[0] + (pb[0] - pa[0]) * p, pa[1] + (pb[1] - pa[1]) * p];
  }
  function load(sc){
    var id;
    kf = O(); seen = O();
    for (id in actors) kf[id] = [{t: 0, x: actors[id].a.x, y: actors[id].a.y}];
    recs(sc.steps).forEach(function(st){
      recs(rec(st.stage).actors).forEach(function(a){
        if (typeof a.id !== "string" || !kf[a.id] || !((typeof a.x === "number" && typeof a.y === "number") || typeof a.path === "string")) return;
        var k = {t: Math.max(0, N(st.t, 0)), x: a.x, y: a.y, path: a.path, at: a.at}, list = kf[a.id];
        if (k.t <= list[list.length - 1].t) list[list.length - 1] = k; else list.push(k);
      });
    });
  }
  function note(o){
    var n = o.n, w = Math.min(S(n.text).length, 60) * 6.65 + 18, px = o.x, py = o.y, right = px + 16 + w < vw - 4, up = py - 40 > 4, bx = right ? 14 : -14 - w, by = up ? -34 : 14;
    o.g.setAttribute("transform", "translate(" + px.toFixed(1) + " " + py.toFixed(1) + ")");
    o.l.setAttribute("x2", right ? 14 : -14); o.l.setAttribute("y2", up ? -14 : 14);
    o.r.setAttribute("x", bx); o.r.setAttribute("y", by); o.r.setAttribute("width", w.toFixed(1));
    o.b.setAttribute("x", bx); o.b.setAttribute("y", by);
    o.t.setAttribute("x", bx + 10); o.t.setAttribute("y", by + 14);
  }
  function frame(time){
    var id, a, p;
    lastT = time;
    for (id in actors){
      a = actors[id]; p = posAt(id, time); a.x = ox + p[0] * s; a.y = oy + p[1] * s;
      a.g.setAttribute("transform", "translate(" + a.x.toFixed(1) + " " + a.y.toFixed(1) + ")");
    }
    notes.forEach(function(o){
      var a = typeof o.n.actor === "string" ? actors[o.n.actor] : null;
      o.x = a ? a.x : ox + clamp(N(o.n.x, 0), 0, PW) * s; o.y = a ? a.y : oy + clamp(N(o.n.y, 0), 0, PH) * s;
      note(o);
    });
  }
  function paint(st, ent){                            /* st: hidden actors, zone states, notes in order, the actor in focus */
    var id, a, e, now;
    for (id in zones) zones[id].r.setAttribute("class", "mz s-" + pick(["idle","watch","alert","ok"], st.zones[id], "idle"));
    for (id in actors){
      a = actors[id]; e = ent[id];
      a.g.setAttribute("class", "ma" + (e && pick(TONES, e.tone, null) ? " t-" + e.tone : "") + (st.focus === id ? " focus" : ""));
      if (st.hidden[id] === true) a.g.setAttribute("display", "none"); else a.g.removeAttribute("display");
    }
    clear(gN); now = O();
    notes = st.notes.map(function(n){
      var o = {n: n, g: sv("g", "mn t-" + pick(TONES, n.tone, "dim")), l: sv("line", null, {x1: 0, y1: 0}), r: sv("rect", null, {height: 20, rx: 4}), b: sv("rect", "b", {width: 3, height: 20, rx: 1.5}), t: sv("text"), x: 0, y: 0};
      o.t.textContent = S(n.text).slice(0, 60);
      if (!seen[n.id]) o.g.setAttribute("class", "mn enter t-" + pick(TONES, n.tone, "dim"));
      now[n.id] = 1;
      gN.appendChild(add(o.g, o.l, o.r, o.b, o.t));
      return o;
    });
    seen = now;
    frame(lastT);
  }
  function layout(){
    var w = host.clientWidth, h = host.clientHeight, id, z, pad = w < 480 ? 22 : 40;
    if (!w || !h) return;
    vw = w; vh = h; s = Math.min((w - 2 * pad) / PW, (h - 2 * pad) / PH); ox = (w - PW * s) / 2; oy = (h - PH * s) / 2;
    g.setAttribute("viewBox", "0 0 " + w + " " + h);
    for (id in zones){
      z = zones[id].z;
      var zx = ox + N(z.x, 0) * s, zy = oy + N(z.y, 0) * s;
      zones[id].r.setAttribute("x", zx.toFixed(1)); zones[id].r.setAttribute("y", zy.toFixed(1));
      zones[id].r.setAttribute("width", Math.max(0, N(z.w, 0) * s).toFixed(1)); zones[id].r.setAttribute("height", Math.max(0, N(z.h, 0) * s).toFixed(1));
      var room = Math.max(3, Math.floor(N(z.w, 0) * s / 6.2)), name = S(z.label);
      zones[id].t.textContent = name.length > room ? name.slice(0, room - 1) + "\u2026" : name;
      zones[id].t.setAttribute("x", (zx + 2).toFixed(1)); zones[id].t.setAttribute("y", (zy - 6).toFixed(1));
    }
    for (id in paths) paths[id].l.setAttribute("points", paths[id].pts.map(function(q){ return (ox + q[0] * s).toFixed(1) + "," + (oy + q[1] * s).toFixed(1); }).join(" "));
    sites.forEach(function(o){
      var x = ox + N(o.x.x, 0) * s, y = oy + N(o.x.y, 0) * s;
      o.r.setAttribute("x", (x - 4).toFixed(1)); o.r.setAttribute("y", (y - 4).toFixed(1)); o.t.setAttribute("x", x.toFixed(1)); o.t.setAttribute("y", (y + 20).toFixed(1));
    });
    frame(lastT);
  }
  return {load: load, layout: layout, paint: paint, frame: frame, height: function(w){ return clamp(Math.round((w - 44) * PH / PW + 64), 240, 480); },
          find: function(q){ return typeof q.actor === "string" && actors[q.actor] ? actors[q.actor].s : typeof q.zone === "string" && zones[q.zone] ? zones[q.zone].r : null; }};
}

/* ---- the screen stage: one or two devices, each showing a screen of the definition with the changes the steps
   made to it, the block the user tapped in the step just applied, what was typed, and, for the length of a
   transition, the screen it comes from ---- */
function screenStage(host, def, maxFs){
  var wrap = el("div", "devs"), devs = recs(def.devices).slice(0, 2), screens = byId(def.screens), slots = O(), EM = {phone:[23, 45], desktop:[50, 33], panel:[28, 33]};
  host.appendChild(wrap);
  devs.forEach(function(d){
    if (typeof d.id !== "string" || slots[d.id]) return;
    var box = el("div", "dev"), hold = el("div");
    wrap.appendChild(add(box, hold, typeof d.label === "string" ? el("span", null, d.label) : null));
    slots[d.id] = {frame: pick(FRAMES, d.frame, "phone"), box: box, hold: hold, seen: O(), scr: null, w: null, tr: null, types: []};
  });
  function patched(b, P){
    var out = O(), k, set = typeof b.id === "string" && P ? P[b.id] : null;
    for (k in b) if (own(b, k)) out[k] = b[k];
    if (set) for (k in set) if (own(set, k) && k !== "type" && k !== "id" && k !== "blocks" && k !== "regions" && k !== "fill") out[k] = set[k];
    if (Array.isArray(b.blocks)) out.blocks = recs(b.blocks).map(function(x){ return patched(x, P); });
    return out;
  }
  function made(frame, id, P, seen){
    var scr = typeof id === "string" ? screens[id] : null;
    return wire(frame, scr ? recs(scr.blocks).map(function(b){ return patched(b, P); }) : [], seen);
  }
  function typed(w, list, device){                    /* where each typed text goes on this drawing of the screen */
    var out = [];
    arr(list).forEach(function(y){
      var e = y.device === device ? w.reg[y.id + "\u0000" + y.region] : null;
      if (e) out.push({el: e, chars: chars(y.text), t: y.t, over: y.over, region: y.region !== ""});
    });
    return out;
  }
  function write(o, time){                            /* the text typed so far: a function of the time, like everything else */
    var n = time >= o.t + o.over ? o.chars.length : Math.max(0, Math.floor((time - o.t) / o.over * o.chars.length)), going = time < o.t + o.over;
    clear(o.el); o.el.classList.remove("ph");
    if (o.region) o.el.classList.add("on");
    add(o.el, el("span", null, o.chars.slice(0, n).join("")), going && Math.floor(time * 2.5) % 2 === 0 ? el("i", "wcar") : null);
  }
  function paint(st){
    var id, sl, scr, w, tr, old;
    for (id in slots){
      sl = slots[id]; scr = typeof st.screen[id] === "string" ? screens[st.screen[id]] : null;
      if (sl.scr !== st.screen[id]) sl.seen = O();
      sl.scr = st.screen[id]; sl.box.hidden = !scr;
      w = made(sl.frame, st.screen[id], st.patch[id], sl.seen);
      sl.seen = w.over; sl.w = w; sl.tr = null; sl.types = typed(w, st.types, id);
      if (st.tap && st.tap.device === id && typeof st.tap.id === "string" && w.reg[st.tap.id]) w.reg[st.tap.id].classList.add("tapped");
      tr = st.trans[id];
      if (scr && tr && typeof tr.screen === "string" && screens[tr.screen]){
        old = made(sl.frame, tr.screen, tr.patch, null);
        typed(old, tr.types, id).forEach(function(o){ write(o, 1e9); });
        old.inner.classList.add("leave"); w.scr.appendChild(old.inner);
        sl.tr = {t: tr.t, over: tr.over, via: tr.via, out: old.inner, inn: w.inner};
      }
      clear(sl.hold); sl.hold.appendChild(w.el);
    }
    layout();
  }
  function frame(time){
    var id, sl, tr, p, q;
    for (id in slots){
      sl = slots[id]; tr = sl.tr;
      if (tr){                                         /* the screen it comes from leaves: it fades, or it slides out as the new one slides in */
        p = clamp((time - tr.t) / tr.over, 0, 1); q = ease(p);
        tr.out.hidden = p >= 1;
        tr.out.style.opacity = tr.via === "fade" ? (1 - q).toFixed(3) : "1";
        tr.out.style.transform = tr.via === "slide" ? "translateX(" + (-q * 100).toFixed(2) + "%)" : "none";
        tr.inn.style.transform = tr.via === "slide" && p < 1 ? "translateX(" + ((1 - q) * 100).toFixed(2) + "%)" : "none";
      }
      sl.types.forEach(function(o){ write(o, time); });
    }
  }
  function layout(){
    var w = host.clientWidth - 32, h = host.clientHeight - (maxFs ? 16 : 64), id, e, ew = 0, eh = 0, n = 0;      /* a clip draws no label under a device */
    if (w <= 0 || h <= 0) return;
    for (id in slots) if (!slots[id].box.hidden){ e = (slots[id].w && slots[id].w.em) || EM[slots[id].frame]; ew += e[0]; eh = Math.max(eh, e[1]); n++; }
    if (n) wrap.style.setProperty("--wfs", clamp(Math.min((w - (n - 1) * (w < 420 ? 12 : 28)) / ew, h / eh), 5, maxFs || 13).toFixed(2) + "px");
  }
  return {load: function(){}, layout: layout, paint: paint, frame: frame, height: function(w){ return devs.length > 1 ? clamp(Math.round(w * .98), 360, 520) : 500; },
          find: function(q){ var sl = typeof q.device === "string" ? slots[q.device] : null; return sl && sl.w && typeof q.id === "string" ? sl.w.reg[q.id + (typeof q.region === "string" ? "\u0000" + q.region : "")] || null : null; },
          touch: function(q){                      /* a finger on a phone, a pointer elsewhere; a point of the stage is touched when every device is a phone */
            var id, all = devs.length > 0;
            if (typeof q.device === "string") return !!slots[q.device] && slots[q.device].frame === "phone";
            for (id in slots) all = all && slots[id].frame === "phone";
            return all;
          }};
}
/* ---- motion: every moving thing is a list of keyframes {t, over, v}. A keyframe starts at its time, from the value
   held at that moment, and reaches its own value `over` seconds later, eased. The value at a time is computed from
   the list alone, so a frame is the same whether the page played up to it or was asked for it ---- */
function ease(p){ p = clamp(p, 0, 1); return p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; }
function mix(a, b, p){ return Array.isArray(a) ? a.map(function(x, i){ return x + (b[i] - x) * p; }) : a + (b - a) * p; }
function tween(list, time){
  var v = list[0].v, i, k, end;
  for (i = 1; i < list.length && list[i].t <= time; i++){
    k = list[i]; end = i + 1 < list.length ? Math.min(time, list[i + 1].t) : time;
    v = mix(v, k.v, ease(k.over > 0 ? (end - k.t) / k.over : 1));
  }
  return v;
}
function chars(s){ s = S(s); return typeof Array.from === "function" ? Array.from(s) : s.split(""); }
function typeOver(y){ return clamp(N(y.over, clamp(S(y.text).length * .055, .3, 4)), .2, 6); }

/* ---- the state after n steps, always rebuilt from the first one: scrubbing back is the same computation as playing
   forward. One function for a scenario of a demonstration and for a clip ---- */
function computeState(steps, n){
  var st = {caption: null, capAt: 0, note: null, ent: O(), ro: O(), dec: null, decAt: -1, log: [], out: null, hidden: O(), zones: O(), notes: [], noteAt: O(), focus: null,
            screen: O(), patch: O(), tap: null, trans: O(), types: [], hl: [], links: O(), nodes: O(), hops: [], lights: O(), pulses: [], dims: [], dimAt: 0};
  steps.slice(0, n).forEach(function(s, i){
    var g = rec(s.stage), t = N(s.t, 0), y = s.type;
    if (typeof s.caption === "string"){ st.caption = s.caption; st.capAt = t; }
    st.note = typeof s.note === "string" ? s.note : null;
    recs(s.entities).forEach(function(e){ if (typeof e.id === "string") st.ent[e.id] = e; });
    recs(s.readouts).forEach(function(r){ if (typeof r.id === "string") st.ro[r.id] = r; });
    if (isRec(s.decision)){ st.dec = s.decision; st.decAt = i; }
    if (isRec(s.log)) st.log.push({t: t, e: s.log});
    if (isRec(s.outcome)) st.out = s.outcome;
    recs(g.actors).forEach(function(a){ if (typeof a.id === "string" && typeof a.hidden === "boolean") st.hidden[a.id] = a.hidden; });
    recs(g.parts).forEach(function(p){
      if (typeof p.id !== "string") return;
      if (typeof p.hidden === "boolean") st.hidden[p.id] = p.hidden;
      if (typeof p.light === "string") st.lights[p.id] = p.light;
      if (p.pulse === true) st.pulses.push({id: p.id, t: t});
    });
    recs(g.zones).forEach(function(z){ if (typeof z.id === "string") st.zones[z.id] = z.state; });
    arr(g.drop).forEach(function(id){ st.notes = st.notes.filter(function(x){ return x.id !== id; }); });
    recs(g.notes).concat(recs(g.callouts)).forEach(function(x){
      if (typeof x.id !== "string") return;
      st.notes = st.notes.filter(function(o){ return o.id !== x.id; }); st.notes.push(x); st.noteAt[x.id] = t;
    });
    if (Array.isArray(g.dimensions)){ st.dims = g.dimensions.filter(function(x){ return typeof x === "string"; }).slice(0, 8); st.dimAt = t; }
    if (typeof g.focus === "string") st.focus = g.focus;
    st.tap = isRec(g.tap) ? g.tap : null;
    recs(g.show).forEach(function(x){
      var dv = x.device, via = pick(["fade","slide"], x.via, null);
      if (typeof dv !== "string") return;
      st.trans[dv] = via && typeof st.screen[dv] === "string" ? {screen: st.screen[dv], patch: st.patch[dv], types: st.types.filter(function(o){ return o.device === dv; }), t: t, via: via, over: clamp(N(x.over, .4), .2, 1.5)} : null;
      st.screen[dv] = x.screen; st.patch[dv] = O();
      st.types = st.types.filter(function(o){ return o.device !== dv; }); st.hl = st.hl.filter(function(o){ return o.q.device !== dv; });
    });
    recs(g.patch).forEach(function(p){
      if (typeof p.device !== "string" || typeof p.id !== "string" || !isRec(p.set)) return;
      var P = st.patch[p.device] || (st.patch[p.device] = O()), m = P[p.id] || (P[p.id] = O()), k;
      for (k in p.set) if (own(p.set, k)) m[k] = p.set[k];
    });
    if (isRec(y) && isRec(y.into) && typeof y.text === "string" && typeof y.into.device === "string" && typeof y.into.id === "string")
      st.types.push({device: y.into.device, id: y.into.id, region: typeof y.into.region === "string" ? y.into.region : "", text: y.text, t: t, over: typeOver(y)});
    if (Array.isArray(s.highlight)) st.hl = recs(s.highlight).slice(0, 3).map(function(q){ return {q: q, t: t}; });
    if (g.clear === true){ st.links = O(); st.nodes = O(); }
    st.hops = [];
    recs(g.hops).forEach(function(h){ if (typeof h.link === "string"){ st.links[h.link] = h; st.hops.push({link: h.link, t: t}); } });
    recs(g.nodes).forEach(function(x){ if (typeof x.id === "string") st.nodes[x.id] = x; });
  });
  return st;
}

/* ---- the object stage: a physical product drawn from a closed list of shapes, in layers. The parts move apart
   along their own axis, the object and its parts turn in the plane, a part lights or pulses once, callouts with a
   leader and dimension lines are drawn over it. No path string is read from the data: every shape is built here
   from numbers ---- */
function objectStage(host, def){
  var PW = clamp(N(def.width, 200), 10, 2000), PH = clamp(N(def.height, 120), 10, 2000), g = sv("svg", "obj", {role: "img"}), world = sv("g"), gG = sv("g"), gP = sv("g"), gX = sv("g"), gD = sv("g"), gC = sv("g");
  var parts = O(), order = [], dims = O(), kE = [{t: 0, over: 0, v: 0}], kR = [{t: 0, over: 0, v: 0}], kP = O(), s = 1, ox = 0, oy = 0, lastT = 0, state = null, rings = [], outs = [];
  var SH = ["rect","rounded","circle","line","polygon","image"], FILLS = ["body","shell","dark","accent","glass","metal","none"], LIT = ["ok","warn","stop","info"];
  add(world, gG, gP, gX); add(g, world, gD, gC); host.appendChild(g);
  function num(v, lo, hi, d){ return clamp(N(v, d), lo, hi); }
  function xy(q, d){ return Array.isArray(q) && q.length === 2 && typeof q[0] === "number" && typeof q[1] === "number" && isFinite(q[0]) && isFinite(q[1]) ? [q[0], q[1]] : d; }
  function put(e, a){ var k; for (k in a) if (own(a, k)) e.setAttribute(k, typeof a[k] === "number" ? a[k].toFixed(2) : a[k]); }
  recs(def.parts).slice(0, 24).forEach(function(p, i){
    var k = pick(SH, p.shape, null), grp, e, bb, x, y, w, h, r, pts, m, tag = null, guide = null, vec, lab;
    if (!k || typeof p.id !== "string" || parts[p.id]) return;
    grp = sv("g");
    if (k === "rect" || k === "rounded" || k === "image"){
      x = num(p.x, 0, PW, 0); y = num(p.y, 0, PH, 0); w = num(p.w, .1, PW, 10); h = num(p.h, .1, PH, 10); bb = [x, y, w, h];
      if (k === "image"){
        m = assetOf(p.asset);
        if (m && m.uri){ e = sv("image", "oi", {x: x, y: y, width: w, height: h, preserveAspectRatio: "xMidYMid meet", decoding: "sync"}); e.setAttribute("href", m.uri); }
        else e = sv("rect", "os", {x: x, y: y, width: w, height: h});
        if (m && m.a.kind === "rendering"){ tag = sv("text", "ot"); tag.textContent = W("Rendering"); }
      } else e = sv("rect", "os", {x: x, y: y, width: w, height: h, rx: k === "rounded" ? num(p.r, 0, Math.min(w, h) / 2, Math.min(w, h, 16) / 2) : 0});
    } else if (k === "circle"){
      x = num(p.cx, 0, PW, 0); y = num(p.cy, 0, PH, 0); r = num(p.r, .1, Math.max(PW, PH), 5); bb = [x - r, y - r, 2 * r, 2 * r];
      e = sv("circle", "os", {cx: x, cy: y, r: r});
    } else if (k === "line"){
      x = num(p.x1, 0, PW, 0); y = num(p.y1, 0, PH, 0); w = num(p.x2, 0, PW, 0); h = num(p.y2, 0, PH, 0); bb = [Math.min(x, w), Math.min(y, h), Math.abs(w - x), Math.abs(h - y)];
      e = sv("line", "os ln", {x1: x, y1: y, x2: w, y2: h}); e.style.strokeWidth = num(p.stroke, .5, 12, 2) + "px";
    } else {
      pts = arr(p.points).map(function(q){ return xy(q, null); }).filter(function(q){ return q && q[0] >= 0 && q[0] <= PW && q[1] >= 0 && q[1] <= PH; }).slice(0, 24);
      if (pts.length < 3) return;
      x = Math.min.apply(null, pts.map(function(q){ return q[0]; })); y = Math.min.apply(null, pts.map(function(q){ return q[1]; }));
      bb = [x, y, Math.max.apply(null, pts.map(function(q){ return q[0]; })) - x, Math.max.apply(null, pts.map(function(q){ return q[1]; })) - y];
      e = sv("polygon", "os", {points: pts.map(function(q){ return q[0] + "," + q[1]; }).join(" ")});
    }
    vec = xy(p.explode, [0, 0]); vec = [clamp(vec[0], -2000, 2000), clamp(vec[1], -2000, 2000)];
    if (typeof p.label === "string"){ lab = sv("title"); lab.textContent = p.label; grp.appendChild(lab); }
    add(grp, e, tag);
    if (vec[0] || vec[1]){ guide = sv("line", "og"); gG.appendChild(guide); }
    parts[p.id] = {grp: grp, bb: bb, c: xy(p.pivot, [bb[0] + bb[2] / 2, bb[1] + bb[3] / 2]), mid: [bb[0] + bb[2] / 2, bb[1] + bb[3] / 2], vec: vec, guide: guide, tag: tag, fill: pick(FILLS, p.fill, "body")};
    order.push({id: p.id, layer: clamp(Math.round(N(p.layer, 0)), 0, 9), i: i});
  });
  order.sort(function(a, b){ return a.layer - b.layer || a.i - b.i; }).forEach(function(o){ gP.appendChild(parts[o.id].grp); });
  recs(def.dimensions).slice(0, 8).forEach(function(q){
    var a = xy(q.from, null), b = xy(q.to, null), o;
    if (typeof q.id !== "string" || dims[q.id] || !a || !b) return;
    o = {a: a, b: b, off: clamp(N(q.offset, 0), -400, 400), g: sv("g", "od"), l: sv("line"), e1: sv("line"), e2: sv("line"), h1: sv("path", "ah"), h2: sv("path", "ah"), t: sv("text")};
    o.t.textContent = S(q.text); gD.appendChild(add(o.g, o.e1, o.e2, o.l, o.h1, o.h2, o.t)); dims[q.id] = o;
  });
  function turn(x, y, deg){ var a = deg * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a), dx = x - PW / 2, dy = y - PH / 2; return [ox + (PW / 2 + dx * c - dy * sn) * s, oy + (PH / 2 + dx * sn + dy * c) * s]; }
  function load(sc){
    kE = [{t: 0, over: 0, v: 0}]; kR = [{t: 0, over: 0, v: 0}]; kP = O();
    recs(rec(sc).steps).forEach(function(st){
      var q = rec(st.stage), t = Math.max(0, N(st.t, 0)), ov = clamp(N(q.over, .9), .2, 4);
      if (typeof q.explode === "number" && isFinite(q.explode)) kE.push({t: t, over: ov, v: clamp(q.explode, 0, 1)});
      if (typeof q.rotate === "number" && isFinite(q.rotate)) kR.push({t: t, over: ov, v: clamp(q.rotate, -360, 360)});
      recs(q.parts).forEach(function(p){
        if (typeof p.id !== "string" || !parts[p.id] || typeof p.rotate !== "number" || !isFinite(p.rotate)) return;
        (kP[p.id] || (kP[p.id] = [{t: 0, over: 0, v: 0}])).push({t: t, over: ov, v: clamp(p.rotate, -360, 360)});
      });
    });
  }
  function head(e, p, ux, uy){ e.setAttribute("d", "M" + p[0].toFixed(1) + " " + p[1].toFixed(1) + "L" + (p[0] - ux * 7 - uy * 3).toFixed(1) + " " + (p[1] - uy * 7 + ux * 3).toFixed(1) + "L" + (p[0] - ux * 7 + uy * 3).toFixed(1) + " " + (p[1] - uy * 7 - ux * 3).toFixed(1) + "Z"); }
  function frame(time){
    var E = tween(kE, time), R = tween(kR, time), st = state, box = [1e9, 1e9, -1e9, -1e9], used = 0, id, p, a, x1, y1, x2, y2;
    lastT = time;
    world.setAttribute("transform", "translate(" + ox.toFixed(2) + " " + oy.toFixed(2) + ") scale(" + s.toFixed(5) + ") rotate(" + R.toFixed(3) + " " + PW / 2 + " " + PH / 2 + ")");
    for (id in parts){
      p = parts[id]; a = kP[id] ? tween(kP[id], time) : 0;
      p.grp.setAttribute("transform", "translate(" + (p.vec[0] * E).toFixed(3) + " " + (p.vec[1] * E).toFixed(3) + ")" + (a ? " rotate(" + a.toFixed(3) + " " + p.c[0] + " " + p.c[1] + ")" : ""));
      if (p.guide){ put(p.guide, {x1: p.mid[0], y1: p.mid[1], x2: p.mid[0] + p.vec[0] * E, y2: p.mid[1] + p.vec[1] * E}); p.guide.setAttribute("opacity", clamp(E * 4, 0, 1).toFixed(3)); }
      if (st && st.hidden[id] === true) continue;
      box = [Math.min(box[0], p.bb[0] + p.vec[0] * E), Math.min(box[1], p.bb[1] + p.vec[1] * E), Math.max(box[2], p.bb[0] + p.bb[2] + p.vec[0] * E), Math.max(box[3], p.bb[1] + p.bb[3] + p.vec[1] * E)];
    }
    if (st) st.pulses.forEach(function(u){                 /* a ring that leaves the part once, for under a second */
      var q = (time - u.t) / .9, o = parts[u.id], c, r0;
      if (!o || q < 0 || q >= 1) return;
      c = rings[used] || (rings[used] = gX.appendChild(sv("circle", "ox"))); r0 = Math.max(o.bb[2], o.bb[3]) / 2;
      put(c, {cx: o.mid[0] + o.vec[0] * E, cy: o.mid[1] + o.vec[1] * E, r: r0 + (6 / s + r0 * .7) * (1 - Math.pow(1 - q, 3)), opacity: 1 - q}); used++;
    });
    while (rings.length > used) gX.removeChild(rings.pop());
    x1 = ox + box[0] * s; y1 = oy + box[1] * s; x2 = ox + box[2] * s; y2 = oy + box[3] * s;
    outs.forEach(function(o){                               /* a callout: a dot on the part, a leader, the words outside the object */
      var q = parts[o.n.part], side = pick(["left","right","top","bottom"], o.n.side, "right"), c, bx, by;
      if (!q){ o.g.setAttribute("display", "none"); return; }
      c = turn(q.mid[0] + q.vec[0] * E, q.mid[1] + q.vec[1] * E, R);
      bx = side === "right" ? Math.max(x2, c[0]) + 26 : side === "left" ? Math.min(x1, c[0]) - 26 : c[0];
      by = side === "bottom" ? Math.max(y2, c[1]) + 26 : side === "top" ? Math.min(y1, c[1]) - 26 : c[1];
      put(o.d, {cx: c[0], cy: c[1]}); put(o.l, {x1: c[0], y1: c[1], x2: bx, y2: by});
      put(o.t, {x: side === "right" ? bx + 6 : side === "left" ? bx - 6 : bx, y: side === "top" ? by - 6 : side === "bottom" ? by + 14 : by + 4});
      o.t.setAttribute("text-anchor", side === "right" ? "start" : side === "left" ? "end" : "middle");
      o.g.setAttribute("opacity", clamp((time - o.t0) / .3, 0, 1).toFixed(3));
    });
    for (id in dims) (function(o, on){                      /* a dimension line: two extension lines, the line with its heads, the measure */
      var a, b, dx, dy, len, ux, uy, nx, ny, off, a2, b2, sg;
      if (!on){ o.g.setAttribute("display", "none"); o.g.setAttribute("opacity", "0"); return; }
      o.g.removeAttribute("display"); o.g.setAttribute("opacity", clamp((time - st.dimAt) / .3, 0, 1).toFixed(3));
      a = turn(o.a[0], o.a[1], R); b = turn(o.b[0], o.b[1], R); dx = b[0] - a[0]; dy = b[1] - a[1]; len = Math.sqrt(dx * dx + dy * dy) || 1; ux = dx / len; uy = dy / len; nx = uy; ny = -ux;
      off = o.off ? o.off * s : 24; sg = off < 0 ? -1 : 1;
      a2 = [a[0] + nx * off, a[1] + ny * off]; b2 = [b[0] + nx * off, b[1] + ny * off];
      put(o.e1, {x1: a[0] + nx * 4 * sg, y1: a[1] + ny * 4 * sg, x2: a2[0] + nx * 5 * sg, y2: a2[1] + ny * 5 * sg}); put(o.e2, {x1: b[0] + nx * 4 * sg, y1: b[1] + ny * 4 * sg, x2: b2[0] + nx * 5 * sg, y2: b2[1] + ny * 5 * sg});
      put(o.l, {x1: a2[0], y1: a2[1], x2: b2[0], y2: b2[1]}); head(o.h1, a2, -ux, -uy); head(o.h2, b2, ux, uy);
      put(o.t, {x: (a2[0] + b2[0]) / 2 + nx * 11 * sg, y: (a2[1] + b2[1]) / 2 + ny * 11 * sg});
    })(dims[id], !!st && st.dims.indexOf(id) >= 0);
  }
  function paint(st){
    var id, p, lit;
    state = st;
    for (id in parts){
      p = parts[id]; lit = pick(LIT, st.lights[id], null);
      p.grp.setAttribute("class", "op f-" + p.fill + (lit ? " l-" + lit : ""));
      if (st.hidden[id] === true){ p.grp.setAttribute("display", "none"); if (p.guide) p.guide.setAttribute("display", "none"); }
      else { p.grp.removeAttribute("display"); if (p.guide) p.guide.removeAttribute("display"); }
    }
    clear(gC);
    outs = st.notes.map(function(n){
      var o = {n: n, t0: N(st.noteAt[n.id], 0), g: sv("g", "oc"), l: sv("line"), d: sv("circle", null, {r: 2.5}), t: sv("text")};
      o.t.textContent = S(n.text).slice(0, 60); gC.appendChild(add(o.g, o.l, o.d, o.t));
      return o;
    });
    frame(lastT);
  }
  function layout(){
    var w = host.clientWidth, h = host.clientHeight, pad = w < 480 ? 16 : 32, id, p;
    if (!w || !h) return;
    s = Math.min((w - 2 * pad) / PW, (h - 2 * pad) / PH); ox = (w - PW * s) / 2; oy = (h - PH * s) / 2;
    g.setAttribute("viewBox", "0 0 " + w + " " + h);
    for (id in parts) if (parts[id].tag){ p = parts[id]; put(p.tag, {x: p.bb[0] + p.bb[2] - 5 / s, y: p.bb[1] + 13 / s, "font-size": 9 / s, "stroke-width": 3 / s}); }
    frame(lastT);
  }
  for (var k0 in parts) parts[k0].grp.setAttribute("class", "op f-" + parts[k0].fill);
  return {load: load, layout: layout, paint: paint, frame: frame, height: function(w){ return clamp(Math.round((w - 40) * PH / PW + 64), 240, 480); },
          find: function(q){ return typeof q.part === "string" && parts[q.part] ? parts[q.part].grp : null; }};
}

function flowStage(host, def){
  var dg = diagram(def, true), hops = [];
  dg.el.classList.add("fill"); host.appendChild(dg.el);
  return {load: function(){}, layout: function(){ dg.layout(host.clientWidth, host.clientHeight); }, paint: function(st){ hops = st.hops; dg.paint(st); }, frame: function(t){ dg.frame(t, hops); }, height: dg.height,
          find: function(q){ return typeof q.node === "string" ? dg.node(q.node) : null; }};
}
function stageOf(host, def, maxFs){
  var k = pick(["map","screen","flow","object"], def.kind, "map");
  return k === "map" ? mapStage(host, def) : k === "screen" ? screenStage(host, def, maxFs) : k === "object" ? objectStage(host, def) : flowStage(host, def);
}

/* ---- the layer over the stage, the same on every kind: a camera that zooms and pans to a point, a cursor that
   travels and clicks, rings around what matters. Where a cursor or a camera goes is measured once per layout, on
   the stage as it stands at that step; a ring is measured at every frame, so it follows what it surrounds ---- */
function fxLayer(camEl, stage){
  var ringBox = el("div"), cur = el("div", "cur"), rip = el("div", "rip"), kCam = [{t: 0, over: 0, v: [1, 0, 0]}], kCur = [], steps = [], compute = null, rings = [], Wd = 0, Hd = 0, uses = false;
  (function(){ var a = sv("svg", null, {viewBox: "0 0 22 22", "aria-hidden": "true"}); a.appendChild(sv("path", null, {d: "M3 2v15.2l4.1-3.6 2.9 6.2 2.4-1.1-2.9-6.1H15z"})); add(cur, a, el("i")); })();
  cur.hidden = true; rip.hidden = true;
  add(camEl, ringBox, rip, cur);
  function rectOf(q){                                   /* a target of the data as a rectangle in the stage's own pixels, whatever the camera and the window do */
    var e, c, r, k;
    q = rec(q);
    if (typeof q.x === "number" && typeof q.y === "number") return {x: clamp(N(q.x, 50), 0, 100) / 100 * Wd, y: clamp(N(q.y, 50), 0, 100) / 100 * Hd, w: 0, h: 0};
    e = stage.find(q);
    if (!e) return null;
    c = camEl.getBoundingClientRect(); r = e.getBoundingClientRect(); k = camEl.offsetWidth ? c.width / camEl.offsetWidth : 0;
    if (!k || (!r.width && !r.height)) return null;
    return {x: (r.left - c.left) / k, y: (r.top - c.top) / k, w: r.width / k, h: r.height / k};
  }
  function measure(){
    Wd = camEl.offsetWidth; Hd = camEl.offsetHeight;
    kCam = [{t: 0, over: 0, v: [1, Wd / 2, Hd / 2]}]; kCur = [];
    if (!uses || !Wd || !Hd || !compute) return false;
    camEl.style.transform = "none";
    steps.forEach(function(s, i){
      var c = isRec(s.cursor) ? s.cursor : null, m = isRec(s.camera) ? s.camera : null, t = N(s.t, 0), st, r, ov;
      if (!c && !m) return;
      st = compute(i + 1); stage.paint(st, st.ent);
      if (m){
        ov = clamp(N(m.over, .9), .3, 4); stage.frame(t + ov); r = isRec(m.to) ? rectOf(m.to) : null;
        kCam.push({t: t, over: ov, v: [clamp(N(m.zoom, 1), 1, 3), r ? r.x + r.w / 2 : Wd / 2, r ? r.y + r.h / 2 : Hd / 2]});
      }
      if (c && c.hidden === true) kCur.push({t: t, over: .2, hide: true});
      else if (c){
        ov = clamp(N(c.over, .6), .2, 3); stage.frame(t + ov); r = rectOf(c.to);
        if (r) kCur.push({t: t, over: ov, v: [r.x + r.w / 2, r.y + r.h / 2], click: c.click === true, kind: pick(["pointer","touch"], c.kind, typeof stage.touch === "function" && stage.touch(rec(c.to)) ? "touch" : "pointer")});
      }
    });
    return true;
  }
  function cursorAt(time){
    var pos = null, op = 0, rp = -1, kind = "pointer", i, k, end, p, d, bow, from, lead;
    for (i = 0; i < kCur.length && kCur[i].t <= time; i++){
      k = kCur[i]; end = i + 1 < kCur.length ? Math.min(time, kCur[i + 1].t) : time; rp = -1;
      if (k.hide){ op = pos ? op * (1 - clamp((end - k.t) / .2, 0, 1)) : 0; if (op <= 0) pos = null; continue; }
      kind = k.kind;
      if (!pos){ pos = k.v.slice(); op = clamp((end - k.t) / .2, 0, 1); lead = .2; }       /* it appears where it is first sent */
      else {
        p = ease((end - k.t) / k.over); from = pos; d = Math.sqrt(Math.pow(k.v[0] - from[0], 2) + Math.pow(k.v[1] - from[1], 2)); bow = Math.sin(Math.PI * p) * Math.min(16, d * .06);
        pos = [from[0] + (k.v[0] - from[0]) * p - (d ? (k.v[1] - from[1]) / d * bow : 0), from[1] + (k.v[1] - from[1]) * p + (d ? (k.v[0] - from[0]) / d * bow : 0)]; op = 1; lead = k.over;
      }
      if (k.click && end >= k.t + lead) rp = (end - k.t - lead) / .5;
    }
    return {pos: pos, op: op, rp: rp, kind: kind};
  }
  function frame(time){
    var v = tween(kCam, time), z = v[0], c = cursorAt(time), q, r;
    camEl.style.transform = z > 1.0005 ? "translate(" + clamp(Wd / 2 - v[1] * z, Wd - Wd * z, 0).toFixed(2) + "px," + clamp(Hd / 2 - v[2] * z, Hd - Hd * z, 0).toFixed(2) + "px) scale(" + z.toFixed(4) + ")" : "none";
    cur.hidden = !c.pos || c.op <= 0; rip.hidden = true; rip.removeAttribute("style");
    if (cur.hidden){ cur.className = "cur"; cur.removeAttribute("style"); }      /* nothing is left behind by a time that was shown before */
    else {
      q = c.rp >= 0 && c.rp < 1 ? c.rp : -1;
      cur.className = "cur k-" + c.kind; cur.style.opacity = c.op.toFixed(3);
      cur.style.transform = "translate(" + c.pos[0].toFixed(2) + "px," + c.pos[1].toFixed(2) + "px) scale(" + (q >= 0 ? 1 - .14 * Math.sin(Math.PI * Math.min(1, q * 2.2)) : 1).toFixed(3) + ")";
      if (q >= 0){
        r = 7 + 19 * (1 - Math.pow(1 - q, 3)); rip.hidden = false; rip.style.opacity = (1 - q).toFixed(3);
        rip.style.left = (c.pos[0] - r).toFixed(2) + "px"; rip.style.top = (c.pos[1] - r).toFixed(2) + "px"; rip.style.width = (2 * r).toFixed(2) + "px"; rip.style.height = (2 * r).toFixed(2) + "px";
      }
    }
    rings.forEach(function(o){
      var b = rectOf(o.q), p = ease(clamp((time - o.t) / .3, 0, 1)), pad = 5 + (1 - p) * 8;
      o.el.hidden = !b;
      if (!b) return;
      o.el.style.left = (b.x - pad).toFixed(2) + "px"; o.el.style.top = (b.y - pad).toFixed(2) + "px"; o.el.style.width = (b.w + 2 * pad).toFixed(2) + "px"; o.el.style.height = (b.h + 2 * pad).toFixed(2) + "px";
      o.el.style.opacity = p.toFixed(3);
    });
  }
  return {load: function(list, fn){ steps = list; compute = fn; uses = steps.some(function(s){ return isRec(s.cursor) || isRec(s.camera); }); return measure(); },
          measure: measure, frame: frame,
          paint: function(st){ clear(ringBox); rings = st.hl.map(function(o){ var e = el("div", "ring"); ringBox.appendChild(e); return {q: o.q, t: o.t, el: e}; }); }};
}

/* ---- what is shown, and where each piece came from ---- */
function sources(){
  var out = [];
  if (typeof THEME.source === "string") out.push(T("Design tokens") + ": " + THEME.source + (typeof THEME.checked === "string" ? " · " + THEME.checked : ""));
  recs(D.assets).slice(0, 12).forEach(function(a){ out.push(provText(a)); });
  return out;
}
/* ---- the one interface the page offers to a script: is it ready, how long is it, show the frame at this time,
   hide the controls. scripts/render_clip.py steps it; nothing here reads the address ---- */
function expose(api){ try { Object.defineProperty(window, "productDemo", {value: Object.freeze(api), enumerable: true}); } catch (e) {} }
function two(n){ return (n < 10 ? "0" : "") + n; }
function cell(v){ v = pick(["full","partial","none","unknown"], v, "unknown"); var c = el("span", "cg c-" + v, v === "unknown" ? "?" : null); c.setAttribute("title", T(v)); return c; }
function figure(f, key, label){ f = rec(f); return add(el("div", "fig" + (key ? " key" : "")), label ? el("div", "l", label) : null, el("div", "n", f.value), onSrc(el("p", null, f.text), f)); }

/* ---- demonstration ---- */
function demo(){
  var SC = recs(D.scenarios).slice(0, 12), STG = rec(D.stage), KIND = pick(["map","screen","flow","object"], STG.kind, "map"), ENT = recs(D.entities).slice(0, 12), RO = recs(D.readouts).slice(0, 2);
  var VL = rec(D.verdicts), MAIN = rec(D.main), PROD = rec(D.product), BT = isRec(D.built_today) ? D.built_today : null;
  var built = false, ci = 0, cur = O(), steps = [], dur = 1, time = 0, playing = false, speed = 1, shown = -1, raf = 0, timer = 0, last = 0, decAt = -1, logN = 0, drag = false, ticks = [];
  var tour = false, wait = 0, bare = false, live = false, TOURP = clamp(N(rec(D.tour).pause, 0), 0, 30), FID = pick(["wireframe","styled","captured"], D.fidelity, "wireframe");
  var HASH = /^#([A-Za-z0-9][A-Za-z0-9_.-]{0,39})(?:@(\d{1,3}(?:\.\d)?))?$/, PLAIN = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$/;
  var tourB = SC.length > 1 ? btn("ib", T("Tour")) : null, provB = recs(D.assets).length ? btn("ib", T("Provenance")) : null;
  var noteB = SC.some(function(s){ return recs(s.steps).some(function(x){ return typeof x.note === "string"; }); }) ? btn("ib", T("Notes")) : null;
  var narrowQ = typeof window.matchMedia === "function" ? window.matchMedia("screen and (max-width:860px)") : null, SPEEDS = [1, 2, 4, .5];
  var top = el("header", "top"), tabsEl = el("nav", "tabs"), tools = el("div", "tools"), mainEl = el("main"), sections = O(), tabBtns = O(), diagrams = [], segBtns = [];
  var VIEWS = [["main", S(MAIN.label) || "Demo"]];
  if (isRec(D.how)) VIEWS.push(["how", T("How it works")]);
  if (isRec(D.why)) VIEWS.push(["why", T("Why it matters")]);
  if (isRec(D.compared)) VIEWS.push(["compared", T("Compared")]);
  if (SRC.list.length) VIEWS.push(["sources", T("Sources")]);
  add(top, add(el("div", "brand"), el("b", null, PROD.name), typeof PROD.line === "string" ? el("span", null, PROD.line) : null), VIEWS.length > 1 ? tabsEl : null, tools);
  tabsEl.setAttribute("role", "tablist");
  VIEWS.forEach(function(v){
    var b = btn("tab"), s = el("section");
    b.textContent = v[1]; b.setAttribute("role", "tab"); b.addEventListener("click", function(){ show(v[0]); });
    s.setAttribute("data-v", v[0]);
    tabBtns[v[0]] = b; sections[v[0]] = s; tabsEl.appendChild(b); mainEl.appendChild(s);
  });
  if (BT){
    var seg = el("div", "seg");
    [[false, T("Target product")], [true, T("Built today")]].forEach(function(x){
      var b = btn(null); b.textContent = x[1];
      b.addEventListener("click", function(){ built = x[0]; paintStatic(); layout(); });
      segBtns.push([b, x[0]]); seg.appendChild(b);
    });
    tools.appendChild(seg);
  } else tools.appendChild(el("span", "fixed", W("Everything shown is the target product, simulated.")));
  [[tourB, "tour", startTour], [noteB, "note", function(){ noteEl.hidden = !noteEl.hidden; noteB.setAttribute("aria-pressed", noteEl.hidden ? "false" : "true"); layout(); }],
   [provB, "info", function(){ if (root.hasAttribute("data-prov")) root.removeAttribute("data-prov"); else root.setAttribute("data-prov", "1"); provB.setAttribute("aria-pressed", root.hasAttribute("data-prov") ? "true" : "false"); }]].forEach(function(x){
    if (!x[0]) return;
    x[0].appendChild(icon(x[1])); x[0].classList.add("xb"); x[0].setAttribute("aria-pressed", "false"); x[0].addEventListener("click", x[2]); tools.appendChild(x[0]);
  });
  tools.appendChild(themeButton());
  add(app, top, mainEl);

  /* the main screen */
  var banner = el("div", "bt"), grid = el("div", "demo"), colL = el("div", "col col-l"), colC = el("div", "col-c"), colR = el("div", "col col-r"), pickEl = el("div", "pick"), briefEl = el("dl", "brief"), scBtns = [];
  var strip = el("div", "strip"), meta = el("div", "meta"), h2 = el("h2"), clk = el("span", "clk"), mark = el("span"), roEls = O(), stageEl = el("div", "stage k-" + KIND), capEl = el("div", "cap"), player = el("div", "player");
  var playB = btn("ib key", T("Play")), restB = btn("ib", T("Restart")), track = el("div", "track"), fill = el("div", "fill"), head = el("div", "head"), tm = el("span", "tm"), spdB = btn("ib spd", T("Speed"));
  var entBox = el("div"), decBox = el("div"), logBox = el("div"), entRows = O();
  var camEl = el("div", "cam"), hostEl = el("div", "sth"), bmark = el("span", "bmark"), noteEl = el("div", "nt"), srcsEl = null, pall = null, stage, FX;
  add(stageEl, add(camEl, hostEl), bmark);
  stage = stageOf(hostEl, STG); FX = fxLayer(camEl, stage);
  noteEl.hidden = true;
  pickEl.appendChild(el("div", "hd", T("Scenarios")));
  SC.forEach(function(s, i){
    var b = btn("sc"), sl = el("span", "sl"), o = rec(s.origin);
    add(b, el("b", null, s.title), el("span", "cx", s.context),
        add(sl, status(s.status), el("span", null, typeof s.status_note === "string" ? s.status_note : T(pick(["use case","customer case"], o.kind, "use case")) + ": " + S(o.ref))));
    b.addEventListener("click", function(){ load(i); });
    pickEl.appendChild(b); scBtns.push({el: b, sl: sl});
  });
  add(strip, h2, add(meta, mark, typeof D.fidelity === "string" ? el("span", "tag q", T(FID)) : null, clk));
  RO.forEach(function(r){
    if (typeof r.id !== "string") return;
    var v = el("b", null, "-");
    meta.appendChild(add(el("span", "ro"), el("span", null, r.label), v)); roEls[r.id] = v;
  });
  track.setAttribute("role", "slider"); track.setAttribute("tabindex", "0"); track.setAttribute("aria-label", T("Timeline")); track.setAttribute("aria-valuemin", "0");
  add(player, playB, restB, add(track, fill, head), tm, spdB);
  restB.appendChild(icon("restart"));
  add(colL, pickEl, briefEl);
  add(colC, strip, stageEl, capEl, noteEl, player);
  if (ENT.length){
    entBox.className = "pn";
    entBox.appendChild(el("div", "hd", S(MAIN.entities_label) || ""));
    ENT.forEach(function(e){
      if (typeof e.id !== "string") return;
      var c = el("span");
      entBox.appendChild(add(el("div", "en"), add(el("div", "nm"), el("b", null, e.label), typeof e.sub === "string" ? el("span", null, e.sub) : null), c));
      entRows[e.id] = c;
    });
    colR.appendChild(entBox);
  }
  add(colR, add(el("div", "pn pd"), el("div", "hd", T("Decision")), decBox), add(el("div", "pn"), el("div", "hd", T("Log")), logBox));
  if (BT){
    var left = el("div"), counts = el("div", "cnt"), tally = O(), never = arr(BT.never).filter(function(x){ return typeof x === "string"; }).slice(0, 6), ul = el("ul");
    SC.forEach(function(s){ var k = pick(STATUSES, s.status, null); if (k) tally[k] = (tally[k] || 0) + 1; });
    counts.appendChild(el("span", "m", T("Scenarios")));
    STATUSES.forEach(function(k){ if (tally[k]) counts.appendChild(add(el("span"), el("b", null, String(tally[k])), status(k))); });
    add(left, el("h2", null, T("Built today")), onSrc(el("p", null, BT.text), BT), counts, never.length ? add(el("p", "nv"), el("b", null, T("Never done") + ": "), el("span", null, never.join(" · "))) : null);
    recs(BT.items).slice(0, 12).forEach(function(it){
      ul.appendChild(add(el("li"), status(it.status) || el("span"), add(el("span"), el("b", null, it.label), typeof it.note === "string" ? el("span", null, " " + it.note) : null)));
    });
    add(banner, left, ul);
  }
  banner.hidden = true;
  (function(){                                         /* where what is shown came from; and, for the print that asks for it, every scenario at its decision */
    var list = sources(), box;
    if (list.length || typeof D.fidelity === "string"){
      srcsEl = add(el("div", "srcs"), el("b", null, T("Sources of what is shown")), el("span", null, T("Fidelity") + ": " + T(FID)));
      list.forEach(function(x){ srcsEl.appendChild(el("span", null, x)); });
    }
    if (D.print !== "all scenarios") return;
    box = el("div", "cards");
    SC.forEach(function(s){
      var all = recs(s.steps).slice(0, 40), st = computeState(all, all.length), c = el("div", "card");
      add(c, status(s.status), el("h3", null, s.title), el("p", null, s.context),
          st.dec ? decCard(st.dec, "dc") : st.out ? add(el("div", "dc"), el("h3", null, st.out.title), typeof st.out.text === "string" ? el("p", "wy", st.out.text) : null) : null,
          typeof s.limit === "string" ? el("p", "plim", T("Where it stops") + ": " + s.limit) : null);
      box.appendChild(c);
    });
    pall = add(el("div", "pall"), el("h2", null, T("Scenarios and their decisions")), box);
  })();
  add(sections.main, banner, add(grid, colL, colC, colR), srcsEl, pall);

  function clock(t){
    var m = /^(\d\d):(\d\d)$/.exec(S(cur.clock_start)), k = clamp(N(cur.time_scale, 1), 1, 3600), s = Math.floor(t * k + 1e-6);
    if (!m) return "T+" + two(Math.floor(s / 60)) + ":" + two(s % 60);
    s = (s + (+m[1]) * 3600 + (+m[2]) * 60) % 86400;
    return two(Math.floor(s / 3600)) + ":" + two(Math.floor(s % 3600 / 60)) + (k >= 30 ? "" : ":" + two(s % 60));
  }
  function mmss(t){ t = Math.floor(t + 1e-6); return Math.floor(t / 60) + ":" + two(t % 60); }
  function idxAt(t){ var n = 0; while (n < steps.length && N(steps[n].t, 0) <= t + 1e-9) n++; return n; }
  function compute(n){ return computeState(steps, n); }
  function decCard(d, cls){
    var v = pick(VERD, d.verdict, "info"), card = el("div", cls), ev = recs(d.evidence).slice(0, 6), list;
    add(card, el("span", "vd tc-" + v, own(VL, v) && typeof VL[v] === "string" ? VL[v] : v), el("h3", null, d.title));
    arr(d.why).slice(0, 3).forEach(function(x){ if (typeof x === "string") card.appendChild(el("p", "wy", x)); });
    if (ev.length){
      list = el("ul", "ev"); list.setAttribute("aria-label", T("Evidence"));
      ev.forEach(function(x){ list.appendChild(add(el("li", x.ok === true ? "y" : "n"), icon(x.ok === true ? "yes" : "no"), el("span", null, x.text))); });
      card.appendChild(list);
    }
    if (isRec(d.key)) add(card, add(el("div", "ky"), el("b", null, d.key.value), onSrc(el("span", null, d.key.meaning), d.key), basisTag(d.key)));
    if (typeof d.record === "string") card.appendChild(el("p", "m rc", T("Record") + " " + d.record));
    return card;
  }
  function paintPanels(st, n){
    var o, d, v, card, ev, list, id;
    clear(capEl); capEl.className = "cap";
    if (st.out){
      o = el("div", "out t-" + pick(TONES, st.out.tone, "dim"));
      capEl.appendChild(add(o, el("b", null, st.out.title), typeof st.out.text === "string" ? el("span", null, st.out.text) : null));
    } else if (st.caption) capEl.textContent = st.caption;
    else { capEl.classList.add("idle"); capEl.textContent = S(cur.context); }
    for (id in roEls){ o = st.ro[id]; roEls[id].textContent = o ? S(o.value) : "-"; roEls[id].className = o && pick(TONES, o.tone, null) ? "tc-" + o.tone : ""; }
    for (id in entRows){ clear(entRows[id]); if (st.ent[id]) entRows[id].appendChild(chip(st.ent[id].state, st.ent[id].tone)); }
    clear(decBox);
    decBox.appendChild(st.dec ? decCard(st.dec, "dc" + (playing && st.decAt !== decAt ? " enter" : "")) : el("div", "dc none", T("No decision yet")));
    clear(noteEl); add(noteEl, el("b", null, T("Notes")), el("span", null, st.note || "-"));
    decAt = st.decAt;
    clear(logBox);
    if (!st.log.length) logBox.appendChild(el("div", "lg0", T("Nothing logged yet")));
    st.log.slice().reverse().forEach(function(x, k){
      var b = btn("lg" + (playing && k === 0 && st.log.length > logN ? " enter" : ""));
      add(b, el("span", "tm", clock(x.t)), add(el("span", "ln"), typeof x.e.chip === "string" ? chip(x.e.chip, x.e.tone) : null, el("span", null, x.e.text)));
      b.addEventListener("click", function(){ seek(x.t); });
      logBox.appendChild(b);
    });
    logN = st.log.length;
    ticks.forEach(function(k){ k.el.classList.toggle("past", k.i < n); });
  }
  function paintClock(){
    var p = (dur ? clamp(time / dur, 0, 1) * 100 : 0).toFixed(3) + "%";
    clk.textContent = clock(time); fill.style.width = p; head.style.left = p; tm.textContent = mmss(time) + " / " + mmss(dur);
    track.setAttribute("aria-valuenow", time.toFixed(1)); track.setAttribute("aria-valuetext", clock(time));
  }
  function paintPlayer(){
    clear(playB); playB.appendChild(icon(playing ? "pause" : "play")); playB.setAttribute("aria-label", T(playing ? "Pause" : "Play"));
    playB.className = "ib" + (playing ? "" : " key"); spdB.textContent = speed + "×";
  }
  function paintStatic(){
    h2.textContent = S(cur.title);
    clear(mark); mark.appendChild(built ? status(cur.status) || el("span") : status("simulated"));
    clear(bmark); bmark.appendChild(status(cur.status) || el("span"));
    scBtns.forEach(function(b, i){ b.el.setAttribute("aria-current", i === ci ? "true" : "false"); b.sl.hidden = !built; });
    segBtns.forEach(function(b){ b[0].setAttribute("aria-pressed", b[1] === built ? "true" : "false"); });
    banner.hidden = !built;
    clear(briefEl);
    recs(cur.brief).slice(0, 4).forEach(function(x){ add(briefEl, el("dt", null, x.label), el("dd", null, x.text)); });
    if (typeof cur.limit === "string") add(briefEl, el("dt", null, T("Where it stops")), el("dd", "lim", cur.limit));
  }
  function render(force){
    var n = idxAt(time), st;
    if (force || n !== shown){ shown = n; st = compute(n); paintPanels(st, n); stage.paint(st, st.ent); FX.paint(st); }
    stage.frame(time); FX.frame(time); paintClock();
  }
  /* The clock: one animation frame at a time while playing, or one timeout per step where motion is reduced.
     It is the only timer on the page, and it is cancelled on pause, at the end and when the tab is hidden.
     A tour plays the scenarios one after the other: at the end of each it stops until the viewer continues, or
     waits the pause the data sets, and that wait is counted on this same clock. */
  function toHash(){                                   /* the scenario shown and the time, as the page's own fragment: a plain id, a number */
    var id = S(cur.id);
    if (!live || bare || !PLAIN.test(id)) return;
    try { window.history.replaceState(null, "", "#" + id + (time > .05 && time < dur ? "@" + (Math.round(time * 10) / 10) : "")); } catch (e) {}
  }
  function fromHash(){
    var m = HASH.exec(window.location.hash || ""), i;
    if (!m) return false;
    for (i = 0; i < SC.length; i++) if (SC[i].id === m[1]){
      if (i !== ci || !steps.length) load(i);
      if (m[2] !== undefined){ pause(); time = clamp(parseFloat(m[2]), 0, dur); render(false); }
      return true;
    }
    return false;
  }
  function pause(){
    playing = false;
    if (raf) window.cancelAnimationFrame(raf);
    if (timer) window.clearTimeout(timer);
    raf = 0; timer = 0; paintPlayer(); toHash();
  }
  function follow(){ return tour && ci < SC.length - 1; }
  function finish(){                                   /* the scenario shown has reached its end: true when the clock goes on, to the next one */
    wait = 0;
    if (tour && !follow()){ tour = false; paintTour(); }
    return follow() && TOURP > 0;
  }
  function tick(now){
    var dt;
    raf = 0;
    if (!playing) return;
    dt = clamp((now - last) / 1000, 0, .25) * FAST; last = now;
    if (time < dur){
      time = Math.min(dur, time + dt * speed); render(false);
      if (time >= dur && !finish()){ pause(); return; }
    } else { wait += dt; if (wait >= TOURP){ load(ci + 1); play(); return; } }
    raf = window.requestAnimationFrame(tick);
  }
  function hop(){
    var n = idxAt(time), next = n < steps.length ? N(steps[n].t, 0) : dur, held = time >= dur;
    timer = window.setTimeout(function(){
      timer = 0;
      if (!playing) return;
      if (held){ load(ci + 1); play(); return; }
      time = Math.min(dur, next); render(false);
      if (time >= dur && !finish()) pause(); else hop();
    }, held ? clamp(TOURP * 1000 / FAST, 16, 30000) : clamp((next - time) * 1000 / speed / FAST, FAST > 1 ? 16 : 300, 6000));
  }
  function play(){
    if (playing) return;
    if (time >= dur){ if (follow()) load(ci + 1); else time = 0; }
    playing = true; wait = 0; paintPlayer(); render(false);
    if (REDUCED) hop(); else { last = window.performance.now(); raf = window.requestAnimationFrame(tick); }
  }
  function seek(t){
    var was = playing;
    pause(); time = clamp(t, 0, dur); render(false);
    if (was && time < dur) play(); else toHash();
  }
  function paintTour(){ if (tourB) tourB.setAttribute("aria-pressed", tour ? "true" : "false"); }
  function startTour(){ tour = !tour; paintTour(); if (tour){ show("main"); load(0); play(); } }
  function load(i){
    var lastT = 0;
    pause();
    ci = clamp(i, 0, Math.max(SC.length - 1, 0)); cur = SC[ci] || O(); steps = recs(cur.steps).slice(0, 40);
    steps.forEach(function(s){ lastT = Math.max(lastT, N(s.t, 0)); });
    dur = clamp(Math.max(N(cur.duration, 0), lastT + 3), 1, 900); time = 0; shown = -1; decAt = -1; logN = 0; wait = 0;
    ticks.forEach(function(k){ track.removeChild(k.el); });
    ticks = [];
    steps.forEach(function(s, k){
      if (!(typeof s.caption === "string" || isRec(s.log) || isRec(s.decision) || isRec(s.outcome))) return;
      var t = N(s.t, 0), tn = isRec(s.decision) ? pick(VERD, s.decision.verdict, null) : isRec(s.outcome) ? pick(TONES, s.outcome.tone, null) : null, b = btn("tk" + (tn ? " t-" + tn : ""));
      b.setAttribute("aria-label", clock(t) + " " + (typeof s.caption === "string" ? s.caption : isRec(s.log) ? S(s.log.text) : isRec(s.decision) ? S(s.decision.title) : S(s.outcome.title)));
      b.setAttribute("tabindex", "-1"); b.style.left = (t / dur * 100).toFixed(3) + "%";
      b.addEventListener("click", function(){ seek(t); });
      track.insertBefore(b, head); ticks.push({el: b, i: k, t: t});
    });
    track.setAttribute("aria-valuemax", dur.toFixed(1));
    stage.load(cur); paintStatic(); FX.load(steps, compute); render(true); toHash();
  }
  function layout(){
    if (!bare && narrowQ && narrowQ.matches) stageEl.style.height = stage.height(stageEl.clientWidth) + "px"; else stageEl.style.removeProperty("height");
    stage.layout();
    if (FX.measure()) render(true); else FX.frame(time);          /* where a cursor or a camera goes is measured again on the new layout */
    diagrams.forEach(function(d){ d.layout(); });
  }
  function show(v){
    var id;
    if (!sections[v]) return;
    if (v !== "main") pause();
    for (id in sections){ sections[id].classList.toggle("on", id === v); tabBtns[id].setAttribute("aria-selected", id === v ? "true" : "false"); }
    window.scrollTo(0, 0); layout();
  }
  function near(dir){                                  /* the event before or after the time shown */
    var t = dir > 0 ? dur : 0, i;
    for (i = 0; i < ticks.length; i++){
      if (dir > 0 && ticks[i].t > time + 1e-6){ t = ticks[i].t; break; }
      if (dir < 0 && ticks[i].t < time - 1e-6) t = ticks[i].t;
    }
    seek(t);
  }
  function at(ev){ var r = track.getBoundingClientRect(); return clamp((ev.clientX - r.left) / Math.max(r.width, 1), 0, 1) * dur; }
  playB.addEventListener("click", function(){ if (playing) pause(); else play(); });
  restB.addEventListener("click", function(){ pause(); time = 0; render(true); toHash(); });
  spdB.addEventListener("click", function(){ speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]; paintPlayer(); if (playing && REDUCED){ pause(); play(); } });
  track.addEventListener("pointerdown", function(ev){
    if (ev.target !== track && ev.target !== fill) return;
    drag = true; pause();
    try { track.setPointerCapture(ev.pointerId); } catch (e) {}
    time = at(ev); render(false);
  });
  track.addEventListener("pointermove", function(ev){ if (drag){ time = at(ev); render(false); } });
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(function(n){ track.addEventListener(n, function(){ if (drag){ drag = false; toHash(); } }); });
  track.addEventListener("keydown", function(ev){
    if (ev.key === "ArrowRight" || ev.key === "ArrowLeft"){ ev.preventDefault(); near(ev.key === "ArrowRight" ? 1 : -1); }
    else if (ev.key === "Home"){ ev.preventDefault(); seek(0); } else if (ev.key === "End"){ ev.preventDefault(); seek(dur); }
  });
  document.addEventListener("keydown", function(ev){
    var t = ev.target, tag = t && t.tagName, k = ev.key;
    if (bare) return;
    if (k === " " && tag !== "BUTTON" && sections.main.classList.contains("on")){ ev.preventDefault(); if (playing) pause(); else play(); }
    else if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    else if ((k === "t" || k === "T") && tourB) tourB.click();
    else if ((k === "n" || k === "N") && noteB) noteB.click();
    else if ((k === "p" || k === "P") && provB) provB.click();
  });
  window.addEventListener("hashchange", fromHash);
  document.addEventListener("visibilitychange", function(){ if (document.hidden) pause(); });
  window.addEventListener("resize", layout);
  window.addEventListener("beforeprint", layout);
  if (typeof window.matchMedia === "function" && typeof window.matchMedia("print").addEventListener === "function") window.matchMedia("print").addEventListener("change", layout);
  if (typeof window.ResizeObserver === "function") new window.ResizeObserver(layout).observe(stageEl);

  /* how it works, why it matters, compared */
  (function(){
    var h = D.how, y = D.why, c = D.compared, v, dg, cards, t, tr, m;
    if (isRec(h)){
      v = add(el("div", "view"), onSrc(el("h1", null, h.claim), h), el("p", "lead", h.text));
      if (isRec(h.diagram)){ dg = diagram(h.diagram, false); diagrams.push(dg); v.appendChild(add(el("div", "box"), dg.el)); }
      cards = el("div", "cards");
      recs(h.steps).slice(0, 6).forEach(function(x, i){ cards.appendChild(add(el("div", "card"), el("span", "no", two(i + 1)), el("h3", null, x.title), el("p", null, x.text))); });
      sections.how.appendChild(add(v, cards.firstChild ? cards : null));
    }
    if (isRec(y)){
      v = add(el("div", "view"), onSrc(el("h1", null, y.claim), y), typeof y.text === "string" ? el("p", "lead", y.text) : null);
      v.appendChild(add(el("div", "duo"), add(el("div", "card"), el("h3", null, rec(y.left).title), bullets(rec(y.left).items)), add(el("div", "card key"), el("h3", null, rec(y.right).title), bullets(rec(y.right).items))));
      if (isRec(y.measure)){
        m = y.measure;
        v.appendChild(add(el("div", "msr"), el("h2", null, m.label), add(el("div", "duo"), add(el("div", "card"), figure(m.today, false, T("Today"))), add(el("div", "card key"), figure(m["with"], true, T("With the product"))))));
      }
      sections.why.appendChild(v);
    }
    if (isRec(c)){
      v = add(el("div", "view"), onSrc(el("h1", null, c.claim), c), typeof c.text === "string" ? el("p", "lead", c.text) : null);
      t = el("table", "mx"); tr = el("tr"); tr.appendChild(el("th"));
      arr(c.capabilities).slice(0, 8).forEach(function(x){ tr.appendChild(el("th", null, S(x))); });
      t.appendChild(add(el("thead"), tr));
      m = el("tbody");
      recs(c.rows).slice(0, 10).forEach(function(r){
        var row = el("tr", r.us === true ? "us" : null), names = arr(r.examples).filter(function(x){ return typeof x === "string"; }).slice(0, 6);
        row.appendChild(add(el("td"), el("b", null, r.label), names.length ? el("span", null, names.join(", ")) : null));
        arr(c.capabilities).slice(0, 8).forEach(function(x, i){ row.appendChild(add(el("td"), cell(arr(r.cells)[i]))); });
        m.appendChild(row);
      });
      v.appendChild(add(el("div", "tw"), add(t, m)));
      tr = el("div", "lgd"); tr.appendChild(el("span", null, T("Legend")));
      ["full", "partial", "none", "unknown"].forEach(function(k){ tr.appendChild(add(el("span"), cell(k), el("span", null, T(k)))); });
      sections.compared.appendChild(add(v, tr, typeof c.note === "string" ? el("p", "note", c.note) : null));
    }
    if (sections.sources){                             /* the one list of sources, and where what is shown came from */
      v = add(el("div", "view"), el("h1", null, T("Sources")), sourceList());
      m = sources();
      if (m.length) v.appendChild(add(el("div", "wis"), el("h2", null, T("What is shown")), bullets(m)));
      sections.sources.appendChild(v);
      SRC.go = function(n){ show("sources"); flashSrc(n); };
    }
  })();
  paintPlayer(); show("main");
  if (!fromHash()) load(0);
  live = true;
  expose({get ready(){ return PENDING === 0; }, mode: "demonstration", aspect: null, frame: null, scenarios: Object.freeze(SC.map(function(s){ return S(s.id); })), fast: setFast,
          get duration(){ return dur; }, get poster(){ return dur; },
          scenario: function(id){ var i; for (i = 0; i < SC.length; i++) if (typeof id === "string" && SC[i].id === id){ load(i); return true; } return false; },
          seek: function(t){ pause(); time = clamp(N(t, 0), 0, dur); render(false); return time; },
          chrome: function(on){                        /* false: the stage alone, its caption as a lower third, the status of the scenario in a corner */
            bare = on === false;
            if (bare){ pause(); tour = false; paintTour(); show("main"); root.setAttribute("data-bare", "1"); root.setAttribute("data-still", "1"); }
            else { root.removeAttribute("data-bare"); root.removeAttribute("data-still"); }
            layout(); render(true); return !bare;
          }});
}

/* ---- clip: one feature, one job, a frame made to be posted. A scenario with a camera and no panel beside it: the
   stage fills a frame of a fixed aspect, the caption is a lower third, the end card names the feature. The state of
   the feature, as it was read at the code host, decides the stamp: none for a released feature, "coming soon" for
   one that is merged or in build, "concept" for one that is planned. The stamp is in a corner of every frame and on
   the end card, and nothing in the data or in the interface removes it ---- */
function clip(){
  var ASPECTS = ["16:9","1:1","4:5","9:16"], AS = pick(ASPECTS, D.aspect, "16:9"), FR = [[960, 540], [540, 540], [540, 675], [540, 960]][ASPECTS.indexOf(AS)];
  var FEAT = rec(D.feature), END = rec(D.end), PROD = rec(D.product), STG = rec(D.stage), steps = recs(D.steps).slice(0, 40), STATE = pick(["planned","in build","merged","released"], FEAT.state, "planned");
  var WORD = STATE === "released" ? null : STATE === "planned" ? "Concept" : "Coming soon", FID = pick(["wireframe","styled","captured"], D.fidelity, "wireframe");
  var dur = clamp(N(D.duration, 10), 1, 30), endAt = clamp(N(END.at, dur - 2), 0, dur), loop = D.loop === true, time = 0, playing = false, shown = -1, raf = 0, timer = 0, last = 0, drag = false, still = false, state = null;
  var wrap = el("main", "cw"), fr = el("div", "cf a-" + AS.replace(":", "x")), stageEl = el("div", "stage k-" + pick(["map","screen","flow","object"], STG.kind, "map")), camEl = el("div", "cam"), hostEl = el("div", "sth");
  var lt = el("div", "lt"), ltT = el("b"), ec = el("div", "ec"), wm = el("div", "wm", PROD.name), rule = el("i"), fl = el("div", "fl", END.line), ecS, ctl = el("div", "cc"), player = el("div", "player"), info = el("div", "ci");
  var playB = btn("ib key", T("Play")), restB = btn("ib", T("Restart")), provB = recs(D.assets).length ? btn("ib", T("Provenance")) : null, track = el("div", "track"), fill = el("div", "fill"), head = el("div", "head"), tm = el("span", "tm"), stage, FX;
  function stamp(){ return WORD ? el("span", "stp" + (WORD === "Concept" ? " concept" : ""), W(WORD)) : null; }
  document.body.className = "cl";
  fr.style.width = FR[0] + "px"; fr.style.height = FR[1] + "px";
  stageEl.appendChild(add(camEl, hostEl));
  stage = stageOf(hostEl, STG, 26); FX = fxLayer(camEl, stage);
  ecS = stamp(); ec.hidden = true;
  add(fr, stageEl, el("div", "cfs"), add(lt, ltT), add(ec, wm, rule, fl, ecS), stamp());
  track.setAttribute("role", "slider"); track.setAttribute("tabindex", "0"); track.setAttribute("aria-label", T("Timeline")); track.setAttribute("aria-valuemin", "0"); track.setAttribute("aria-valuemax", dur.toFixed(1));
  restB.appendChild(icon("restart"));
  if (provB) provB.appendChild(icon("info"));
  add(ctl, add(player, playB, restB, add(track, fill, head), tm, provB), add(info, themeButton()));
  ctl.hidden = true; ctl.setAttribute("aria-label", T("Controls"));
  (function(){
    var refs = arr(FEAT.refs).filter(function(x){ return typeof x === "string"; }).slice(0, 8);
    [T("Feature") + ": " + S(FEAT.title) + " (" + S(FEAT.id) + ")", W(STATE) + (typeof FEAT.release === "string" ? " · " + FEAT.release : ""), refs.join(", "),
     T("read") + ": " + S(FEAT.source) + " · " + S(FEAT.read_on), T("Fidelity") + ": " + T(FID) + " · " + AS].concat(sources()).forEach(function(x){ if (x) info.appendChild(el("span", null, x)); });
  })();
  add(app, add(wrap, fr), ctl);

  function idxAt(t){ var n = 0; while (n < steps.length && N(steps[n].t, 0) <= t + 1e-9) n++; return n; }
  function mmss(t){ return Math.floor(t / 60) + ":" + two(Math.floor(t % 60)) + "." + Math.floor(t * 10 % 10); }
  function overlays(){                                 /* the lower third and the end card: each opacity and offset is a function of the time */
    var st = state, has = !!(st && st.caption), p = has ? (st.capAt <= 0 ? 1 : ease(clamp((time - st.capAt) / .35, 0, 1))) : 0, q = clamp((time - endAt) / .45, 0, 1);
    ltT.textContent = has ? st.caption : "";
    lt.style.opacity = (p * (1 - clamp((time - endAt + .25) / .25, 0, 1))).toFixed(3); lt.style.transform = "translateY(" + ((1 - p) * 10).toFixed(2) + "px)";
    ec.hidden = q <= 0; ec.style.opacity = ease(q).toFixed(3);
    [[wm, .1], [rule, .22], [fl, .32], [ecS, .5]].forEach(function(x){
      var e = ease(clamp((time - endAt - x[1]) / .45, 0, 1));
      if (x[0]){ x[0].style.opacity = e.toFixed(3); x[0].style.transform = "translateY(" + ((1 - e) * 12).toFixed(2) + "px)"; }
    });
  }
  function paintClock(){
    var p = (clamp(time / dur, 0, 1) * 100).toFixed(3) + "%";
    fill.style.width = p; head.style.left = p; tm.textContent = mmss(time) + " / " + mmss(dur); track.setAttribute("aria-valuenow", time.toFixed(1));
  }
  function paintPlayer(){
    clear(playB); playB.appendChild(icon(playing ? "pause" : "play")); playB.setAttribute("aria-label", T(playing ? "Pause" : "Play")); playB.className = "ib" + (playing ? "" : " key");
  }
  function render(force){
    var n = idxAt(time);
    if (force || n !== shown){ shown = n; state = computeState(steps, n); stage.paint(state, state.ent); FX.paint(state); }
    stage.frame(time); FX.frame(time); overlays(); paintClock();
  }
  /* The clock: the same one as a demonstration's. One animation frame at a time while playing, or one timeout per
     step where motion is reduced; cancelled on pause, at the end and when the tab is hidden. */
  function pause(){
    playing = false;
    if (raf) window.cancelAnimationFrame(raf);
    if (timer) window.clearTimeout(timer);
    raf = 0; timer = 0; paintPlayer();
  }
  function tick(now){
    raf = 0;
    if (!playing) return;
    time += clamp((now - last) / 1000, 0, .25) * FAST; last = now;
    if (time >= dur){
      if (!loop){ time = dur; render(false); pause(); return; }
      time = 0;
    }
    render(false); raf = window.requestAnimationFrame(tick);
  }
  function hop(){
    var n = idxAt(time), next = n < steps.length ? N(steps[n].t, 0) : time < endAt + .9 ? endAt + .95 : dur;
    timer = window.setTimeout(function(){
      timer = 0;
      if (!playing) return;
      time = Math.min(dur, next); render(false);
      if (time >= dur) pause(); else hop();
    }, clamp((next - time) * 1000 / FAST, FAST > 1 ? 16 : 300, 6000));
  }
  function play(){
    if (playing) return;
    if (time >= dur) time = 0;
    playing = true; paintPlayer(); render(false);
    if (REDUCED) hop(); else { last = window.performance.now(); raf = window.requestAnimationFrame(tick); }
  }
  function show(t){ pause(); time = clamp(N(t, 0), 0, dur); render(false); return time; }
  function fit(){                                      /* the frame keeps its own size and is scaled to the window */
    var k = Math.min(window.innerWidth / FR[0], (window.innerHeight - (ctl.hidden ? 0 : ctl.offsetHeight)) / FR[1]) || 1;
    fr.style.top = ctl.hidden ? "50%" : "calc(50% - " + (ctl.offsetHeight / 2).toFixed(1) + "px)";
    fr.style.transform = "translate(-50%,-50%) scale(" + k.toFixed(5) + ")";
    stage.layout(); FX.measure(); render(true);
  }
  function at(ev){ var r = track.getBoundingClientRect(); return clamp((ev.clientX - r.left) / Math.max(r.width, 1), 0, 1) * dur; }
  playB.addEventListener("click", function(){ if (playing) pause(); else play(); });
  restB.addEventListener("click", function(){ show(0); });
  if (provB) provB.addEventListener("click", function(){ if (root.hasAttribute("data-prov")) root.removeAttribute("data-prov"); else root.setAttribute("data-prov", "1"); });
  track.addEventListener("pointerdown", function(ev){
    if (ev.target !== track && ev.target !== fill) return;
    drag = true;
    try { track.setPointerCapture(ev.pointerId); } catch (e) {}
    show(at(ev));
  });
  track.addEventListener("pointermove", function(ev){ if (drag) show(at(ev)); });
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(function(n){ track.addEventListener(n, function(){ drag = false; }); });
  fr.addEventListener("click", function(){ if (still) return; if (playing) pause(); else play(); });
  document.addEventListener("keydown", function(ev){
    var k = ev.key, tag = ev.target && ev.target.tagName;
    if (ev.metaKey || ev.ctrlKey || ev.altKey || still) return;
    if (k === " " && tag !== "BUTTON"){ ev.preventDefault(); if (playing) pause(); else play(); }
    else if (k === "c" || k === "C"){ ctl.hidden = !ctl.hidden; fit(); }
    else if (k === "p" || k === "P"){ if (root.hasAttribute("data-prov")) root.removeAttribute("data-prov"); else root.setAttribute("data-prov", "1"); }
    else if (k === "Home"){ ev.preventDefault(); show(0); }
    else if (k === "End"){ ev.preventDefault(); show(dur); }
    else if (k === "ArrowRight" || k === "ArrowLeft"){ ev.preventDefault(); show(time + (k === "ArrowRight" ? .5 : -.5)); }
  });
  document.addEventListener("visibilitychange", function(){ if (document.hidden) pause(); });
  window.addEventListener("resize", fit);
  stage.load({steps: steps}); stage.layout();
  FX.load(steps, function(n){ return computeState(steps, n); });
  paintPlayer(); fit();
  expose({get ready(){ return PENDING === 0; }, mode: "clip", aspect: AS, frame: Object.freeze([FR[0], FR[1]]), scenarios: Object.freeze([]), fast: setFast,
          get duration(){ return dur; }, get poster(){ return Math.max(0, endAt - .05); },
          scenario: function(){ return false; }, seek: show,
          chrome: function(on){                        /* false: no control, no style that moves by itself; the stamp stays */
            still = on === false;
            if (still){ pause(); ctl.hidden = true; root.setAttribute("data-still", "1"); } else root.removeAttribute("data-still");
            fit(); return !still;
          }});
  if (REDUCED) show(Math.max(0, endAt - .05)); else play();
}

/* ---- direction: a paged deck ---- */
function deck(){
  var PG = recs(D.pages).slice(0, 60), CH = recs(D.chapters).slice(0, 8), chBy = byId(CH), inCh = O(), n = PG.length + (SRC.list.length ? 1 : 0), at = 0, PROD = rec(D.product);
  var wrap = el("div", "deck"), topEl = el("header", "dkt"), main = el("main", "dkm"), nav = el("nav", "dkn"), eb = el("span", "eb"), ps = el("span", "ps"), dots = el("div", "dots");
  var prevB = btn("ib", T("Previous")), nextB = btn("ib", T("Next")), cntB = btn("cnt-b", T("Index")), ix = el("div", "ix"), pages = [], dotEls = [], ixRows = [];
  PG.forEach(function(p, i){ if (typeof p.chapter === "string" && chBy[p.chapter]) (inCh[p.chapter] || (inCh[p.chapter] = [])).push(i); });
  function when(){
    var m = /^(\d{4})-(\d{2})/.exec(S(D.generated));
    if (!m) return "";
    try { return new Date(Date.UTC(+m[1], +m[2] - 1, 1)).toLocaleDateString(root.lang || "en", {month: "long", year: "numeric", timeZone: "UTC"}); } catch (e) { return m[0]; }
  }
  eb.textContent = [S(PROD.name), S(D.topic), when()].filter(Boolean).join(" · ");
  add(topEl, eb, el("span", "stamp" + (D.stamp === "final" ? " final" : ""), T(D.stamp === "final" ? "Final" : "Draft")), ps, themeButton());
  prevB.appendChild(icon("prev")); nextB.appendChild(icon("next"));
  add(nav, prevB, dots, cntB, nextB);
  function frame(w, size){
    w = rec(w);
    var h = el("div", "wfh"), f = wire(w.frame, w.blocks, null);
    h.style.setProperty("--wfs", size + "px");
    return add(h, f.el);
  }
  function page(p, i){
    var k = pick(["cover","compare","objections","patterns","options","screens","decision","roadmap","text"], p.kind, "text"), s = el("section", "pg" + (k === "cover" ? " cover" : "")), box, t, tr, body, opts, pk, c;
    c = typeof p.chapter === "string" ? chBy[p.chapter] : null;
    add(s, add(el("div", "pgh"), el("span", null, eb.textContent), el("span", null, (c ? c.id + " \u00b7 " + S(c.name) + " \u00b7 " : "") + (i + 1) + " / " + n),
        el("span", "stamp" + (D.stamp === "final" ? " final" : ""), T(D.stamp === "final" ? "Final" : "Draft"))));
    add(s, el("h1", null, p.title), typeof p.text === "string" ? el("p", "lead", p.text) : null, pick(STATUSES, p.status, null) ? add(el("p", "note"), status(p.status)) : null);
    if (k === "cover"){
      box = el("div", "cards");
      CH.forEach(function(c){
        var b = btn("card ch");
        add(b, el("span", "lt", c.id), el("h3", null, c.name), el("p", null, S(c.text)), add(el("span", "tag"), el("span", null, T("Decision asked") + ": " + S(c.decision))));
        b.addEventListener("click", function(){ if (inCh[c.id]) go(inCh[c.id][0]); });
        box.appendChild(b);
      });
      s.appendChild(box);
    } else if (k === "compare"){
      opts = arr(p.options).slice(0, 3); pk = typeof p.pick === "number" ? p.pick : -1;
      t = el("table"); tr = el("tr"); tr.appendChild(el("th"));
      opts.forEach(function(x, j){ tr.appendChild(el("th", j === pk ? "pk" : null, S(x))); });
      body = el("tbody");
      recs(p.rows).slice(0, 12).forEach(function(r){
        var row = add(el("tr"), add(el("td"), el("span", null, r.dimension), basisTag(r)));
        opts.forEach(function(x, j){ row.appendChild(el("td", j === pk ? "pk" : null, S(arr(r.cells)[j]))); });
        body.appendChild(row);
      });
      add(s, add(el("div", "tw"), add(t, add(el("thead"), tr), body)), typeof p.footnote === "string" ? el("p", "note", p.footnote) : null);
    } else if (k === "objections"){
      box = el("div", "obs");
      recs(p.items).slice(0, 8).forEach(function(o){
        var st = pick(["answered","open","moved"], o.status, "open"), c = chBy[o.chapter], last = el("div", "stt");
        add(last, chip(T(st === "moved" ? "moved to chapter" : st) + (st === "moved" && c ? " " + c.id : ""), st === "answered" ? "ok" : st === "open" ? "warn" : "info"),
            st === "open" && typeof o.who === "string" ? el("div", null, T("To confirm") + ": " + o.who) : st === "moved" && c ? el("div", null, S(c.name)) : null);
        box.appendChild(add(el("div", "ob"), add(el("div"), el("span", "k", T("Said against") + (typeof o.by === "string" ? " · " + o.by : "")), el("div", "sd", o.said)),
            add(el("div"), el("span", "k", T("Answer")), el("div", "an", typeof o.answer === "string" ? o.answer : "-")), last));
      });
      s.appendChild(box);
    } else if (k === "patterns"){
      box = el("div", "cards");
      recs(p.items).slice(0, 6).forEach(function(x){
        var names = el("div", "nm");
        arr(x.names).slice(0, 8).forEach(function(nm){ if (typeof nm === "string") names.appendChild(el("span", "tag", nm)); });
        box.appendChild(add(el("div", "card pat"), frame(x.wire, 8.5), el("h3", null, x.title), typeof x.count === "string" ? el("div", "ct", x.count) : null, names.firstChild ? names : null, el("p", null, x.line)));
      });
      s.appendChild(box);
    } else if (k === "options"){
      box = el("div", "cards");
      recs(p.items).slice(0, 4).forEach(function(x){
        box.appendChild(add(el("div", "card opt" + (x.recommended === true ? " rec" : "")), x.recommended === true ? el("span", "rc", T("Recommended")) : null, el("h3", null, x.label), el("p", null, x.text),
            el("h4", null, T("Gains")), bullets(x.gains, "g"), el("h4", null, T("Costs")), bullets(x.costs, "c")));
      });
      add(s, box, typeof p.note === "string" ? el("p", "note", p.note) : null);
    } else if (k === "screens"){
      box = el("div", "scrs");
      recs(p.items).slice(0, 5).forEach(function(x, j){ box.appendChild(add(el("div", "scr"), frame(x.wire, 10), el("span", "no", two(j + 1)), el("p", null, x.caption))); });
      s.appendChild(box);
    } else if (k === "decision"){
      box = el("div");
      recs(p.options).slice(0, 4).forEach(function(x, j){ box.appendChild(add(el("div", "card"), el("span", "no", String.fromCharCode(97 + j)), el("h3", null, x.label), el("p", null, x.text))); });
      box.className = "cards col";
      s.appendChild(add(el("div", "ask"), add(el("div", "card key"), el("span", "no", T("What is asked")), el("p", "q", p.ask),
          add(el("dl", "kv"), el("dt", null, T("Asked of")), el("dd", null, p.of), el("dt", null, T("By when")), el("dd", null, p.by), el("dt", null, T("If nobody decides")), el("dd", null, p["default"]))), box));
    } else if (k === "roadmap"){
      box = el("ol", "rm");
      recs(p.items).slice(0, 8).forEach(function(x, j){
        box.appendChild(add(el("li"), el("span", "no", two(j + 1)), add(el("div"), add(el("div", "hd2"), el("b", null, x.label), status(x.status), typeof x.date === "string" && typeof p.date_owner === "string" ? el("span", "tag q", x.date) : null), el("p", null, x.text)),
            add(el("div", "er"), el("span", "k", T("Earns")), el("div", null, x.earns))));
      });
      add(s, box, typeof p.date_owner === "string" ? el("p", "src", T("Dates from") + ": " + p.date_owner) : null);
    } else {
      body = el("div", "prose");
      arr(p.paragraphs).slice(0, 6).forEach(function(x){ if (typeof x === "string") body.appendChild(el("p", null, x)); });
      if (Array.isArray(p.bullets)) body.appendChild(bullets(p.bullets.slice(0, 8)));
      box = el("div", "figs");
      recs(p.figures).slice(0, 3).forEach(function(f){ box.appendChild(figure(f, true, null)); });
      add(s, body.firstChild ? body : null, box.firstChild ? box : null);
    }
    onSrc(s.querySelector("h1"), p);
    return s;
  }
  PG.forEach(function(p, i){
    var s = page(p, i), d = btn("dot" + (i && PG[i - 1].chapter !== p.chapter ? " g" : ""), (i + 1) + " " + S(p.title));
    d.addEventListener("click", function(){ go(i); });
    pages.push(s); main.appendChild(s); dotEls.push(d); dots.appendChild(d);
  });
  if (SRC.list.length) (function(){                    /* the last page: the one numbered list of sources */
    var i = PG.length, s = el("section", "pg"), d = btn("dot g", (i + 1) + " " + T("Sources"));
    add(s, add(el("div", "pgh"), el("span", null, eb.textContent), el("span", null, (i + 1) + " / " + n), el("span", "stamp" + (D.stamp === "final" ? " final" : ""), T(D.stamp === "final" ? "Final" : "Draft"))),
        el("h1", null, T("Sources")), sourceList());
    d.addEventListener("click", function(){ go(i); });
    pages.push(s); main.appendChild(s); dotEls.push(d); dots.appendChild(d);
    SRC.go = function(k){ go(i); flashSrc(k); };
  })();
  (function(){                                         /* the index: every page under its chapter */
    var close = btn("ib", T("Close")), grp = null, lastCh = null;
    close.appendChild(icon("no")); close.addEventListener("click", function(){ ix.hidden = true; cntB.focus(); });
    ix.appendChild(add(el("div", "ixh"), el("h2", null, T("Index")), close));
    PG.concat(SRC.list.length ? [{title: T("Sources")}] : []).forEach(function(p, i){
      var c = typeof p.chapter === "string" ? chBy[p.chapter] : null, key = c ? c.id : "", r = btn("ixr");
      if (!grp || key !== lastCh){ grp = el("div", "grp"); if (c) grp.appendChild(el("span", null, c.id + " · " + S(c.name) + " · " + S(c.decision))); ix.appendChild(grp); lastCh = key; }
      add(r, el("span", "m", String(i + 1)), el("span", null, p.title));
      r.addEventListener("click", function(){ ix.hidden = true; go(i); });
      grp.appendChild(r); ixRows.push(r);
    });
    ix.hidden = true; ix.setAttribute("role", "dialog"); ix.setAttribute("aria-label", T("Index"));
  })();
  function go(i){
    var p, c, list;
    at = clamp(i, 0, Math.max(n - 1, 0)); p = PG[at] || O(); c = typeof p.chapter === "string" ? chBy[p.chapter] : null; list = c ? inCh[c.id] : null;
    pages.forEach(function(s, j){ s.classList.toggle("on", j === at); });
    dotEls.forEach(function(d, j){ d.classList.toggle("on", j === at); });
    ixRows.forEach(function(r, j){ r.setAttribute("aria-current", j === at ? "true" : "false"); });
    cntB.textContent = (at + 1) + " / " + n;
    ps.textContent = c ? c.id + " · " + S(c.name) + " · " + (list.indexOf(at) + 1) + " / " + list.length : "";
    prevB.disabled = at === 0; nextB.disabled = at >= n - 1;
    main.scrollTop = 0;
    try { window.history.replaceState(null, "", "#" + (at + 1)); } catch (e) {}
  }
  function fromHash(){ var m = /^#(\d{1,3})$/.exec(window.location.hash || ""); return m ? parseInt(m[1], 10) - 1 : 0; }
  prevB.addEventListener("click", function(){ go(at - 1); });
  nextB.addEventListener("click", function(){ go(at + 1); });
  cntB.addEventListener("click", function(){ ix.hidden = !ix.hidden; });
  window.addEventListener("hashchange", function(){ var i = fromHash(); if (i !== at) go(i); });
  document.addEventListener("keydown", function(ev){
    var k = ev.key, tag = ev.target && ev.target.tagName;
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (k === "Escape"){ ix.hidden = true; return; }
    if (!ix.hidden) return;
    if (k === "ArrowRight" || k === "PageDown" || (k === " " && tag !== "BUTTON")){ ev.preventDefault(); go(at + 1); }
    else if (k === "ArrowLeft" || k === "PageUp"){ ev.preventDefault(); go(at - 1); }
    else if (k === "Home"){ ev.preventDefault(); go(0); } else if (k === "End"){ ev.preventDefault(); go(n - 1); }
  });
  add(app, add(wrap, topEl, main, nav), ix);
  go(fromHash());
  expose({ready: true, mode: "direction", aspect: null, frame: null, scenarios: Object.freeze([]), duration: 0, poster: 0, fast: setFast,
          scenario: function(){ return false; }, seek: function(){ return 0; }, chrome: function(){ return true; }});
}

/* ---- prototype: a product the viewer tries, alone or as one to four ways of building the same thing. Each variant
   is a small state machine over a closed grammar: named variables of four types, screens made of the same blocks as
   everywhere else, and actions from one list that run when something is tapped. Nothing here evaluates a string: a
   placeholder is a variable and one of seven formats, a condition is one comparison, an action is one of eleven
   verbs. Time is a number the machine is advanced to, so a walkthrough is a timeline, and the frame at a time can be
   rebuilt exactly. Every run is held to caps: actions from one tap, actions in one walkthrough, rows in a list ---- */
var P_TYPES = ["number","text","boolean","list"], P_FORMATS = ["plain","integer","decimal","currency","percent","date","count"], P_OPS = ["is","is not","above","at least","below","at most"];
var P_VIAS = ["push","back","modal","fade","none"], P_KINDS = ["screen","sheet","dialog"], P_STATES = ["planned","in build","merged","released"], FIDS = ["wireframe","styled","captured"];
var P_FACTS = ["effort","dependency","risk","reversibility","what the user must do","what the user must know","works offline","built today","source in the repository","source in the design tool","other"];
var CUR = typeof D.currency === "string" && /^[A-Z]{3}$/.test(D.currency) ? D.currency : "", IMGPOOL = null, SKINS = [], PS = {captions: true, reduce: false};
function pGroup(n, dec){                               /* a number with its separators, in the manner of the page's language */
  var s = Math.abs(n).toFixed(dec), i = s.indexOf("."), a = i < 0 ? s : s.slice(0, i), b = i < 0 ? "" : s.slice(i + 1), sep = LANG === "en" ? "," : LANG === "fr" ? " " : ".", out = "";
  while (a.length > 3){ out = sep + a.slice(-3) + out; a = a.slice(0, -3); }
  return (n < 0 && Number(s) !== 0 ? "-" : "") + a + out + (b ? (LANG === "en" ? "." : ",") + b : "");
}
function pDate(v){
  var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v);
  if (!m) return v;
  try { return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).toLocaleDateString(root.lang || "en", {day: "numeric", month: "short", timeZone: "UTC"}); } catch (e) { return v; }
}
function pText(def, v, f){                             /* a variable as text, in one of the seven formats */
  if (def.type === "list") return f === "count" ? String(arr(v).length) : "";
  if (def.type === "text") return f === "date" ? pDate(S(v)) : S(v);
  if (def.type !== "number") return "";
  v = N(v, 0);
  return f === "integer" ? pGroup(Math.round(v), 0) : f === "decimal" ? pGroup(v, 2) : f === "currency" ? (CUR ? CUR + " " : "") + pGroup(v, 2)
    : f === "percent" ? pGroup(v, Math.round(v) === v ? 0 : 1) + "%" : Math.round(v) === v ? String(v) : String(Math.round(v * 100) / 100);
}
function pFill(s, M){                                  /* {name} and {name:format}, and nothing else between braces */
  if (typeof s !== "string" || s.indexOf("{") < 0) return s;
  return s.replace(/\{([A-Za-z0-9][A-Za-z0-9_.-]{0,39})(?::([A-Za-z ]{1,20}))?\}/g, function(all, name, f){
    var def = M.defs[name];
    return def ? pText(def, M.vars[name], pick(P_FORMATS, f, "plain")) : "";
  });
}
function pVal(def, v){ return def.type === "list" ? arr(v).length : def.type === "number" ? N(v, 0) : def.type === "boolean" ? v === true : S(v); }
function pTruth(c, M){                                 /* one comparison of a variable with a constant or with another variable */
  var def, other, op, a, b;
  if (!isRec(c)) return true;
  def = typeof c["var"] === "string" ? M.defs[c["var"]] : null; op = pick(P_OPS, c.op, null);
  if (!def || !op) return true;
  a = pVal(def, M.vars[def.id]);
  if (typeof c.than === "string"){ other = M.defs[c.than]; if (!other) return true; b = pVal(other, M.vars[other.id]); } else b = c.value;
  if (op === "is") return a === b;
  if (op === "is not") return a !== b;
  if (typeof a !== "number" || typeof b !== "number" || !isFinite(b)) return false;
  return op === "above" ? a > b : op === "at least" ? a >= b : op === "below" ? a < b : a <= b;
}
function pKind(s){ return pick(P_KINDS, rec(s).kind, "screen"); }
function pMax(def){ return clamp(Math.round(N(def.max, 12)), 1, 24); }
function pLo(def){ return clamp(N(def.min, -1e9), -1e9, 1e9); }
function pHi(def){ return clamp(N(def.max, 1e9), -1e9, 1e9); }
function pRow(r){ var o = O(); ["title","sub","amount"].forEach(function(k){ if (typeof r[k] === "string") o[k] = r[k].slice(0, 80); }); return o; }
function pSet(m, def, v){                              /* a value enters a variable through its type and its bounds, whatever sent it */
  m.vars[def.id] = def.type === "number" ? clamp(N(v, 0), pLo(def), pHi(def)) : def.type === "boolean" ? v === true : def.type === "text" ? chars(S(v)).slice(0, 60).join("") : recs(v).slice(0, pMax(def)).map(pRow);
}
function pCopy(vars){ var o = O(), k; for (k in vars) o[k] = vars[k]; return o; }
function pVariant(v, n){                               /* what one variant is made of: its own screens, variables, walkthroughs and tokens where it differs, the shared ones where it does not */
  var scr = O(), order = [], defs = O(), names = [], mine = byId(v.flows), never = O(), th = O(), flows = [], start = null, k;
  recs(D.screens).slice(0, 40).concat(recs(v.screens).slice(0, 40)).forEach(function(s){ if (typeof s.id !== "string") return; if (!scr[s.id]) order.push(s.id); scr[s.id] = s; });
  recs(D.state).slice(0, 24).concat(recs(v.state).slice(0, 24)).forEach(function(x){ if (typeof x.id !== "string" || P_TYPES.indexOf(x.type) < 0) return; if (!defs[x.id]) names.push(x.id); defs[x.id] = x; });
  recs(v.not_applicable).slice(0, 8).forEach(function(x){ if (typeof x.flow === "string") never[x.flow] = S(x.reason); });
  recs(D.flows).slice(0, 8).forEach(function(f){
    var own2 = typeof f.id === "string" ? mine[f.id] : null, na = typeof f.id === "string" && typeof never[f.id] === "string";
    if (typeof f.id === "string") flows.push({id: f.id, title: S(f.title), steps: na ? null : recs(own2 && Array.isArray(own2.steps) ? own2.steps : f.steps).slice(0, 40), reason: na ? never[f.id] : null});
  });
  for (k in THEME) if (own(THEME, k)) th[k] = THEME[k];
  for (k in rec(v.theme)) if (own(v.theme, k)) th[k] = v.theme[k];
  [v.start, D.start].concat(order).forEach(function(id){ if (start === null && typeof id === "string" && scr[id] && pKind(scr[id]) === "screen") start = id; });
  return {v: v, n: n, id: S(v.id), scr: scr, defs: defs, names: names, flows: flows, theme: th, start: start, frame: pick(FRAMES, D.frame, "phone"), fid: pick(FIDS, v.fidelity, pick(FIDS, D.fidelity, "wireframe"))};
}
function pFresh(V){                                    /* the machine as the viewer first finds it: the first screen, the initial values */
  var m = {V: V, defs: V.defs, vars: O(), screen: V.start, sheet: null, sheetAt: 0, sheetOut: null, stack: [], toast: null, trans: null, q: [], seq: 0, T: 0, n: 0, chain: 0, total: 0, settle: 0, seen: [V.start], fault: false};
  V.names.forEach(function(id){ pSet(m, V.defs[id], V.defs[id].value); });
  return m;
}
function pSched(m, actions, t, auto){                  /* the actions of one tap, in order; a wait delays the ones after it */
  recs(actions).slice(0, 8).forEach(function(a){
    if (a["do"] === "wait"){ t += clamp(N(a.seconds, .5), .1, 5); return; }
    m.q.push({t: t, s: m.seq++, a: a, auto: auto === true, put: null});
  });
}
function pShut(m, t){ m.sheetOut = {id: m.sheet, vars: pCopy(m.vars), t0: t}; m.sheet = null; m.settle = Math.max(m.settle, t + .24); }
function pTurn(m, id, via, t){                         /* another screen: the one left is kept as it was for the length of the transition */
  var over = via === "none" ? 0 : via === "fade" ? .24 : via === "modal" || via === "down" ? .36 : .32;
  if (m.sheet) pShut(m, t);
  m.trans = over ? {screen: m.screen, vars: pCopy(m.vars), via: via, t0: t, over: over} : null;
  m.screen = id; m.settle = Math.max(m.settle, t + over);
  if (m.seen.indexOf(id) < 0) m.seen.push(id);
}
function pExec(m, a, t, auto){                         /* one action of the closed list. Anything else, and anything that names what does not exist, does nothing */
  var k = a["do"], def = typeof a["var"] === "string" ? m.defs[a["var"]] : null, s, o, i, row, list, key, p, u, cur2, txt, over, other;
  m.settle = Math.max(m.settle, t);
  if (k === "go"){
    s = typeof a.to === "string" ? m.V.scr[a.to] : null;
    if (!s || pKind(s) !== "screen") return;
    if (a.to === m.screen){ if (m.sheet) pShut(m, t); return; }
    o = pick(P_VIAS, a.via, "push");
    if (o === "back"){ i = -1; m.stack.forEach(function(x, j){ if (x.screen === a.to) i = j; }); m.stack = i >= 0 ? m.stack.slice(0, i) : []; }
    else if (!auto){ m.stack.push({screen: m.screen, via: o}); if (m.stack.length > 16) m.stack.shift(); }
    pTurn(m, a.to, o, t); pSched(m, s.enter, t, true);
  } else if (k === "back"){
    if (m.sheet){ pShut(m, t); return; }
    o = m.stack.pop();
    if (!o || !m.V.scr[o.screen]){ m.fault = true; return; }
    pTurn(m, o.screen, o.via === "modal" ? "down" : o.via === "fade" || o.via === "none" ? o.via : "back", t);
  } else if ((k === "set" || k === "add" || k === "subtract") && def){
    other = typeof a.from === "string" ? m.defs[a.from] : null; u = other && other.type === def.type ? m.vars[other.id] : a.value;
    if (k === "set") pSet(m, def, u); else if (def.type === "number") pSet(m, def, N(m.vars[def.id], 0) + (k === "add" ? 1 : -1) * N(u, 0));
  } else if (k === "toggle" && def && def.type === "boolean") m.vars[def.id] = m.vars[def.id] !== true;
  else if (k === "append"){
    def = typeof a.to === "string" ? m.defs[a.to] : null;
    if (!def || def.type !== "list" || !isRec(a.row)) return;
    row = O(); ["title","sub","amount"].forEach(function(f){ if (typeof a.row[f] === "string") row[f] = pFill(a.row[f], m).slice(0, 80); });
    list = arr(m.vars[def.id]);                         /* a list is held to its cap: beyond it the oldest row falls off */
    m.vars[def.id] = a.at === "end" ? list.concat([row]).slice(-pMax(def)) : [row].concat(list).slice(0, pMax(def));
  } else if (k === "toast" && typeof a.text === "string") m.toast = {text: pFill(a.text, m), result: pick(VERD, a.result, "info"), t0: t, until: t + 2.2};
  else if (k === "sheet"){
    s = typeof a.open === "string" ? m.V.scr[a.open] : null;
    if (s && pKind(s) !== "screen" && m.sheet !== a.open){
      m.sheet = a.open; m.sheetAt = t; m.sheetOut = null; m.settle = Math.max(m.settle, t + .28);
      if (m.seen.indexOf(a.open) < 0) m.seen.push(a.open);
      pSched(m, s.enter, t, true);
    } else if (a.close === true && m.sheet) pShut(m, t);
  } else if (k === "type"){
    def = typeof a.into === "string" ? m.defs[a.into] : null;
    if (!def || (def.type !== "number" && def.type !== "text")) return;
    cur2 = m.vars[def.id]; key = a.key;
    if (typeof a.text === "string"){                   /* typed at reading speed: one character at a time, each at its own moment of the timeline */
      txt = chars(a.text).slice(0, 40); over = clamp(txt.length * .07, .3, 3);
      txt.forEach(function(ch, j){
        var pre = txt.slice(0, j + 1).join("");
        m.q.push({t: t + over * (j + 1) / txt.length, s: m.seq++, a: null, auto: false, put: [def.id, def.type === "text" ? S(cur2) + pre : /^\d{1,9}(\.\d{0,2})?$/.test(pre) ? Number(pre) : 0]});
      });
      m.settle = Math.max(m.settle, t + over);
    } else if (typeof key === "string" && def.type === "text") pSet(m, def, key === "clear" ? "" : key === "back" ? chars(S(cur2)).slice(0, -1).join("") : /^[0-9.]$/.test(key) ? S(cur2) + key : cur2);
    else if (typeof key === "string"){                 /* a keypad on a number: the digits shift in from the right, as on a payment terminal */
      p = Math.pow(10, clamp(Math.round(N(def.decimals, 0)), 0, 2)); u = Math.round(N(cur2, 0) * p);
      u = key === "clear" ? 0 : key === "back" ? Math.floor(u / 10) : /^[0-9]$/.test(key) ? u * 10 + (key.charCodeAt(0) - 48) : u;
      if (u / p <= pHi(def)) pSet(m, def, u / p);
    }
  }
}
function pAdvance(m, T){                               /* everything due by T, in the order it was set going. Returns true when something ran */
  var did = false, i, j, o;
  for (;;){
    i = -1;
    for (j = 0; j < m.q.length; j++) if (i < 0 || m.q[j].t < m.q[i].t - 1e-9 || (Math.abs(m.q[j].t - m.q[i].t) <= 1e-9 && m.q[j].s < m.q[i].s)) i = j;
    if (i < 0 || m.q[i].t > T + 1e-9) break;
    o = m.q.splice(i, 1)[0]; did = true;
    if (o.put){ if (m.defs[o.put[0]]) pSet(m, m.defs[o.put[0]], o.put[1]); m.settle = Math.max(m.settle, o.t); continue; }
    if (m.chain >= 32 || m.total >= 400){ m.q = []; m.fault = true; break; }      /* the cap on what one tap, and one walkthrough, may run */
    m.chain++; m.total++;
    pExec(m, o.a, o.t, o.auto);
  }
  m.T = T;
  if (did) m.n++;
  return did;
}
function pDrain(m){                                    /* to the end of what a tap set going; returns when the last of it has stopped moving */
  var guard = 0, t;
  while (m.q.length && guard++ < 4000){ t = Infinity; m.q.forEach(function(o){ t = Math.min(t, o.t); }); pAdvance(m, t); }
  return m.settle;
}
function pFind(m, q){                                  /* what a tap on this target runs, on the screen as it stands; null when the thing is not there */
  var s = m.V.scr[m.sheet || m.screen], b = null, r = null, n, taps;
  q = rec(q);
  if (!s || typeof q.id !== "string") return null;
  (function seek(blocks, depth){
    recs(blocks).slice(0, 16).forEach(function(x){
      if (x.hidden === true || !pTruth(x.when, m)) return;
      if (x.id === q.id && !b) b = x;
      if (x.type === "card" && !depth) seek(x.blocks, 1);
    });
  })(s.blocks, 0);
  if (!b) return null;
  if (own(q, "region")){
    if (b.type === "image") recs(b.regions).slice(0, 16).forEach(function(x){ if (!r && x.id === q.region && pTruth(x.when, m)) r = x; });
    return r ? {tap: r.tap} : null;
  }
  if (own(q, "row")){
    if (b.type !== "list" || typeof q.row !== "number") return null;
    if (typeof b.from === "string") return q.row >= 0 && q.row < Math.min(arr(m.vars[b.from]).length, 8) ? {tap: b.row_tap} : null;
    r = recs(b.rows)[q.row];
    return r ? {tap: r.tap} : null;
  }
  if (own(q, "item")){
    if (["tabs","chips","modal"].indexOf(b.type) < 0 || typeof q.item !== "number") return null;
    n = b.type === "modal" ? arr(b.actions).length : Array.isArray(b.items) ? b.items.length : N(b.count, 0); taps = arr(b.taps);
    return q.item >= 0 && q.item < n ? {tap: taps[q.item]} : null;
  }
  if (q.action === true) return b.type === "bar" && typeof b.action === "string" ? {tap: b.action_tap} : null;
  return {tap: b.tap};
}
function pShown(blocks, M, depth){                     /* the blocks of a screen as they stand: the hidden ones gone, every placeholder filled, a list or a toggle showing its variable */
  var out = [];
  recs(blocks).slice(0, 16).forEach(function(b){
    var o = O(), k, def;
    if (!pTruth(b.when, M)) return;
    for (k in b) if (own(b, k)) o[k] = typeof b[k] === "string" && k !== "type" && k !== "id" && k !== "asset" && k !== "from" && k !== "bind" ? pFill(b[k], M) : b[k];
    if (b.type === "list"){
      def = typeof b.from === "string" ? M.defs[b.from] : null;
      o.rows = def && def.type === "list" ? arr(M.vars[def.id]).slice(0, 8) : recs(b.rows).slice(0, 8).map(function(r){ var x = O(), j; for (j in r) if (own(r, j)) x[j] = typeof r[j] === "string" ? pFill(r[j], M) : r[j]; return x; });
    }
    if (Array.isArray(b.items)) o.items = b.items.map(function(x){ return pFill(x, M); });
    if (b.type === "modal" && Array.isArray(b.actions)) o.actions = b.actions.map(function(x){ return pFill(x, M); });
    if (b.type === "toggle" && typeof b.bind === "string" && M.defs[b.bind]) o.on = M.vars[b.bind] === true;
    if (b.type === "input" && o.value === "") delete o.value;
    if (b.type === "card" && !depth) o.blocks = pShown(b.blocks, M, 1);
    if (b.type === "image") o.regions = recs(b.regions).slice(0, 16).filter(function(r){ return pTruth(r.when, M); });
    out.push(o);
  });
  return out;
}
function pCompile(V, f, probe){                        /* a walkthrough as a timeline, made by running it: when the cursor leaves, when it presses, what the press runs, when all of it has settled */
  var m = pFresh(V), t = .5, steps = [], bad = -1, acts = 0, typed = 0, last = null, at = false;
  recs(f.steps).slice(0, 40).forEach(function(s, i){
    var st = {i: i, t0: t, tp: t, cap: typeof s.caption === "string" ? s.caption : null, pos: null, acts: null, kind: "wait"}, y = isRec(s.type) ? s.type : null, q = isRec(s.tap) ? s.tap : y && isRec(y.at) ? y.at : null;
    var hit = null, name = null, was, j;
    if (bad >= 0) return;
    if (typeof s.wait === "number" && isFinite(s.wait)){ t += clamp(s.wait, .2, 6); steps.push(st); return; }
    pAdvance(m, t);
    if (q){
      hit = pFind(m, q);
      if (!hit){ bad = i; return; }
      if (probe) st.pos = probe(m, q);
    }
    st.tp = t + (q ? (at ? .5 : .35) : .15);            /* the cursor takes the same time whatever the distance: two variants playing the same steps stay in step */
    if (q) at = true;
    if (y){
      if (typeof y.into !== "string" || !m.defs[y.into] || typeof y.text !== "string"){ bad = i; return; }
      st.kind = "type"; st.acts = [{"do": "type", into: y.into, text: y.text}]; name = y.into;
    } else if (hit && Array.isArray(hit.tap) && hit.tap.length){
      st.kind = "tap"; st.acts = hit.tap;
      for (j = 0; j < hit.tap.length && name === null; j++) if (isRec(hit.tap[j]) && hit.tap[j]["do"] === "type" && typeof hit.tap[j].into === "string") name = hit.tap[j].into;
    } else { bad = i; return; }
    acts++;
    if (name !== null && name !== last) typed++;
    last = name; was = m.screen + "\u0000" + S(m.sheet);
    pAdvance(m, st.tp); m.chain = 0; pSched(m, st.acts, st.tp + .14, false);
    t = Math.max(st.tp + .4, pDrain(m)) + (was === m.screen + "\u0000" + S(m.sheet) ? .3 : .65);
    steps.push(st);
  });
  return {id: S(f.id), steps: steps, dur: t + 1, bad: bad, actions: acts, screens: m.seen.length, typed: typed, ends: m.sheet || m.screen};
}
function pStamp(V){                                    /* a way of which nothing exists yet is stamped the way an unreleased feature is; the row 'built today' decides */
  var st = null, on = pick(STATUSES, V.v.status, "planned");
  recs(V.v.facts).forEach(function(r){ if (r.kind === "built today" && st === null) st = pick(P_STATES, r.state, "planned"); });
  if (st === null) st = on === "planned" || on === "designed" ? "planned" : "released";
  return st === "planned" ? "Concept" : st === "released" ? null : "Coming soon";
}
function pSkin(e, V){                                  /* a variant wears its own tokens, inside its own box; a wireframe variant wears none, whatever the page around it does */
  var th = V.theme, st = e.style, t = resolved(), wire2 = V.fid === "wireframe", accent = wire2 ? null : hexOf(th.accent), on = hexOf(th.accent_ink), sf = wire2 ? null : hexOf(th.surface), rr = rec(th.radii), c, dk;
  if (wire2 && hexOf(THEME.accent)){ st.setProperty("--accent", "#c6f24e"); st.setProperty("--accent-on", "#141415"); st.setProperty("--accent-ink", t === "light" ? "#4d7c0f" : "#c6f24e"); }
  if (accent){
    st.setProperty("--accent", accent); st.setProperty("--accent-ink", legible(accent, SURFACE[ramp][t], 4.5));
    st.setProperty("--accent-on", on || (contrast(rgb(accent), [20, 20, 21]) >= contrast(rgb(accent), [255, 255, 255]) ? "#141415" : "#ffffff"));
  }
  if (sf){
    c = rgb(sf); dk = lum(c) < .4;
    st.setProperty("--wf-card", sf); st.setProperty("--wf-raised", toHex(c.map(function(x){ return x + ((dk ? 255 : 0) - x) * .07; })));
    st.setProperty("--wf-tx", dk ? "#f2f2f2" : "#171717"); st.setProperty("--wf-tx2", dk ? "#b4b4b8" : "#525252"); st.setProperty("--wf-tx3", dk ? "#8e8e94" : "#737373");
    st.setProperty("--wf-txc", dk ? "242,242,242" : "23,23,23"); st.setProperty("--wf-ink", legible(accent || (dk ? "#c6f24e" : "#4d7c0f"), sf, 3.2));
  }
  e.classList.toggle("pskin", !!sf); e.classList.toggle("pstyled", !!accent && typeof th.source === "string");
  ["button", "card", "input", "chip", "modal", "toast"].forEach(function(k){
    if (!wire2 && own(rr, k) && typeof rr[k] === "number" && isFinite(rr[k]) && rr[k] >= 0 && rr[k] <= 40) st.setProperty("--rb-" + k, (rr[k] / 14).toFixed(3) + "em"); else st.setProperty("--rb-" + k, "initial");
  });
  c = !wire2 && typeof th.font === "string" && FONTS.test(th.font) ? th.font + ", ui-sans-serif, system-ui, sans-serif" : null;      /* its own faces inside its own device, and nowhere else */
  if (c) st.setProperty("--pfont", c); else st.removeProperty("--pfont");
  dk = !wire2 && typeof th.display === "string" && FONTS.test(th.display) ? th.display + ", ui-sans-serif, system-ui, sans-serif" : c;
  if (dk) st.setProperty("--display", dk); else st.removeProperty("--display");
}

/* ---- one prototype on the page: a device, the machine behind it, and the cursor of a walkthrough. The screen is
   rebuilt whenever the machine changed, with the blocks and the device frames of every other mode; what moves (a
   screen sliding in, a sheet rising, a toast, the cursor) is set from the machine's own time at every frame ---- */
function pInst(V, ui){
  var box = el("div", "pi"), stage = el("div", "pi-stage"), dev = el("div", "pi-dev"), hold = el("div", "pi-hold"), cur = el("div", "cur"), rip = el("div", "rip"), capEl = el("div", "pi-cap"), mk = el("div", "pi-mk");
  var m = pFresh(V), w = null, L = null, built = -1, F = null, fi = 0, live = false, seenOv = O(), pool = O(), cnt = O(), capKey = null, note = "", bare = false, lastEm = -1, word = pStamp(V), self = null;
  var EM = {phone: [23, 45], desktop: [50, 33], panel: [28, 33]};
  (function(){ var a = sv("svg", null, {viewBox: "0 0 22 22", "aria-hidden": "true"}); a.appendChild(sv("path", null, {d: "M3 2v15.2l4.1-3.6 2.9 6.2 2.4-1.1-2.9-6.1H15z"})); add(cur, a, el("i")); })();
  cur.hidden = true; rip.hidden = true;
  add(mk, status(V.v.status), el("span", "tag q", T(V.fid)));
  add(stage, mk, word ? el("span", "stp" + (word === "Concept" ? " concept" : ""), W(word)) : null, add(dev, hold, rip, cur));
  add(box, stage, capEl);
  function skin(){ pSkin(box, V); }
  skin(); SKINS.push(skin);
  function take(id, made){                             /* an image element is made once and moved into each new drawing of the screen: it is not decoded again */
    var list = pool[id] || (pool[id] = []), n = cnt[id] || 0;
    if (made){ list.push(made); return made; }
    if (list[n]) cnt[id] = n + 1; else cnt[id] = list.length + 1;
    return list[n] || null;
  }
  function view(vars){ return {defs: V.defs, vars: vars}; }
  function over(){ return V.frame === "desktop" || w.el.classList.contains("wf-fill") ? w.scr : w.el; }      /* where a sheet and a toast sit: over the screen, not over the bezel or the window bar */
  function hot(e, q){                                  /* something that answers a tap: a listener, and the look of a thing that can be pressed */
    if (!e) return;
    e.classList.add("hot"); e.setAttribute("role", "button"); e.setAttribute("tabindex", "0");
    e.addEventListener("click", function(ev){ ev.stopPropagation(); tap(q); });
    e.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); ev.stopPropagation(); tap(q); } });
  }
  function can(x){ return Array.isArray(x) && x.length > 0; }
  function bind(list, reg, M, on){                     /* the text a region shows over its image, and every thing on this layer that a tap runs */
    list.forEach(function(b){
      var id = b.id;
      if (b.type === "card") bind(arr(b.blocks), reg, M, on);
      if (typeof id !== "string") return;
      if (b.type === "image") recs(b.regions).forEach(function(r){
        var e = typeof r.id === "string" ? reg[id + "\u0000" + r.id] : null, sp;
        if (!e) return;
        if (typeof r.text === "string"){
          sp = el("span", null, pFill(r.text, M)); sp.style.fontSize = clamp(N(r.size, 46), 20, 95) + "cqh"; sp.style.fontWeight = r.weight === "bold" ? "700" : r.weight === "medium" ? "500" : "400";
          clear(e); e.appendChild(sp); e.classList.add("on"); e.classList.add("pr"); e.classList.add(r.align === "center" ? "ac" : r.align === "right" ? "ar" : "al");
          if (!hexOf(r.paper)) e.classList.add("np");
          e.style.setProperty("--rr", String(clamp(N(r.radius, 0), 0, 50)));
        }
        if (on && can(r.tap)) hot(e, {id: id, region: r.id});
      });
      if (!on) return;
      if (can(b.tap)) hot(reg[id + "\u0001b"] || reg[id], {id: id});
      if (b.type === "bar" && can(b.action_tap)) hot(reg[id + "\u0001a"], {id: id, action: true});
      if (b.type === "list") arr(b.rows).slice(0, 8).forEach(function(r, i){ if (can(typeof b.from === "string" ? b.row_tap : rec(r).tap)) hot(reg[id + "\u0001r" + i], {id: id, row: i}); });
      if (b.type === "tabs" || b.type === "chips" || b.type === "modal") arr(b.taps).slice(0, 6).forEach(function(x, i){ if (can(x)) hot(reg[id + "\u0001i" + i], {id: id, item: i}); });
    });
  }
  function sheet(id, M, on){                           /* a sheet rises from the bottom, a dialog sits in the middle; the screen under it does not answer */
    var s = V.scr[id], dlg = pKind(s) === "dialog", e = el("div", "psh" + (dlg ? " dlg" : "")), scrim = el("div", "psh-s"), panel = el("div", "psh-p"), reg = O(), list = pShown(s.blocks, M, 0);
    list.forEach(function(b){ add(panel, block(b, reg, false)); });
    if (list.length && list[0].type === "image") panel.classList.add("img");
    if (list.length === 1 && list[0].type === "modal") panel.classList.add("one");      /* a dialog that is one modal block: the block is the dialog */
    bind(list, reg, M, on);
    if (on) scrim.addEventListener("click", function(){ if (!F && !busy()) run([{"do": "sheet", close: true}]); });
    add(e, scrim, panel); over().appendChild(e);
    return {box: e, scrim: scrim, panel: panel, dlg: dlg, reg: reg};
  }
  function paint(){
    var scr = V.scr[m.screen], M = view(m.vars), tr = m.trans, list = scr ? pShown(scr.blocks, M, 0) : [], old, e;
    cnt = O(); IMGPOOL = take;
    w = wire(V.frame, list, seenOv); seenOv = w.over;
    L = {inn: w.inner, out: null, sheet: null, gone: null, toast: null};
    bind(list, w.reg, M, !m.sheet);
    if (tr && !PS.reduce && V.scr[tr.screen] && m.T < tr.t0 + tr.over){
      e = pShown(V.scr[tr.screen].blocks, view(tr.vars), 0); old = wire(V.frame, e, null);
      bind(e, old.reg, view(tr.vars), false);
      old.inner.classList.add("leave"); w.scr.appendChild(old.inner); L.out = old.inner;
      if (tr.via === "push" || tr.via === "modal") w.inner.classList.add("pin");
    }
    if (m.sheetOut && !PS.reduce && V.scr[m.sheetOut.id] && m.T < m.sheetOut.t0 + .24) L.gone = sheet(m.sheetOut.id, view(m.sheetOut.vars), false);
    if (m.sheet && V.scr[m.sheet]) L.sheet = sheet(m.sheet, M, true);
    if (m.toast && m.T < m.toast.until){ e = el("div", "wb wb-toast r-" + m.toast.result, m.toast.text); L.toast = add(el("div", "pto"), e); over().appendChild(L.toast); }
    IMGPOOL = null;
    clear(hold); hold.appendChild(w.el); built = m.n;
    if ((w.em ? w.em[1] : 0) !== lastEm) layout();
  }
  function rise(s, q){
    s.scrim.style.opacity = q.toFixed(3);
    if (s.dlg){ s.panel.style.opacity = q.toFixed(3); s.panel.style.transform = "scale(" + (.94 + .06 * q).toFixed(4) + ")"; }
    else s.panel.style.transform = q < 1 ? "translateY(" + ((1 - q) * 100).toFixed(2) + "%)" : "none";
  }
  function frame(){
    var T = m.T, tr = m.trans, p, q, o, g, a = null, b = null, i, st, pos, op, rp = -1, r, Wd, Hd;
    if (!L) return;
    if (L.out){                                        /* the screen left and the screen shown, each where the time puts it */
      p = clamp((T - tr.t0) / tr.over, 0, 1); q = 1 - Math.pow(1 - p, 3); o = L.out.style; g = L.inn.style;
      L.out.hidden = p >= 1;
      if (tr.via === "push"){ o.transform = "translateX(" + (-q * 26).toFixed(2) + "%)"; o.opacity = (1 - q * .3).toFixed(3); g.transform = p < 1 ? "translateX(" + ((1 - q) * 100).toFixed(2) + "%)" : "none"; }
      else if (tr.via === "back"){ o.transform = "translateX(" + (q * 100).toFixed(2) + "%)"; g.transform = p < 1 ? "translateX(" + (-(1 - q) * 26).toFixed(2) + "%)" : "none"; }
      else if (tr.via === "modal") g.transform = p < 1 ? "translateY(" + ((1 - q) * 100).toFixed(2) + "%)" : "none";
      else if (tr.via === "down") o.transform = "translateY(" + (q * 100).toFixed(2) + "%)";
      else o.opacity = (1 - q).toFixed(3);
    }
    if (L.sheet){ p = PS.reduce ? 1 : clamp((T - m.sheetAt) / .28, 0, 1); rise(L.sheet, 1 - Math.pow(1 - p, 3)); }
    if (L.gone){ p = clamp((T - m.sheetOut.t0) / .24, 0, 1); L.gone.box.hidden = p >= 1; rise(L.gone, 1 - p * p); }
    if (L.toast){ L.toast.hidden = T >= m.toast.until; L.toast.style.opacity = Math.min(PS.reduce ? 1 : clamp((T - m.toast.t0) / .18, 0, 1), PS.reduce ? 1 : clamp((m.toast.until - T) / .25, 0, 1)).toFixed(3); }
    if (F) for (i = 0; i < F.steps.length; i++){ st = F.steps[i]; if (st.pos && st.t0 <= T + 1e-9){ a = b; b = st; } }
    if (!b){ cur.hidden = true; rip.hidden = true; cur.className = "cur"; cur.removeAttribute("style"); rip.removeAttribute("style"); }      /* nothing is left behind by a time that was shown before */
    else {                                             /* the cursor of a walkthrough: it leaves when its step begins and presses when it arrives */
      Wd = dev.offsetWidth; Hd = dev.offsetHeight;
      p = PS.reduce ? 1 : ease((T - b.t0) / Math.max(b.tp - b.t0, .01));
      pos = a ? [a.pos[0] + (b.pos[0] - a.pos[0]) * p, a.pos[1] + (b.pos[1] - a.pos[1]) * p] : b.pos;
      op = (a || PS.reduce ? 1 : clamp((T - b.t0) / .2, 0, 1)) * clamp((F.dur - T) / .3, 0, 1);
      if (T >= b.tp && b.kind !== "wait") rp = (T - b.tp) / .45;
      q = rp >= 0 && rp < 1 ? rp : -1;
      cur.hidden = op <= 0; cur.className = "cur k-" + (V.frame === "phone" ? "touch" : "pointer"); cur.style.opacity = op.toFixed(3);
      cur.style.transform = "translate(" + (pos[0] * Wd).toFixed(2) + "px," + (pos[1] * Hd).toFixed(2) + "px) scale(" + (q >= 0 ? 1 - .14 * Math.sin(Math.PI * Math.min(1, q * 2.2)) : 1).toFixed(3) + ")";
      rip.hidden = q < 0 || PS.reduce; rip.removeAttribute("style");
      if (!rip.hidden){
        r = 7 + 19 * (1 - Math.pow(1 - q, 3)); rip.style.opacity = (1 - q).toFixed(3);
        rip.style.left = (pos[0] * Wd - r).toFixed(2) + "px"; rip.style.top = (pos[1] * Hd - r).toFixed(2) + "px"; rip.style.width = (2 * r).toFixed(2) + "px"; rip.style.height = (2 * r).toFixed(2) + "px";
      }
    }
    caption();
  }
  function caption(){                                  /* under the device: the step of the walkthrough and its caption, or why there is none to play */
    var text = null, n = 0, total = 0, i, st, key;
    if (F) for (i = 0; i < F.steps.length; i++){ st = F.steps[i]; if (st.kind !== "wait") total++; if (st.t0 <= m.T + 1e-9){ if (st.kind !== "wait") n++; if (st.cap) text = st.cap; } }
    key = F ? F.id + "\u0000" + n + "\u0000" + (PS.captions || bare ? S(text) : "") : "\u0000" + note;
    if (key === capKey) return;
    capKey = key; clear(capEl); capEl.className = "pi-cap" + (F ? "" : " idle");
    if (F) add(capEl, el("span", "m", n + " / " + total), (PS.captions || bare) && text ? el("span", "ct", text) : null);
    else capEl.appendChild(el("span", null, note || T("Try it")));
  }
  function elOf(q){
    var reg = L && L.sheet ? L.sheet.reg : w ? w.reg : null, id = S(q.id);
    if (!reg) return null;
    return own(q, "region") ? reg[id + "\u0000" + S(q.region)] : own(q, "row") ? reg[id + "\u0001r" + q.row] : own(q, "item") ? reg[id + "\u0001i" + q.item] : q.action === true ? reg[id + "\u0001a"] : reg[id + "\u0001b"] || reg[id + "\u0000"] || reg[id];
  }
  function probe(mm, q){                               /* where a target sits on the device, as a fraction of it: measured on the screen as the walkthrough finds it */
    var keep = m, e, a, b;
    m = mm; paint(); frame(); e = elOf(rec(q)); m = keep;
    if (!e || !w) return null;
    a = w.el.getBoundingClientRect(); b = e.getBoundingClientRect();
    return a.width && a.height && (b.width || b.height) ? [(b.left + b.width / 2 - a.left) / a.width, (b.top + b.height / 2 - a.top) / a.height] : null;
  }
  function busy(){ return m.q.length > 0 || (!PS.reduce && !!m.trans && m.T < m.trans.t0 + m.trans.over); }
  function idle(){
    var T = m.T, still = PS.reduce;
    return !(F && live) && !m.q.length && !(m.toast && T < m.toast.until) && (still || (!(m.trans && T < m.trans.t0 + m.trans.over) && !(m.sheet && T < m.sheetAt + .28) && !(m.sheetOut && T < m.sheetOut.t0 + .24)));
  }
  function run(actions){                               /* a tap by hand: its actions start now, and the clock runs until all of it has settled */
    m.chain = 0; m.total = 0; pSched(m, actions, m.T, false); pAdvance(m, m.T); paint(); frame();
    if (!idle()) ui.wake(self);
  }
  function tap(q){
    var hit;
    if (F || bare || busy()) return;                   /* a walkthrough is playing, or the last tap has not settled: a tap is not queued behind it */
    hit = pFind(m, q);
    if (hit && can(hit.tap)) run(hit.tap);
  }
  function feed(T){                                    /* the steps of the walkthrough whose moment has come */
    var st;
    while (F && fi < F.steps.length && F.steps[fi].tp <= T + 1e-9){
      st = F.steps[fi++]; pAdvance(m, st.tp);
      if (st.acts){ m.chain = 0; pSched(m, st.acts, st.tp + .14, false); }
    }
  }
  function step(dt){                                   /* the clock moved: returns false when nothing here is left to move */
    var T = m.T + dt, end = false;
    if (F && live){ feed(T); end = T >= F.dur; }
    pAdvance(m, T);
    if (end){ F = null; live = false; capKey = null; ui.changed(); }
    if (m.n !== built || end) paint();
    frame();
    return !idle();
  }
  function nextIn(){                                   /* where motion is reduced the clock goes from one event to the next */
    var T = m.T, n = Infinity;
    function c(x){ if (x > T + 1e-6) n = Math.min(n, x); }
    m.q.forEach(function(o){ c(o.t); });
    if (F && live){ F.steps.forEach(function(s){ c(s.t0); c(s.tp); }); c(F.dur); }
    if (m.toast) c(m.toast.until);
    return n === Infinity ? .05 : n - T;
  }
  function flowOf(id){ var f = null; V.flows.forEach(function(x){ if (x.id === id) f = x; }); return f; }
  function load(id){                                   /* a walkthrough always starts from the first screen and the initial values: that is what makes two variants comparable */
    var f = flowOf(id);
    F = null; live = false; fi = 0; capKey = null; seenOv = O(); note = "";
    m = pFresh(V);
    if (!f || !f.steps){ note = f && f.reason !== null ? W("not applicable") + ": " + f.reason : ""; paint(); frame(); return false; }
    F = pCompile(V, f, probe);
    m = pFresh(V); paint();
    if (!F.steps.length){ F = null; frame(); return false; }
    frame();
    return true;
  }
  function stop(){ if (!F) return; F = null; live = false; capKey = null; frame(); }
  function seek(t){                                    /* the frame at a time, rebuilt from the first step: the same whether the walkthrough played up to it or was asked for it */
    if (!F) return 0;
    live = false; m = pFresh(V); fi = 0; feed(t); pAdvance(m, t); paint(); frame();
    return t;
  }
  function layout(){
    var e = (w && w.em) || EM[V.frame], cw = stage.clientWidth - 32, ch;
    if (cw <= 0) return;
    lastEm = w && w.em ? w.em[1] : 0;
    var top = bare ? 0 : 40, big = bare ? 30 : ui.big(box) ? 24 : 16;      /* the status and the stamp sit above the device, never on it */
    if (!bare && !ui.big(box) && (ui.auto(box) || V.frame !== "phone")){      /* a narrow page, or a frame wider than tall: the stage takes the height of the device, not of the window */
      ch = clamp(Math.min(cw / e[0], (window.innerHeight - 150) / e[1]), 2.5, big);
      stage.style.height = Math.round(ch * e[1] + top + 24 + (V.frame === "phone" ? 0 : 32)) + "px";
    } else stage.style.removeProperty("height");
    ch = stage.clientHeight - (bare ? 150 : top + 20);
    if (ch > 0) dev.style.setProperty("--wfs", clamp(Math.min(cw / e[0], ch / e[1]), 2.5, big).toFixed(2) + "px");
  }
  paint(); frame();
  self = {el: box, V: V, step: step, nextIn: nextIn, layout: layout, stop: stop, seek: seek,
    play: function(id){ if (!load(id)) return false; live = true; ui.wake(self); return true; },
    select: function(id){ return load(id); },
    reset: function(){ F = null; live = false; capKey = null; note = ""; seenOv = O(); m = pFresh(V); paint(); frame(); },
    redraw: function(){ capKey = null; paint(); frame(); },
    flow: function(){ return F && live ? F.id : null; }, has: function(id){ var f = flowOf(id); return !!f && !!f.steps; }, why: function(id){ var f = flowOf(id); return f ? f.reason : null; },
    duration: function(){ return F ? F.dur : 0; }, time: function(){ return m.T; }, bare: function(on){ bare = on; capKey = null; },
    state: function(){ return {screen: m.screen, sheet: m.sheet, step: fi, time: m.T}; }};
  return self;
}

/* ---- what the page judges beyond taps: the effort a person carries, the threats each way meets, and the switch
   between what is built today and the product as it would be finished. Every figure here is computed by the page
   from the data; nothing is typed. The second state of the switch changes only what the data lists ---- */
var ASM = isRec(D.assumptions) ? D.assumptions : null, ASI = 0, ASW = [];
var CXD = isRec(D.complexity) ? D.complexity : null, CXROWS = CXD ? recs(CXD.rows).slice(0, 8) : [], CXW = CXD ? rec(CXD.weights) : O(), COMPS = recs(D.competitors).slice(0, 8);
var THD = isRec(D.threats) ? D.threats : null, THROWS = THD ? recs(THD.rows).slice(0, 24) : [], CLAIMS = recs(D.claims).slice(0, 16);
var CX_KINDS = ["hardware to own","paper to keep","secrets to remember","outside parties to trust","other"], TV = ["holds","partial","fails","not applicable"];
function pOv(){                                        /* what the state shown changes: verdicts, counts, facts, each keyed by what it changes */
  var o = {thr: O(), cx: O(), fx: O()};
  if (!ASM || ASI !== 1) return o;
  recs(ASM.changes).slice(0, 60).forEach(function(c){
    if (typeof c.threat === "string") o.thr[c.threat + "\u0000" + S(c.variant)] = c;
    else if (typeof c.complexity === "string") o.cx[c.complexity + "\u0000" + S(c.subject)] = clamp(Math.round(N(c.count, 0)), 0, 99);
    else if (isRec(c.fact) && c.fact.kind !== "built today") o.fx[S(c.fact.variant) + "\u0000" + S(c.fact.kind) + "\u0000" + S(c.fact.label)] = c;
  });
  return o;
}
function pCount(r, sid, ov){ var k = S(r.id) + "\u0000" + sid; return own(ov.cx, k) ? ov.cx[k] : clamp(Math.round(N(rec(r.counts)[sid], 0)), 0, 99); }
function pWeight(r){ return own(CXW, r.id) ? clamp(N(CXW[r.id], 0), 0, 10) : 0; }
function pScore(sid, ov){ var t = 0; CXROWS.forEach(function(r){ t += pCount(r, sid, ov) * pWeight(r); }); return Math.round(t * 100) / 100; }
function pCell(r, sid, ov){ var k = S(r.id) + "\u0000" + sid; return own(ov.thr, k) ? ov.thr[k] : rec(rec(r.cells)[sid]); }
function pNum(v){ return v === null ? "-" : String(Math.round(v * 100) / 100); }
function pChanged(){ return !!ASM && ASI === 1; }
function asmTag(){                                     /* on every table the switch changes: which state it is judged in */
  var e;
  if (!ASM) return null;
  e = el("span", "asm");
  function draw(){ var st = recs(ASM.states)[ASI]; e.textContent = T("Judged as") + ": " + S(st ? st.label : ""); e.classList.toggle("on", ASI === 1); }
  draw(); ASW.push(draw);
  return e;
}

function prototype(){
  var VARS = recs(D.variants).slice(0, 4).map(pVariant), PROD = rec(D.product), BR = rec(D.brief), JG = isRec(D.judge) ? D.judge : null, TRL = recs(D.trail).slice(0, 12), DEC = isRec(D.decision) ? D.decision : null;
  var FLOWS = recs(D.flows).slice(0, 8).filter(function(f){ return typeof f.id === "string"; }), multi = VARS.length > 1, FRAME = pick(FRAMES, D.frame, "phone");
  var narrowQ = typeof window.matchMedia === "function" ? window.matchMedia("screen and (max-width:860px)") : null, insts = [], panels = [], sections = O(), tabBtns = O(), order = [], bare = false, sel = null, px = null, pair = [], at = [0, 1], putSide = null;
  var CL = {list: [], raf: 0, timer: 0, last: 0}, top = el("header", "top"), tabsEl = el("nav", "tabs"), tools = el("div", "tools"), mainEl = el("main"), provB = recs(D.assets).length ? btn("ib", T("Provenance")) : null, hintB = btn("ib", T("Hint"));
  var COUNTS = VARS.map(function(V){ var o = O(); V.flows.forEach(function(f){ o[f.id] = f.steps ? pCompile(V, f, null) : null; }); return o; });
  var UI = {wake: wake, changed: refresh, auto: function(e){ return !!narrowQ && narrowQ.matches; }, big: function(e){ return !!px && px.contains(e); }};
  var byVar = O(), byComp = O();
  VARS.forEach(function(V){ byVar[V.id] = V; });
  COMPS.forEach(function(c){ if (typeof c.id === "string") byComp[c.id] = c; });
  PS.reduce = REDUCED;

  /* The clock: one for the page. It runs while something moves (a screen sliding, a sheet, a toast, a wait, a
     walkthrough) and stops by itself when nothing does. One animation frame at a time, or one timeout per event
     where motion is reduced; cancelled when the tab is hidden. It is the only timer of the page. In the fast mode
     of a quality check it runs many times faster; every frame is still computed from the time. */
  function wake(inst){ if (CL.list.indexOf(inst) < 0) CL.list.push(inst); run(); }
  function run(){
    if (CL.raf || CL.timer || bare || document.hidden || !CL.list.length) return;
    if (PS.reduce) hop(); else { CL.last = window.performance.now(); CL.raf = window.requestAnimationFrame(tick); }
  }
  function tick(now){
    var dt = clamp((now - CL.last) / 1000, 0, .1) * FAST;
    CL.raf = 0; CL.last = now;
    CL.list = CL.list.filter(function(i){ return i.step(dt); });
    if (CL.list.length) CL.raf = window.requestAnimationFrame(tick);
  }
  function hop(){
    var n = Infinity;
    CL.list.forEach(function(i){ n = Math.min(n, i.nextIn()); });
    CL.timer = window.setTimeout(function(){
      CL.timer = 0;
      CL.list = CL.list.filter(function(i){ return i.step(n); });
      if (CL.list.length) hop();
    }, clamp(n * 1000 / FAST, FAST > 1 ? 16 : 40, 6000));
  }
  function still(){ if (CL.raf) window.cancelAnimationFrame(CL.raf); if (CL.timer) window.clearTimeout(CL.timer); CL.raf = 0; CL.timer = 0; }
  function stopAll(){ insts.forEach(function(i){ i.stop(); }); refresh(); }
  function refresh(){ panels.forEach(function(f){ f(); }); }
  function layout(){ insts.forEach(function(i){ i.layout(); }); }
  function show(v){
    var id;
    if (!sections[v]) return;
    stopAll(); leave();
    for (id in sections){ sections[id].classList.toggle("on", id === v); tabBtns[id].setAttribute("aria-selected", id === v ? "true" : "false"); }
    window.scrollTo(0, 0); layout();
  }
  function leave(){ if (!px) return; px.classList.remove("px"); px = null; root.removeAttribute("data-px"); layout(); refresh(); }
  function section(id, name){
    var b = btn("tab"), s = el("section");
    add(b, el("span", "tn", String(order.length + 1)), el("span", null, name)); b.setAttribute("role", "tab"); b.addEventListener("click", function(){ show(id); });
    s.setAttribute("data-v", id); sections[id] = s; tabBtns[id] = b; order.push(id); tabsEl.appendChild(b); mainEl.appendChild(s);
    return s;
  }
  function num(id){ return two(order.indexOf(id) + 1); }
  function head(id, title){ return add(el("div", "pvh"), el("span", "no", num(id)), el("h1", null, title)); }
  function pbtn(label, ic){ var b = btn("pb2"); if (ic) b.appendChild(icon(ic)); b.appendChild(el("span", null, label)); return b; }
  function mark(V){ var word = pStamp(V); return word ? el("span", "stp in" + (word === "Concept" ? " concept" : ""), W(word)) : null; }
  function slot(build){ var e = el("div", "slot"); function draw(){ clear(e); add(e, build()); } draw(); ASW.push(draw); return e; }
  function claimsOn(tab){                              /* each sentence that compares, with what the page computed for it */
    var list = el("ul", "clm");
    CLAIMS.forEach(function(c){
      var a = rec(c.assert), st = ASM ? recs(ASM.states)[ASI] : null, vals;
      if (c.tab !== tab || (typeof c.under === "string" && (!st || st.id !== c.under))) return;
      vals = claimValues(a);
      list.appendChild(add(el("li"), el("span", "ct", c.text), vals ? el("span", "cv", W("computed by the page") + ": " + vals) : null));
    });
    return list.firstChild ? list : null;
  }
  function metricOf(m, sid, ov){                       /* the value of a measure for one variant or one competitor; null where it does not exist */
    var k = rec(m).of, c, V = byVar[sid], n = 0, cls;
    if (k === "score") return CXROWS.length ? pScore(sid, ov) : null;
    if (k === "row"){ c = null; CXROWS.forEach(function(r){ if (r.id === m.row) c = r; }); return c ? pCount(c, sid, ov) : null; }
    if (!V) return null;
    if (k === "flow"){ c = COUNTS[V.n][m.flow]; return c ? (m.count === "user actions" ? c.actions : m.count === "screens" ? c.screens : m.count === "things typed" ? c.typed : null) : null; }
    if (k === "threats"){
      cls = m.verdict === "fails" ? ["fails"] : m.verdict === "loses" ? ["fails","partial"] : m.verdict === "holds" ? ["holds"] : [];
      THROWS.forEach(function(r){ if (cls.indexOf(pCell(r, sid, ov).verdict) >= 0) n++; }); return n;
    }
    if (k === "facts"){
      recs(V.v.facts).forEach(function(r){ var x = ov.fx[sid + "\u0000" + S(r.kind) + "\u0000" + S(r.label)]; if ((x && typeof x.weighs === "string" ? x.weighs : r.weighs) === m.weighs) n++; }); return n;
    }
    return null;
  }
  function claimValues(a){
    var ov = pOv(), m = rec(a.metric), who = rec(a.subject), o = rec(a.object), sid = S(who.variant || who.competitor), left = metricOf(m, sid, ov), right = [];
    if (typeof o.variant === "string") right.push(metricOf(m, o.variant, ov));
    else if (typeof o.competitor === "string") right.push(metricOf(m, o.competitor, ov));
    else if (o.every === "other variant") VARS.forEach(function(V){ if (V.id !== sid) right.push(metricOf(m, V.id, ov)); });
    else if (o.every === "competitor") COMPS.forEach(function(c){ if (typeof o.kind !== "string" || S(c.kind).toLowerCase() === o.kind.toLowerCase()) right.push(metricOf(m, S(c.id), ov)); });
    return left === null ? null : pNum(left) + " " + T(pick(["below","at most","equal to","at least","above"], a.op, "equal to")) + " " + right.map(pNum).join(", ");
  }
  function measureName(m){
    m = rec(m);
    return m.of === "flow" ? T(pick(["user actions","screens","things typed"], m.count, "user actions")) : m.of === "score" ? T("Score") : m.of === "row" ? (function(){ var n = ""; CXROWS.forEach(function(r){ if (r.id === m.row) n = r.kind === "other" ? S(r.label) : T(pick(CX_KINDS, r.kind, "other")); }); return n; })()
      : m.of === "threats" ? T(m.verdict === "fails" ? "threats it fails" : m.verdict === "holds" ? "threats it holds" : "threats it loses") : T(m.weighs === "for" ? "facts for" : "facts against");
  }

  /* the walkthroughs and the viewer's switches, for one device or for two played on the same clock */
  function controls(list, grid, row){
    var boxEl = el("div", "pp ctl" + (row ? " row" : "")), fbs = el("div", "fbs"), sw = el("div", "prow"), btns = [];
    var stopB = pbtn(T("Stop"), "stop"), resetB = pbtn(T("Reset"), "restart"), capB = pbtn(T("Captions")), redB = pbtn(T("Reduce motion")), expB = grid ? pbtn(T("Expand"), "expand") : null;
    FLOWS.forEach(function(f){
      var b = btn("fb"), why = el("small");
      add(b, icon("play"), add(el("span"), el("span", null, f.title), why));
      b.addEventListener("click", function(){ stopAll(); list().forEach(function(i){ i.play(f.id); }); refresh(); });
      fbs.appendChild(b); btns.push({b: b, id: f.id, why: why});
    });
    stopB.addEventListener("click", function(){ list().forEach(function(i){ i.stop(); }); refresh(); });
    resetB.addEventListener("click", function(){ list().forEach(function(i){ i.reset(); }); refresh(); });
    capB.addEventListener("click", function(){ PS.captions = !PS.captions; insts.forEach(function(i){ i.redraw(); }); refresh(); });
    redB.addEventListener("click", function(){ PS.reduce = !PS.reduce; still(); insts.forEach(function(i){ i.redraw(); }); run(); refresh(); });
    if (expB) expB.addEventListener("click", function(){
      if (px === grid){ leave(); return; }
      leave(); px = grid; grid.classList.add("px"); root.setAttribute("data-px", "1"); layout(); refresh();
    });
    panels.push(function(){
      var id = null;
      list().forEach(function(i){ if (i.flow()) id = i.flow(); });
      btns.forEach(function(o){                        /* a walkthrough that exists on no device shown here cannot be played, and says why */
        var has = list().some(function(i){ return i.has(o.id); }), r = !has && list()[0] ? list()[0].why(o.id) : null;
        o.b.setAttribute("aria-pressed", o.id === id ? "true" : "false"); o.b.disabled = !has; o.why.hidden = has;
        o.why.textContent = has ? "" : W("not applicable") + (r ? ": " + r : "");
      });
      stopB.disabled = !id; capB.setAttribute("aria-pressed", PS.captions ? "true" : "false"); redB.setAttribute("aria-pressed", PS.reduce ? "true" : "false");
      if (expB){ expB.setAttribute("aria-pressed", px === grid ? "true" : "false"); clear(expB); add(expB, icon(px === grid ? "no" : "expand"), el("span", null, T(px === grid ? "Close" : "Expand"))); }
    });
    add(boxEl, add(el("div"), el("div", "hd", T("Walkthroughs")), fbs), add(sw, stopB, resetB, capB, redB, expB));
    return boxEl;
  }
  /* what the people who decide read: the facts of each variant, a number for where each was read, and what the page
     itself counted by playing every walkthrough. The counted figures say that they are counted */
  function facts(list){
    var keys = [], seen = O(), t = el("table", "ft"), body = el("tbody"), tr, ov = pOv();
    list.forEach(function(V){ recs(V.v.facts).slice(0, 14).forEach(function(r){
      var kind = pick(P_FACTS, r.kind, "other"), k = kind + "\u0000" + (kind === "other" ? S(r.label) : "");
      if (!seen[k]){ seen[k] = 1; keys.push({k: k, kind: kind, label: kind === "other" ? S(r.label) : T(kind)}); }
    }); });
    if (list.length > 1){ tr = el("tr"); tr.appendChild(el("th")); list.forEach(function(V){ tr.appendChild(el("th", null, S(V.v.name))); }); t.appendChild(add(el("thead"), tr)); }
    keys.forEach(function(key){
      var row = el("tr"); row.appendChild(el("td", null, key.label));
      list.forEach(function(V){
        var r = null, td = el("td"), wg, x, val, ws;
        recs(V.v.facts).forEach(function(y){ var kind = pick(P_FACTS, y.kind, "other"); if (!r && kind + "\u0000" + (kind === "other" ? S(y.label) : "") === key.k) r = y; });
        if (!r){ td.appendChild(el("span", "m", "-")); row.appendChild(td); return; }
        x = key.kind === "built today" ? null : ov.fx[V.id + "\u0000" + S(r.kind) + "\u0000" + S(r.label)];
        val = x && typeof x.value === "string" ? x.value : r.value; ws = x && typeof x.weighs === "string" ? x.weighs : r.weighs;
        wg = pick(["for","neutral","against"], ws, null);
        if (wg){ wg = el("i", "wg w-" + wg); wg.setAttribute("title", T(ws)); }
        if (x) td.className = "chg";
        add(td, add(el("div", "fv"), wg || el("i"), add(el("div"), onSrc(el("b", null, val), r),
              key.kind === "built today" ? el("span", "tag q", W(pick(P_STATES, r.state, "planned"))) : null, r.decided_elsewhere === true ? el("span", "tag q", W("decided elsewhere")) : null)),
            typeof r.note === "string" ? el("div", "fn", r.note) : null, typeof r.ref === "string" ? el("div", "fs", r.ref) : null);
        row.appendChild(td);
      });
      body.appendChild(row);
    });
    tr = el("tr", "gh"); tr.appendChild(add(el("td"), el("span", null, T("Walkthroughs") + " · " + W("counted from the prototype")))); tr.firstChild.setAttribute("colspan", String(list.length + 1)); body.appendChild(tr);
    FLOWS.forEach(function(f){
      var row = el("tr"); row.appendChild(el("td", null, f.title));
      list.forEach(function(V){
        var c = COUNTS[V.n][f.id], td = el("td"), why = null;
        V.flows.forEach(function(x){ if (x.id === f.id) why = x.reason; });
        if (!c) add(td, el("div", "na", W("not applicable")), why ? el("div", "fn nb", why) : null);
        else td.appendChild(add(el("div", "cn"), add(el("span"), el("span", null, T("user actions") + " "), el("b", null, String(c.actions))), add(el("span"), el("span", null, T("screens") + " "), el("b", null, String(c.screens))),
                                add(el("span"), el("span", null, T("things typed") + " "), el("b", null, String(c.typed)))));
        row.appendChild(td);
      });
      body.appendChild(row);
    });
    return add(el("div", "tw"), add(t, body));
  }
  function openItems(){                                /* beside what is built today: what the finished product still needs */
    var box, ul;
    if (!ASM) return null;
    ul = el("ul", "bl");
    recs(ASM.open_items).slice(0, 8).forEach(function(o){
      var V = typeof o.variant === "string" ? byVar[o.variant] : null;
      ul.appendChild(add(el("li"), el("span", null, o.text), V || typeof o.owner === "string" ? el("span", "m", " " + [V ? S(V.v.name) : "", S(o.owner)].filter(Boolean).join(" · ")) : null));
    });
    box = add(el("div", "oi"), el("div", "hd", T("Open items")), ul);
    return box;
  }
  function factsBlock(list){                           /* the facts, the open items beside them, and the state the switch judges */
    return add(el("div", "fob" + (ASM ? "" : " one")), add(el("div"), add(el("div", "hd2"), el("span", "hd", T("Facts")), asmTag()), slot(function(){ return facts(list); })), openItems());
  }
  function whatIsShown(){                              /* where the look and the images of each way came from: on the sources tab, with the numbered list */
    var box = el("div", "wis"), any = false;
    box.appendChild(el("h2", null, T("What is shown")));
    VARS.forEach(function(V){
      var out = [], got = O(), id;
      if (V.fid !== "wireframe" && typeof V.theme.source === "string") out.push(T("Design tokens") + ": " + V.theme.source + (typeof V.theme.checked === "string" ? " · " + V.theme.checked : ""));
      for (id in V.scr) recs(V.scr[id].blocks).forEach(function(b){ var a = b.type === "image" && typeof b.asset === "string" ? ASSETS[b.asset] : null; if (a && !got[b.asset]){ got[b.asset] = 1; out.push(provText(a)); } });
      box.appendChild(add(el("div", "wisv"), add(el("b"), el("span", null, S(V.v.name)), el("span", "m", " · " + T("Fidelity") + ": " + T(V.fid))), out.length ? bullets(out.slice(0, 26)) : null));
      any = true;
    });
    recs(BR.screens).forEach(function(x){ var a = typeof x.asset === "string" ? ASSETS[x.asset] : null; if (a) box.appendChild(add(el("div", "wisv"), el("b", null, T("Brief")), bullets([provText(a)]))); });
    return any ? box : null;
  }
  function judge(){
    var b = el("div", "jg"), a = rec(JG.assumes), c = rec(JG.if_it_changes);
    add(b, add(el("div", "yes"), el("span", "k", T("Judge this")), el("p", "q", JG["this"])), add(el("div", "not"), el("span", "k", T("Not this")), el("p", "q", JG.not_this)));
    if (isRec(JG.assumes)) add(b, add(el("div"), el("span", "k", T("Assumes")), el("p", "q2", a.decision), add(el("dl"), el("dt", null, T("Decided by")), el("dd", null, a.owner), el("dt", null, T("Held in")), el("dd", null, a.held_in))),
        add(el("div"), el("span", "k", T("If it changes")), add(el("dl"), el("dt", null, T("What changes")), add(el("dd"), bullets(arr(c.changes).slice(0, 4))), el("dt", null, T("What does not")), add(el("dd"), bullets(arr(c.stays).slice(0, 4))))));
    return b;
  }
  function playBoth(fid){                              /* a card of the first tab: the prototype, and that walkthrough on every device it shows */
    var list = multi ? pair : insts.slice(0, 1);
    show(multi ? "proto" : "v0"); stopAll();
    list.forEach(function(i){ if (i) i.play(fid); }); refresh();
  }

  add(top, add(el("div", "brand"), el("b", null, PROD.name), typeof PROD.line === "string" ? el("span", null, PROD.line) : null), tabsEl, tools);
  tabsEl.setAttribute("role", "tablist");
  if (ASM) (function(){                                /* the assumption switch: the same page judged as built today or as finished, both stated */
    var seg = el("div", "seg asw"), bs = [];
    recs(ASM.states).slice(0, 2).forEach(function(st, i){
      var b = btn(null); b.textContent = S(st.label); bs.push(b);
      b.addEventListener("click", function(){ if (ASI === i) return; ASI = i; bs.forEach(function(x, j){ x.setAttribute("aria-pressed", j === ASI ? "true" : "false"); }); root.setAttribute("data-asm", String(ASI)); ASW.forEach(function(f){ f(); }); });
      b.setAttribute("aria-pressed", i === 0 ? "true" : "false"); seg.appendChild(b);
    });
    if (typeof ASM.label === "string") seg.setAttribute("aria-label", ASM.label);
    tools.appendChild(add(el("div", "aswr"), typeof ASM.label === "string" ? el("span", "m", ASM.label) : null, seg));
  })();
  hintB.appendChild(icon("tap")); hintB.classList.add("xb"); hintB.addEventListener("click", hint); tools.appendChild(hintB);
  if (provB){ provB.appendChild(icon("info")); provB.classList.add("xb"); provB.setAttribute("aria-pressed", "false"); provB.addEventListener("click", prov); tools.appendChild(provB); }
  tools.appendChild(themeButton());
  add(app, top, mainEl);
  function prov(){ if (root.hasAttribute("data-prov")) root.removeAttribute("data-prov"); else root.setAttribute("data-prov", "1"); if (provB) provB.setAttribute("aria-pressed", root.hasAttribute("data-prov") ? "true" : "false"); }
  function hint(){ if (root.hasAttribute("data-hint")) root.removeAttribute("data-hint"); else root.setAttribute("data-hint", "1"); }
  document.addEventListener("animationend", function(ev){ if (ev.animationName === "hint") root.removeAttribute("data-hint"); });

  /* 1. the brief: what this is about, thirty seconds to try it, the ways compared, the screens it starts from, what to judge, the words it uses */
  (function(){
    var s = section("brief", T("Brief")), v = el("div", "pvw"), g = el("div", "pbr"), left = el("div"), refs = el("div", "refs"), cards = el("div", "pvs"), gl = recs(D.glossary).slice(0, 24), th = recs(D.thirty).slice(0, 4);
    left.appendChild(onSrc(el("h1", null, BR.headline), BR));
    arr(BR.context).slice(0, 3).forEach(function(x){ if (typeof x === "string") left.appendChild(el("p", "lead", x)); });
    VARS.forEach(function(V, i){
      var b = btn("pvc");
      add(b, el("span", "no", two(i + 1)), el("b", null, V.v.name), add(el("span", "pvm"), status(V.v.status), mark(V)), el("p", null, V.v.line));
      b.addEventListener("click", function(){ if (multi){ show("proto"); if (putSide) putSide(0, i); } else show("v0"); });
      cards.appendChild(b);
    });
    add(left, cards);
    recs(BR.screens).slice(0, 3).forEach(function(x){
      var role = pick(["today","reference","target"], x.role, "reference"), fr = pick(FRAMES, x.frame, FRAME), h = el("div", "wfh f-" + fr);
      var f = wire(fr, typeof x.asset === "string" ? [{type: "image", asset: x.asset, fill: true}] : x.blocks, null);
      pSkin(h, {theme: THEME, fid: pick(FIDS, D.fidelity, "wireframe")});
      refs.appendChild(add(el("div", "ref"), add(el("div", "rk"), el("b", null, T(role === "today" ? "Today" : role === "target" ? "Target" : "Reference")), status(x.status)), add(h, f.el), el("p", null, x.caption)));
    });
    add(g, left, refs.firstChild ? refs : null); v.appendChild(g);
    if (!refs.firstChild) g.classList.add("one");
    if (th.length) v.appendChild(add(el("div", "t30"), add(el("div", "hd2"), el("h2", null, T("30 seconds")), asmTag()), slot(function(){
      var box = el("div", "t30c"), ov = pOv();
      th.forEach(function(c){
        var b = btn("t30b"), fig = el("div", "t30f");
        VARS.forEach(function(V){ fig.appendChild(add(el("span"), el("b", null, pNum(metricOf(c.figure, V.id, ov))), el("span", null, S(V.v.name)))); });
        add(b, el("b", "t30t", c.title), typeof c.line === "string" ? el("p", null, c.line) : null, fig, el("span", "m", measureName(c.figure)), add(el("span", "t30p"), icon("play"), el("span", null, T("Play on both phones"))));
        if (!multi) b.lastChild.lastChild.textContent = T("Play");
        b.addEventListener("click", function(){ playBoth(S(c.flow)); });
        box.appendChild(b);
      });
      return box;
    })));
    if (JG) v.appendChild(judge());
    add(v, slot(function(){ return claimsOn("brief"); }));
    if (gl.length){
      var dl = el("dl", "gls");
      gl.forEach(function(x){ add(dl, el("dt", null, x.term), add(el("dd"), el("span", null, x.line), typeof x.see === "string" ? el("span", "m", " " + T("See") + ": " + x.see) : null)); });
      v.appendChild(add(el("div", "glw"), el("h2", null, T("Glossary")), dl));
    }
    s.appendChild(v);
  })();
  /* 2. the prototype. One way: its device, its walkthroughs, its facts. Two ways or more: two devices side by side, each
     with its own picker of the way it shows, both driven by the same walkthroughs on one clock */
  if (!multi) VARS.forEach(function(V, i){
    var s = section("v0", S(V.v.name)), v = el("div", "pvw"), hd = el("div", "pvh"), grid = el("div", "pvg"), inst = pInst(V, UI), inf = el("div", "pp inf");
    add(hd, el("span", "no", num("v0")), el("h1", null, V.v.name), status(V.v.status), typeof V.v.status_note === "string" ? el("span", "m", V.v.status_note) : null);
    add(grid, controls(function(){ return [inst]; }, grid, false), inst.el, inf);
    add(v, hd, grid, factsBlock([V]), slot(function(){ return claimsOn("prototype"); })); s.appendChild(v);
    insts.push(inst); V.inst = inst;
  });
  else (function(){
    var s = section("proto", T("Prototype")), v = el("div", "pvw"), grid = el("div", "cmpg f-" + FRAME), cols = [el("div", "cmpc"), el("div", "cmpc")], segs = [], wrapG;
    function put(k, i){
      var V = VARS[i], old = pair[k], inst = pInst(V, UI), j = old ? insts.indexOf(old) : -1, seg = segs[k], c;
      if (old) old.stop();
      at[k] = i;
      if (j >= 0) insts[j] = inst; else insts.push(inst);
      pair[k] = inst; V.inst = V.inst || inst;
      while (cols[k].childNodes.length > 1) cols[k].removeChild(cols[k].lastChild);
      add(cols[k], typeof V.v.status_note === "string" ? add(el("div", "pvn"), el("span", "m", V.v.status_note)) : null, inst.el);
      for (c = 0; c < seg.children.length; c++) seg.children[c].setAttribute("aria-pressed", c === i ? "true" : "false");
    }
    [0, 1].forEach(function(k){
      var seg = el("div", "seg pks");
      seg.setAttribute("aria-label", T(k ? "Right" : "Left"));
      VARS.forEach(function(V, i){
        var b = btn(null); b.textContent = S(V.v.name);
        b.addEventListener("click", function(){ stopAll(); put(k, i); layout(); refresh(); });
        seg.appendChild(b);
      });
      segs.push(seg); cols[k].appendChild(add(el("div", "pvh"), seg));
    });
    put(0, 0); put(1, 1);
    putSide = function(k, i){ stopAll(); put(k, i); layout(); refresh(); };
    add(grid, cols[0], cols[1]);
    wrapG = el("div", "cmpw");
    add(wrapG, controls(function(){ return pair; }, wrapG, true), grid);
    add(v, head("proto", T("Prototype")), wrapG, add(el("div", "cmpf"), factsBlock(VARS)), slot(function(){ return claimsOn("prototype"); }));
    s.appendChild(v);
  })();
  /* 3. what a person must carry, counted, weighed and scored by the page; competitors scored the same way, each with its source */
  if (CXD) (function(){
    var s = section("complexity", T("Complexity")), v = el("div", "pvw");
    add(v, add(head("complexity", T("Complexity")), asmTag()), typeof CXD.note === "string" ? el("p", "lead", CXD.note) : null, slot(function(){
      var t = el("table", "ft cxt"), tr = el("tr"), body = el("tbody"), ov = pOv(), subs = VARS.map(function(V){ return {id: V.id, name: S(V.v.name), c: null}; }).concat(COMPS.map(function(c){ return {id: S(c.id), name: S(c.name), c: c}; }));
      add(tr, el("th"), el("th", "w", T("Weight")));
      subs.forEach(function(x){ tr.appendChild(x.c ? add(el("th", "cp"), onSrc(el("span", null, x.name), x.c), el("small", null, S(x.c.kind))) : el("th", null, x.name)); });
      t.appendChild(add(el("thead"), tr));
      CXROWS.forEach(function(r){
        var row = el("tr");
        add(row, add(el("td"), onSrc(el("span", null, r.kind === "other" ? S(r.label) : T(pick(CX_KINDS, r.kind, "other"))), r), basisTag(r)), el("td", "w", pNum(pWeight(r))));
        subs.forEach(function(x){ var k = S(r.id) + "\u0000" + x.id; row.appendChild(el("td", "n" + (own(ov.cx, k) ? " chg" : ""), String(pCount(r, x.id, ov)))); });
        body.appendChild(row);
      });
      tr = add(el("tr", "cxs"), add(el("td"), el("b", null, T("Score")), el("span", "m", " " + W("computed by the page"))), el("td"));
      subs.forEach(function(x){ tr.appendChild(el("td", "n", pNum(pScore(x.id, ov)))); });
      body.appendChild(tr);
      return add(el("div", "tw"), add(t, body));
    }), slot(function(){ return claimsOn("complexity"); }));
    s.appendChild(v);
  })();
  /* 4. the threats: rows are threats, columns are ways; a verdict in each cell, and its reason and where it stops when the row is opened */
  if (THD) (function(){
    var s = section("threats", T("Threats")), v = el("div", "pvw"), open = O();
    add(v, add(head("threats", T("Threats")), asmTag()), typeof THD.preset === "string" ? el("p", "m thp", T("Checklist") + ": " + T(THD.preset) + " · " + THROWS.filter(function(r){ return typeof r.preset === "string"; }).length + " + " + recs(THD.omitted).length + " " + T("Omitted").toLowerCase()) : null, slot(function(){
      var t = el("table", "ft tht"), tr = el("tr"), body = el("tbody"), ov = pOv();
      tr.appendChild(el("th", null, T("Threats")));
      VARS.forEach(function(V){ tr.appendChild(el("th", null, S(V.v.name))); });
      t.appendChild(add(el("thead"), tr));
      THROWS.forEach(function(r){
        var row = el("tr", "thr"), det = el("tr", "thd"), td = el("td"), tb = btn("thb"), id = S(r.id), box = el("div", "thx");
        det.hidden = !open[id];
        tb.setAttribute("aria-expanded", open[id] ? "true" : "false");
        add(tb, el("span", null, r.threat), icon("next"));
        function flip(vid){
          open[id] = !open[id] || !!vid; det.hidden = !open[id]; tb.setAttribute("aria-expanded", open[id] ? "true" : "false");
          Array.prototype.forEach.call(box.children, function(e){ e.classList.toggle("hit", !!vid && e.getAttribute("data-k") === vid); });
        }
        tb.addEventListener("click", function(){ flip(null); });
        row.appendChild(add(td, tb));
        VARS.forEach(function(V){
          var c = pCell(r, V.id, ov), vd = pick(TV, c.verdict, "not applicable"), cb = btn("tvb"), chg = own(ov.thr, id + "\u0000" + V.id), it;
          add(cb, el("span", "tv tv-" + vd.replace(" ", "-"), W(vd === "partial" ? "holds in part" : vd)));
          cb.setAttribute("aria-label", S(V.v.name) + ": " + W(vd === "partial" ? "holds in part" : vd));
          cb.addEventListener("click", function(){ flip(V.id); });
          row.appendChild(add(el("td", chg ? "chg" : null), cb));
          it = add(el("div", "thi"), add(el("div", "thn"), el("b", null, S(V.v.name)), el("span", "tv tv-" + vd.replace(" ", "-"), W(vd === "partial" ? "holds in part" : vd))), el("p", null, c.reason),
                   typeof c.stops === "string" ? add(el("p", "ths"), el("span", "k", T("Where it stops") + ": "), el("span", null, c.stops)) : null);
          it.setAttribute("data-k", V.id); box.appendChild(it);
        });
        det.appendChild(add(el("td"), box)); det.firstChild.setAttribute("colspan", String(VARS.length + 1));
        body.appendChild(row); body.appendChild(det);
      });
      return add(el("div", "tw"), add(t, body));
    }), slot(function(){ return claimsOn("threats"); }));
    if (recs(THD.omitted).length) v.appendChild(add(el("div", "thom"), el("div", "hd", T("Omitted")), bullets(recs(THD.omitted).map(function(o){ return S(o.preset) + ": " + S(o.reason); }))));
    s.appendChild(v);
  })();
  if (TRL.length) (function(){
    var s = section("trail", T("How we got here")), v = el("div", "pvw"), list = el("ol", "rm trl");
    TRL.forEach(function(e){
      var r = pick(["kept","dropped","learned"], e.result, "learned");
      list.appendChild(add(el("li"), el("span", "no", S(e.date)), add(el("div"), add(el("div", "hd2"), onSrc(el("b", null, e.tried), e), chip(T(r), r === "kept" ? "ok" : r === "dropped" ? "stop" : "info")), el("p", null, e.why))));
    });
    add(v, head("trail", T("How we got here")), list); s.appendChild(v);
  })();
  if (DEC) (function(){
    var s = section("decision", T("Decision")), v = el("div", "pvw"), opts = el("div", "cards col");
    recs(DEC.options).slice(0, 4).forEach(function(x, j){ opts.appendChild(add(el("div", "card"), el("span", "no", String.fromCharCode(97 + j)), el("h3", null, x.label), el("p", null, x.text))); });
    add(v, head("decision", T("Decision")),
        add(el("div", "ask"), add(el("div", "card key"), el("span", "no", T("What is asked")), onSrc(el("p", "q", DEC.ask), DEC),
            add(el("dl", "kv"), el("dt", null, T("Asked of")), el("dd", null, DEC.of), el("dt", null, T("By when")), el("dd", null, DEC.by), el("dt", null, T("If nobody decides")), el("dd", null, DEC["default"]))), opts), slot(function(){ return claimsOn("decision"); }));
    s.appendChild(v);
  })();
  (function(){                                         /* the last tab: the one numbered list of sources, and where what is shown came from */
    var s = section("sources", T("Sources")), v = el("div", "pvw");
    add(v, head("sources", T("Sources")), SRC.list.length ? sourceList() : null, whatIsShown());
    s.appendChild(v);
    SRC.go = function(n){ show("sources"); flashSrc(n); };
  })();

  document.addEventListener("keydown", function(ev){
    var k = ev.key;
    if (bare || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (k === "Escape") leave();
    else if (k === "p" || k === "P") prov();
    else if (k === "h" || k === "H") hint();
  });
  document.addEventListener("visibilitychange", function(){ if (document.hidden){ still(); stopAll(); } else run(); });
  window.addEventListener("resize", layout);
  window.addEventListener("beforeprint", layout);
  if (typeof window.matchMedia === "function" && typeof window.matchMedia("print").addEventListener === "function") window.matchMedia("print").addEventListener("change", layout);
  show("brief"); refresh();
  expose({get ready(){ return PENDING === 0; }, mode: "prototype", aspect: null, frame: null, scenarios: Object.freeze([]), fast: setFast,
          variants: Object.freeze(VARS.map(function(V){ return V.id; })), flows: Object.freeze(FLOWS.map(function(f){ return f.id; })),
          get duration(){ return sel ? sel.duration() : 0; }, get poster(){ return sel ? Math.max(0, sel.duration() - .6) : 0; },
          scenario: function(){ return false; },
          flow: function(id, variant){                 /* choose the walkthrough the renderer will step: one flow of one variant, from its first screen */
            var V = null, f = null;
            VARS.forEach(function(x, i){ if (!V && (typeof variant === "string" ? x.id === variant : i === 0)) V = x; });
            if (!V) return false;
            V.flows.forEach(function(x){ if (!f && x.steps && (typeof id === "string" ? x.id === id : true)) f = x; });
            if (!f) return false;
            still();
            if (multi){ show("proto"); putSide(0, V.n); V.inst = pair[0]; } else show("v0");
            if (!V.inst.select(f.id)) return false;
            insts.forEach(function(i){ i.el.classList.toggle("sel", i === V.inst); });
            sel = V.inst; sel.seek(0); return true;
          },
          seek: function(t){ return sel ? sel.seek(clamp(N(t, 0), 0, sel.duration())) : 0; },
          chrome: function(on){                        /* false: the device alone, the caption as a lower third, the status and the stamp in their corners */
            var t = sel ? sel.time() : 0;
            bare = on === false; still(); leave();
            if (bare){ root.setAttribute("data-pbare", "1"); root.setAttribute("data-still", "1"); } else { root.removeAttribute("data-pbare"); root.removeAttribute("data-still"); }
            insts.forEach(function(i){ i.bare(bare); }); layout();
            if (sel) sel.seek(t);
            return !bare;
          }});
}

if (D.mode === "direction") deck(); else if (D.mode === "clip") clip(); else if (D.mode === "prototype") prototype(); else demo();
applyTheme();
})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- command line

def load(path: Path, what: str):
    try:
        if path.stat().st_size > MAX_BYTES:
            sys.exit(f"{what} is larger than {MAX_BYTES // 1000} KB: a page shows a product, it does not carry its data")
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"{what} not found: {safe(path)}")
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        sys.exit(f"{what} is not valid JSON: {safe(path)} ({safe(e)})")
    except (RecursionError, MemoryError):
        sys.exit(f"{what} is nested too deep to read: {safe(path)}")
    except OSError as e:
        sys.exit(f"{what} cannot be read: {safe(path)} ({safe(e)})")


def read_css(path: Path) -> str:
    """A theme file: a regular file, not a link, UTF-8, under its cap."""
    if path.is_symlink():
        sys.exit("the theme file is a symbolic link: it could point at a file that is not this product's. Nothing built")
    try:
        if path.stat().st_size > CSS_MAX:
            sys.exit(f"--css: the file is over the cap of {CSS_MAX // 1000} KB for a theme. Nothing built")
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        sys.exit(f"--css: not found: {safe(path)}")
    except (UnicodeDecodeError, OSError) as e:
        sys.exit(f"--css: cannot be read as UTF-8 text: {safe(path)} ({safe(e)})")


def check_export_file(path: Path) -> None:
    """--check-export: the export of a page built by hand, held to every rule that does not need the engine's rendering."""
    if path.is_symlink():
        sys.exit("the export is a symbolic link: nothing checked")
    x = load(path, "export")
    v = V()
    v.once = True
    scan(x, v)
    report = check_export(x, v) if not v.P else []
    if v.P:
        print(f"{len(v.P)} problem(s) in {safe(path)}: the page it came from is not delivered until its export passes")
        for p in v.P:
            print("  " + safe(p, 400))
        sys.exit(1)
    print(f"ok   {safe(path)}: export of a {safe(x.get('mode'), 20)} page, {len(x['variants'])} variant(s), {len(x['flows'])} walkthrough(s), {len(x['tabs'])} tab(s)")
    for line in report:
        print(safe(line, 400))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    if "--check-export" in sys.argv[1:2]:
        if len(sys.argv) != 3:
            sys.exit("usage: build_demo.py --check-export <export.json>")
        check_export_file(Path(sys.argv[2]).expanduser())
        return
    ap.add_argument("data", help="the data file the skill wrote: product-demo-<slug>.json")
    ap.add_argument("out", nargs="?", help="the page to write: product-demo-<slug>.html")
    ap.add_argument("--check", action="store_true", help="validate only: list every problem, write nothing")
    ap.add_argument("--theme", metavar="FILE", help="a theme file (accent, surface, neutral, fonts, radius, mode); it replaces the data's own 'theme'")
    ap.add_argument("--assets", metavar="FOLDER", help="the folder holding the images the data names in 'assets' (default: <data file name>-assets, beside the data file)")
    ap.add_argument("--register", metavar="FILE", help="with --check on a clip: a clips.json register to compare; prints the rendered clips that are now stale")
    ap.add_argument("--css", metavar="FILE", help="a full theme file, inlined after the engine's styles: checked (no import, no address, nothing that hides what says what is real), size-capped")
    ap.add_argument("--check-export", metavar="FILE", help="(alone) check the export of a page built by hand: every rule that does not need the engine's rendering")
    a = ap.parse_args()
    src, theme = Path(a.data).expanduser(), Path(a.theme).expanduser() if a.theme else None
    folder = Path(a.assets).expanduser() if a.assets else src.with_name(src.stem + "-assets")
    reg = Path(a.register).expanduser() if a.register else None
    if src.is_symlink() or (theme is not None and theme.is_symlink()) or (reg is not None and reg.is_symlink()):
        sys.exit("an input is a symbolic link: it could point at a file that is not this product's. Nothing built")
    css = read_css(Path(a.css).expanduser()) if a.css else ""
    d = load(src, "data file")
    if theme is not None:
        t = load(theme, "theme file")
        if isinstance(d, dict):
            d = dict(d, theme=t.get("theme", t) if isinstance(t, dict) else t)
    seen = read(d)
    problems = lint_page(css) + seen.P
    assets, more = read_assets(d, folder) if isinstance(d, dict) else ({}, [])
    problems += more
    if problems:
        print(f"{len(problems)} problem(s) in {safe(src)}, nothing built:")
        for p in problems:
            print("  " + safe(p, 400))
        sys.exit(1)
    if d["mode"] == "demonstration":
        scn = d["scenarios"]
        tabs = [k for k in ("how", "why", "compared") if k in d]
        line = (f"demonstration, {d['stage']['kind']} stage, {len(scn)} scenario(s), {sum(len(s['steps']) for s in scn)} steps, "
                f"tabs: {', '.join(tabs) or 'none'}, built today: {'yes' if 'built_today' in d else 'no (everything is marked as simulated)'}")
        line += f", fidelity {d.get('fidelity', 'wireframe')}" + (f", {len(assets)} image(s)" if assets else "")
    elif d["mode"] == "clip":
        f = d["feature"]
        line = (f"clip {d['aspect']}, {d['stage']['kind']} stage, {len(d['steps'])} steps, {d['duration']:g} s, feature {f['id']} ({f['state']}"
                f"{', ' + f['release'] if 'release' in f else ''}), fidelity {d.get('fidelity', 'wireframe')}" + (f", {len(assets)} image(s)" if assets else ""))
    elif d["mode"] == "prototype":
        line = (f"prototype, {d['frame']} frame, {len(d['variants'])} variant(s), {len(d['flows'])} walkthrough(s), fidelity "
                f"{', '.join(sorted({x.get('fidelity', d.get('fidelity', 'wireframe')) for x in d['variants']}))}" + (f", {len(assets)} image(s)" if assets else ""))
    else:
        line = f"direction, {len(d['pages'])} pages in {len(d['chapters'])} chapter(s), stamp {d['stamp']}"
    if a.check:
        print(f"ok   {safe(src)}: {line}")
        for vid, counts, never in seen.counts:             # what the page will show as counted from the prototype, said here too
            for fid, c in counts.items():
                print(f"counted  {safe(vid, 40)} / {safe(fid, 40)}: user actions {c['actions']}, screens {c['screens']}, things typed {c['typed']}, ends on {safe(c['ends'], 40)}")
            for fid in never:
                print(f"counted  {safe(vid, 40)} / {safe(fid, 40)}: not applicable")
        for row in seen.report:
            print(safe(row, 400))
        if reg is not None:
            if d["mode"] != "clip":
                sys.exit("--register compares a clip with the register of rendered clips: this data file is not a clip")
            late = stale(d, load(reg, "register"))
            for row in late:
                print(safe(row, 400))
            print(f"register {safe(reg)}: {len(late)} stale clip(s) for feature {safe(f['id'], 40)}" + (": tell marketing, with the reason; nothing is re-rendered here" if late else ""))
        return
    if reg is not None:
        sys.exit("--register goes with --check: it compares and reports, it builds nothing")
    if not a.out:
        sys.exit("give the page to write, or --check")
    out = Path(a.out).expanduser()
    if out.is_symlink():
        sys.exit("the output path is a symbolic link: nothing written")
    if out.suffix.lower() not in (".html", ".htm"):
        sys.exit("the output is a page: give it a name ending in .html")
    if out.resolve() == src.resolve():
        sys.exit("the output would overwrite the data file: nothing written")
    html = render(d, assets, css)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"ok   {safe(out)}: {line}, {len(html) // 1024} KB" + (f", theme file {len(css.encode('utf-8')) // 1024} KB" if css else ""))


if __name__ == "__main__":
    main()
