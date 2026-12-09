#!/usr/bin/env python3
"""Build one interactive page that shows a product, from a data file the skill writes.

    python3 -B build_demo.py product-demo-<slug>.json product-demo-<slug>.html   # build the page
    python3 -B build_demo.py product-demo-<slug>.json --check                    # validate only, list every problem
    python3 -B build_demo.py data.json out.html --theme theme.json               # skin it with a product's own tokens

Two modes, chosen by the data's `mode`:
  demonstration  the product in use: scenarios played on a simulated stage (a map of moving things, a device
                 with wireframe screens, or a flow of boxes and links), the decision the product takes, the log,
                 a player with a timeline; then how it works, why it matters, compared; and what is built today.
  direction      a paged deck for a group that must decide which product to build: a cover with one question,
                 chapters that each ask a decision, comparisons, objections, patterns with sources, options,
                 proposed screens, the decision asked, the order of what ships.

One self-contained file: no network (a content security policy forbids it), no dependency, opens from disk in any
browser and prints. The data is embedded as JSON and drawn by the script inside the page; nothing from the data is
ever inserted as markup, no address is built from it, and nothing is stored in the browser. Every key is named in
a closed list here: an unknown key, an id that does not resolve, a figure without its source, a scenario that ends
without a decision, a comparison the product wins in every column, a value shaped like a secret: all are refused,
and nothing is written. references/data-schema.md is the schema in prose.

The look follows the page of engineering-report: quiet neutral chrome, one accent, colour where it carries meaning.
That design follows the unslop method by Damir Sokolovsky (@heydamir), licensed CC BY 4.0. Keep this credit in any copy.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

MODES = ("demonstration", "direction")
# What is real and what is not, wherever something is shown that a viewer could take for the product itself.
STATUSES = ("live", "built", "in test", "simulated", "designed", "planned")
AUDIENCES = ("investor", "customer", "partner", "press", "internal")
OUTSIDE = ("investor", "customer", "partner")           # in front of these, "built today" is never left out
TONES = ("ok", "warn", "stop", "info", "dim")
VERDICTS = ("ok", "warn", "stop", "info")
BASES = ("estimate", "simulated")
STAGES = ("map", "screen", "flow")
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
# Wireframe primitives: type -> (required, optional). Every block may also carry id, tone and hidden.
BLOCKS = {
    "bar": ((), ("title", "back", "action")), "title": ((), ("text", "sub")), "text": ((), ("text", "lines")),
    "list": (("rows",), ()), "card": ((), ("title", "text", "blocks")), "button": ((), ("label", "kind")),
    "chips": ((), ("items", "count", "active")), "input": ((), ("label", "value", "placeholder")), "toggle": ((), ("label", "on")),
    "figure": (("value",), ("label",)), "chart": (("values",), ("kind", "label")), "tabs": ((), ("items", "count", "active")),
    "toast": (("text",), ("result",)), "modal": (("title",), ("text", "actions")),
}
ROW_KEYS = ("title", "sub", "amount", "avatar", "tone")
# The fixed words of the page. A `labels` object may translate them; nothing else on the page is translated.
LABEL_KEYS = (
    "How it works", "Why it matters", "Compared", "Target product", "Built today", "Scenarios", "Where it stops", "Decision", "No decision yet", "Log", "Nothing logged yet",
    "Play", "Pause", "Restart", "Speed", "Timeline", "Everything shown is the target product, simulated.", "Never done", "Source", "checked", "estimate", "simulated",
    "Today", "With the product", "Legend", "full", "partial", "none", "unknown", "live", "built", "in test", "designed", "planned", "use case", "customer case",
    "Light", "Dark", "Draft", "Final", "Index", "Previous", "Next", "Close", "Recommended", "Gains", "Costs", "What is asked", "Asked of", "By when", "If nobody decides",
    "Earns", "Said against", "Answer", "answered", "open", "moved to chapter", "To confirm", "Record", "Evidence", "Decision asked", "Dates from",
)
THEME_KEYS = {"name", "mode", "accent", "accent_ink", "neutral", "font", "mono", "radius"}
THEME_MODES = ("dark", "light", "auto")
THEME_NEUTRALS = ("graphite", "warm", "ink")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
FONT = re.compile(r"[A-Za-z0-9 ,'\"-]{1,120}")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}")
RESERVED = {"constructor", "prototype", "hasOwnProperty", "toString", "valueOf"}
LANG = re.compile(r"[a-z]{2,3}(-[A-Z]{2})?")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
MONTH = re.compile(r"\d{4}-\d{2}(-\d{2})?")
HHMM = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
S, M, L = 80, 180, 700                                   # caps: a label, a title or a line, a paragraph
MAX_BYTES, MAX_STR, MAX_T = 2_000_000, 900, 900
# A figure in prose: a percentage, a multiple, an amount of money, a quantity in thousands or millions.
FIGURE = re.compile(r"(?<![A-Za-z0-9])(?:[$€£]\s?\d|(?:CHF|EUR|USD|GBP)\s?\d|\d[\d.,']*\s?(?:%|x\b|[kKM]\b|bn\b|(?:CHF|EUR|USD|GBP)\b))")
ADDRESS = re.compile(r"[A-Za-z][A-Za-z0-9+.-]{1,20}://|\bwww\.[A-Za-z0-9-]+\.|\b(?:javascript|data|vbscript|file|mailto)\s*:", re.I)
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

    def err(self, where: str, msg: str) -> None:
        if len(self.P) < 200:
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
    for k in ("accent", "accent_ink"):
        if k in t and not (isinstance(t[k], str) and HEX.fullmatch(t[k])):
            v.err(where, f"'{k}' is a colour written as #rrggbb")
    for k in ("font", "mono"):
        if k in t and not (isinstance(t[k], str) and FONT.fullmatch(t[k])):
            v.err(where, f"'{k}' is a list of font names: letters, digits, spaces, commas, quotes and hyphens, at most 120 characters")
    v.num(t, "radius", where, 0, 20, whole=True)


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
            if v.obj(r, rw, (), ROW_KEYS):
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


# ---------------------------------------------------------------- demonstration

def check_stage(x, v: V) -> dict:
    """The stage definition. Returns what a step may refer to."""
    ctx = {"kind": None, "actors": {}, "zones": {}, "paths": {}, "devices": {}, "screens": {}, "nodes": {}, "links": {}}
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
        ctx.update(devices=v.ids(devices, "device"), screens={i: held.get(id(s), {}) for i, s in v.ids(screens, "screen").items()})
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
            if v.obj(s, sw, ("device", "screen")) and v.ref(s, "device", sw, ctx["devices"], "device") and v.ref(s, "screen", sw, ctx["screens"], "screen"):
                run["shown"][s["device"]] = s["screen"]
                run["patched"][s["device"]] = {}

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
                    bad = sorted(safe(k, 40) for k in st if k in ("type", "id", "blocks"))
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
    last, run = -1.0, {"shown": {}, "patched": {}, "notes": set()}
    verdicts = d.get("verdicts") if isinstance(d.get("verdicts"), dict) else {}
    for i, (st, sw) in enumerate(steps):
        if not v.obj(st, sw, ("t",), ("caption", "stage", "entities", "readouts", "decision", "log", "outcome")):
            continue
        if v.num(st, "t", sw, 0, MAX_T):
            if st["t"] <= last:
                v.err(sw, f"times ascend: {st['t']} comes after {last}")
            last = max(last, st["t"])
        if len(st) < 2:
            v.err(sw, "a step changes something: a caption, the stage, a state, a decision, a log line")
        v.text(st, "caption", sw, 200)
        if "stage" in st:
            check_step_stage(st["stage"], v, sw + ".stage", ctx, run)
        if i == 0 and ctx["kind"] == "screen" and not run["shown"]:
            v.err(sw, "the first step shows a screen on a device: the stage is empty until then")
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
    if steps and isinstance(steps[-1][0], dict) and not ("decision" in steps[-1][0] or "outcome" in steps[-1][0]):
        v.err(w, "the last step holds a decision or an outcome: a scenario ends on what the product did")
    if v.num(s, "duration", w, 1, MAX_T) and s["duration"] < last:
        v.err(w, "'duration' is shorter than the time of the last step")


def check_figure(x, v: V, w: str) -> None:
    if v.obj(x, w, ("value", "text"), ("source", "checked", "basis")):
        v.text(x, "value", w, 24)
        v.text(x, "text", w, 300)
        v.sourced(x, w, need=True)


def check_demo(d: dict, v: V) -> None:
    v.obj(d, "data", ("mode", "product", "generated", "audience", "main", "stage", "scenarios"),
          ("lang", "labels", "theme", "verdicts", "entities", "readouts", "built_today", "how", "why", "compared"))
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


def validate(d) -> list[str]:
    v = V()
    if not isinstance(d, dict):
        return ["data: must be an object"]
    scan(d, v)
    if d.get("mode") not in MODES:
        v.err("data", "'mode' is demonstration or direction")
        return v.P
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
        if not isinstance(lb, dict) or any(k not in LABEL_KEYS or not isinstance(x, str) or not x.strip() or len(x) > 90 for k, x in lb.items()):
            v.err("labels", "maps a fixed word of the page to its translation, at most 90 characters; the fixed words are listed in references/data-schema.md")
    if "theme" in d:
        check_theme(d["theme"], v)
    (check_demo if d["mode"] == "demonstration" else check_direction)(d, v)
    return v.P


def embed(obj) -> str:
    """JSON that cannot close or open a tag inside the page, whatever the data holds."""
    s = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), (" ", "\\u2028"), (" ", "\\u2029")):
        s = s.replace(a, b)
    return s


def render(d: dict) -> str:
    """The page for one data file. The data goes in as JSON text, in one pass: it is never scanned again."""
    name = d.get("product", {}).get("name", "") if isinstance(d.get("product"), dict) else ""
    title = f"{name}: {'demonstration' if d.get('mode') == 'demonstration' else 'direction'}"
    lang = d.get("lang") if isinstance(d.get("lang"), str) and LANG.fullmatch(d["lang"]) else "en"
    parts = {"TITLE": re.sub(r"[<>&\"']", "", safe(title, 120)), "LANG": lang, "DATA": embed(d)}
    return re.sub(r"__(TITLE|LANG|DATA)__", lambda k: parts[k.group(1)], PAGE)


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
--mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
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
.stage > svg{position:absolute;inset:0;width:100%;height:100%;display:block}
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

@media screen and (max-width:1100px){
 .demo{grid-template-columns:260px minmax(0,1fr) 300px}
 .brand span{display:none}
}
@media screen and (max-width:860px){
 .top{flex-wrap:wrap;gap:8px 12px;padding:8px 16px}
 .brand{flex:1 1 auto}
 .tools{flex:0 0 auto}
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
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@page{size:A4 landscape;margin:12mm}
@media print{
 html,html[data-theme],html[data-neutral]{--sb:#fff!important;--bg:#fff!important;--card:#fff!important;--raised:#f4f4f5!important;--canvas:#fff!important;--txc:23,23,23!important;--tx:#171717!important;--tx2:#374151!important;--tx3:#4b5563!important;--sh:none!important;--accent-ink:#3f6212!important;--pos:#15803d!important;--neg:#b91c1c!important;--warn:#92400e!important;color-scheme:light}
 .top{position:static;min-height:0;padding:0 0 8px;border:0;zoom:.71}
 .tabs,.seg,.ib,.player,.dkn,.dkt,.ix{display:none!important}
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
 h1,h2,h3{break-after:avoid}
}
</style>
</head>
<body>
<div id="app"></div>
<noscript><p class="ns">This page draws its content with a script. Open it in a browser with scripts enabled.</p></noscript>
<script id="data" type="application/json">__DATA__</script>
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
var STATUSES = ["live","built","in test","simulated","designed","planned"], TONES = ["ok","warn","stop","info","dim"], VERD = ["ok","warn","stop","info"];
var REDUCED = typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var ICONS = {play:"M5 3.5v9l7.5-4.5z", pause:"M5.5 3.5v9M10.5 3.5v9", restart:"M3.2 8a4.8 4.8 0 1 0 1.5-3.5M3 2.8v2.9h2.9", prev:"M10 3.5 5.5 8l4.5 4.5", next:"M6 3.5 10.5 8 6 12.5",
  yes:"M3.5 8.5l3 3 6-7", no:"M4 4l8 8M12 4l-8 8", warn:"M8 3.5v5.5M8 12v.4", dot:"M8 7.6v.8", list:"M3 4.5h10M3 8h10M3 11.5h10",
  sun:"M8 5.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6zM8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1",
  moon:"M13 9.5A5.5 5.5 0 0 1 6.5 3a5.5 5.5 0 1 0 6.5 6.5z"};
function icon(name){ var s = sv("svg", "i", {viewBox:"0 0 16 16", "aria-hidden":"true"}); s.appendChild(sv("path", null, {d: ICONS[name]})); return s; }
function status(s){
  s = pick(STATUSES, s, null);
  if (!s) return null;
  return add(el("span", "st st-" + s.replace(" ", "-")), el("i"), el("span", null, T(s)));
}
function chip(text, tone){ return el("span", "chip t-" + pick(TONES, tone, "dim"), text); }
function basisTag(o){ var b = pick(["estimate","simulated"], rec(o).basis, null); return b ? el("span", "tag q", T(b)) : null; }
function srcLine(o){
  o = rec(o);
  var b = pick(["estimate","simulated"], o.basis, null), t = "";
  if (typeof o.source === "string") t = T("Source") + ": " + o.source + (typeof o.checked === "string" ? " · " + T("checked") + " " + o.checked : "");
  else if (b) t = T(b);
  return t ? el("p", "src", t) : null;
}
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
  if (themeBtn){ clear(themeBtn); themeBtn.appendChild(icon(t === "dark" ? "sun" : "moon")); themeBtn.setAttribute("aria-label", T(t === "dark" ? "Light" : "Dark")); }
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
  if (darkQ && typeof darkQ.addEventListener === "function") darkQ.addEventListener("change", applyTheme);
  window.addEventListener("beforeprint", function(){ printing = true; applyTheme(); });
  window.addEventListener("afterprint", function(){ printing = false; applyTheme(); });
})();

/* ---- wireframes: a device frame and a closed set of blocks. Text where the data gives it, grey bars where it
   does not; any block may be the accent or dimmed. `seen` holds the overlays already on screen, so they do not
   animate in twice ---- */
var BLOCKS = ["bar","title","text","list","card","button","chips","input","toggle","figure","chart","tabs","toast","modal"], FRAMES = ["phone","desktop","panel"];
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
  var t = pick(BLOCKS, b.type, null), e, m;
  if (!t || b.hidden === true) return null;
  e = el("div", "wb wb-" + t + tone(b));
  if (t === "bar"){
    add(e, b.back === true ? el("i", "wg-back") : null, typeof b.title === "string" ? el("b", null, b.title) : el("i", "wbar"), typeof b.action === "string" ? el("span", "wact", b.action) : null);
  } else if (t === "title"){
    add(e, typeof b.text === "string" ? el("b", null, b.text) : el("i", "wbar w60"), typeof b.sub === "string" ? el("span", null, b.sub) : null);
  } else if (t === "text"){
    e.appendChild(typeof b.text === "string" ? el("p", null, b.text) : lines(clamp(Math.round(N(b.lines, 2)), 1, 6)));
  } else if (t === "list"){
    recs(b.rows).slice(0, 8).forEach(function(r){
      var row = el("div", "wrow" + tone(r)), mid = el("div", "wrm");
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
  } else if (t === "input"){
    m = typeof b.value === "string";
    add(e, typeof b.label === "string" ? el("span", null, b.label) : null, el("div", m ? null : "ph", m ? b.value : S(b.placeholder)));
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
    arr(b.actions).slice(0, 2).forEach(function(x){ if (typeof x === "string") m.appendChild(el("span", null, x)); });
    if (m.firstChild) e.appendChild(m);
  }
  if (typeof b.id === "string" && reg) reg[b.id] = e;
  return e;
}
function wire(frame, blocks, seen){
  frame = pick(FRAMES, frame, "phone");
  var f = el("div", "wf wf-" + frame), reg = O(), body = el("div", "wf-body"), over = el("div", "wf-over"), foot = null, now = O();
  if (frame === "desktop") f.appendChild(add(el("div", "wf-chrome"), el("i"), el("i"), el("i"), el("span")));
  if (frame === "phone") f.appendChild(el("div", "wf-ear"));
  recs(blocks).slice(0, 16).forEach(function(b, i){
    var e = block(b, reg, false), key = typeof b.id === "string" ? b.id : "#" + i;
    if (!e) return;
    if (b.type === "tabs") foot = e;
    else if (b.type === "toast" || b.type === "modal"){
      now[key] = 1;
      if (seen && !seen[key]) e.classList.add("enter");
      if (b.type === "modal") over.classList.add("scrim");
      over.appendChild(e);
    } else body.appendChild(e);
  });
  add(f, body, foot, over.firstChild ? over : null);
  return {el: f, reg: reg, over: now};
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
  return {el: host, layout: layout, paint: paint, frame: frame, height: function(W){ return W / cols < 132 ? cols * 108 : Math.max(rows * 132, 300); }};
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
    actors[a.id] = {a: a, g: grp, x: 0, y: 0};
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
  return {load: load, layout: layout, paint: paint, frame: frame, height: function(w){ return clamp(Math.round((w - 44) * PH / PW + 64), 240, 480); }};
}

/* ---- the screen stage: one or two devices, each showing a screen of the definition with the changes the steps
   made to it, and the block the user tapped in the step just applied ---- */
function screenStage(host, def){
  var wrap = el("div", "devs"), devs = recs(def.devices).slice(0, 2), screens = byId(def.screens), slots = O(), EM = {phone:[23, 45], desktop:[50, 33], panel:[28, 33]};
  host.appendChild(wrap);
  devs.forEach(function(d){
    if (typeof d.id !== "string" || slots[d.id]) return;
    var box = el("div", "dev"), hold = el("div");
    wrap.appendChild(add(box, hold, typeof d.label === "string" ? el("span", null, d.label) : null));
    slots[d.id] = {frame: pick(FRAMES, d.frame, "phone"), box: box, hold: hold, seen: O(), scr: null};
  });
  function patched(b, P){
    var out = O(), k, set = typeof b.id === "string" && P ? P[b.id] : null;
    for (k in b) if (own(b, k)) out[k] = b[k];
    if (set) for (k in set) if (own(set, k) && k !== "type" && k !== "id" && k !== "blocks") out[k] = set[k];
    if (Array.isArray(b.blocks)) out.blocks = recs(b.blocks).map(function(x){ return patched(x, P); });
    return out;
  }
  function paint(st){
    var id, sl, scr, w;
    for (id in slots){
      sl = slots[id]; scr = typeof st.screen[id] === "string" ? screens[st.screen[id]] : null;
      if (sl.scr !== st.screen[id]) sl.seen = O();
      sl.scr = st.screen[id]; sl.box.hidden = !scr;
      w = wire(sl.frame, scr ? recs(scr.blocks).map(function(b){ return patched(b, st.patch[id]); }) : [], sl.seen);
      sl.seen = w.over;
      if (st.tap && st.tap.device === id && typeof st.tap.id === "string" && w.reg[st.tap.id]) w.reg[st.tap.id].classList.add("tapped");
      clear(sl.hold); sl.hold.appendChild(w.el);
    }
    layout();
  }
  function layout(){
    var w = host.clientWidth - 32, h = host.clientHeight - 64, id, ew = 0, eh = 0, n = 0;
    if (w <= 0 || h <= 0) return;
    for (id in slots) if (!slots[id].box.hidden){ ew += EM[slots[id].frame][0]; eh = Math.max(eh, EM[slots[id].frame][1]); n++; }
    if (n) wrap.style.setProperty("--wfs", clamp(Math.min((w - (n - 1) * (w < 420 ? 12 : 28)) / ew, h / eh), 5, 13).toFixed(2) + "px");
  }
  return {load: function(){}, layout: layout, paint: paint, frame: function(){}, height: function(w){ return devs.length > 1 ? clamp(Math.round(w * .98), 360, 520) : 500; }};
}
function two(n){ return (n < 10 ? "0" : "") + n; }
function cell(v){ v = pick(["full","partial","none","unknown"], v, "unknown"); var c = el("span", "cg c-" + v, v === "unknown" ? "?" : null); c.setAttribute("title", T(v)); return c; }
function figure(f, key, label){ f = rec(f); return add(el("div", "fig" + (key ? " key" : "")), label ? el("div", "l", label) : null, el("div", "n", f.value), el("p", null, f.text), srcLine(f)); }

/* ---- demonstration ---- */
function demo(){
  var SC = recs(D.scenarios).slice(0, 12), STG = rec(D.stage), KIND = pick(["map","screen","flow"], STG.kind, "map"), ENT = recs(D.entities).slice(0, 12), RO = recs(D.readouts).slice(0, 2);
  var VL = rec(D.verdicts), MAIN = rec(D.main), PROD = rec(D.product), BT = isRec(D.built_today) ? D.built_today : null;
  var built = false, ci = 0, cur = O(), steps = [], dur = 1, time = 0, playing = false, speed = 1, shown = -1, raf = 0, timer = 0, last = 0, decAt = -1, logN = 0, drag = false, ticks = [];
  var narrowQ = typeof window.matchMedia === "function" ? window.matchMedia("screen and (max-width:860px)") : null, SPEEDS = [1, 2, 4, .5];
  var top = el("header", "top"), tabsEl = el("nav", "tabs"), tools = el("div", "tools"), mainEl = el("main"), sections = O(), tabBtns = O(), diagrams = [], segBtns = [];
  var VIEWS = [["main", S(MAIN.label) || "Demo"]];
  if (isRec(D.how)) VIEWS.push(["how", T("How it works")]);
  if (isRec(D.why)) VIEWS.push(["why", T("Why it matters")]);
  if (isRec(D.compared)) VIEWS.push(["compared", T("Compared")]);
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
  } else tools.appendChild(el("span", "fixed", T("Everything shown is the target product, simulated.")));
  tools.appendChild(themeButton());
  add(app, top, mainEl);

  /* the main screen */
  var banner = el("div", "bt"), grid = el("div", "demo"), colL = el("div", "col col-l"), colC = el("div", "col-c"), colR = el("div", "col col-r"), pickEl = el("div", "pick"), briefEl = el("dl", "brief"), scBtns = [];
  var strip = el("div", "strip"), meta = el("div", "meta"), h2 = el("h2"), clk = el("span", "clk"), mark = el("span"), roEls = O(), stageEl = el("div", "stage k-" + KIND), capEl = el("div", "cap"), player = el("div", "player");
  var playB = btn("ib key", T("Play")), restB = btn("ib", T("Restart")), track = el("div", "track"), fill = el("div", "fill"), head = el("div", "head"), tm = el("span", "tm"), spdB = btn("ib spd", T("Speed"));
  var entBox = el("div"), decBox = el("div"), logBox = el("div"), entRows = O();
  var stage = KIND === "map" ? mapStage(stageEl, STG) : KIND === "screen" ? screenStage(stageEl, STG) : (function(){
    var dg = diagram(STG, true), hops = [];
    dg.el.classList.add("fill"); stageEl.appendChild(dg.el);
    return {load: function(){}, layout: function(){ dg.layout(stageEl.clientWidth, stageEl.clientHeight); }, paint: function(st){ hops = st.hops; dg.paint(st); }, frame: function(t){ dg.frame(t, hops); }, height: dg.height};
  })();
  pickEl.appendChild(el("div", "hd", T("Scenarios")));
  SC.forEach(function(s, i){
    var b = btn("sc"), sl = el("span", "sl"), o = rec(s.origin);
    add(b, el("b", null, s.title), el("span", "cx", s.context),
        add(sl, status(s.status), el("span", null, typeof s.status_note === "string" ? s.status_note : T(pick(["use case","customer case"], o.kind, "use case")) + ": " + S(o.ref))));
    b.addEventListener("click", function(){ load(i); });
    pickEl.appendChild(b); scBtns.push({el: b, sl: sl});
  });
  add(strip, h2, add(meta, mark, clk));
  RO.forEach(function(r){
    if (typeof r.id !== "string") return;
    var v = el("b", null, "-");
    meta.appendChild(add(el("span", "ro"), el("span", null, r.label), v)); roEls[r.id] = v;
  });
  track.setAttribute("role", "slider"); track.setAttribute("tabindex", "0"); track.setAttribute("aria-label", T("Timeline")); track.setAttribute("aria-valuemin", "0");
  add(player, playB, restB, add(track, fill, head), tm, spdB);
  restB.appendChild(icon("restart"));
  add(colL, pickEl, briefEl);
  add(colC, strip, stageEl, capEl, player);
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
  add(colR, add(el("div", "pn"), el("div", "hd", T("Decision")), decBox), add(el("div", "pn"), el("div", "hd", T("Log")), logBox));
  if (BT){
    var left = el("div"), counts = el("div", "cnt"), tally = O(), never = arr(BT.never).filter(function(x){ return typeof x === "string"; }).slice(0, 6), ul = el("ul");
    SC.forEach(function(s){ var k = pick(STATUSES, s.status, null); if (k) tally[k] = (tally[k] || 0) + 1; });
    counts.appendChild(el("span", "m", T("Scenarios")));
    STATUSES.forEach(function(k){ if (tally[k]) counts.appendChild(add(el("span"), el("b", null, String(tally[k])), status(k))); });
    add(left, el("h2", null, T("Built today")), el("p", null, BT.text), counts, never.length ? add(el("p", "nv"), el("b", null, T("Never done") + ": "), el("span", null, never.join(" · "))) : null, srcLine(BT));
    recs(BT.items).slice(0, 12).forEach(function(it){
      ul.appendChild(add(el("li"), status(it.status) || el("span"), add(el("span"), el("b", null, it.label), typeof it.note === "string" ? el("span", null, " " + it.note) : null)));
    });
    add(banner, left, ul);
  }
  banner.hidden = true;
  add(sections.main, banner, add(grid, colL, colC, colR));

  function clock(t){
    var m = /^(\d\d):(\d\d)$/.exec(S(cur.clock_start)), k = clamp(N(cur.time_scale, 1), 1, 3600), s = Math.floor(t * k + 1e-6);
    if (!m) return "T+" + two(Math.floor(s / 60)) + ":" + two(s % 60);
    s = (s + (+m[1]) * 3600 + (+m[2]) * 60) % 86400;
    return two(Math.floor(s / 3600)) + ":" + two(Math.floor(s % 3600 / 60)) + (k >= 30 ? "" : ":" + two(s % 60));
  }
  function mmss(t){ t = Math.floor(t + 1e-6); return Math.floor(t / 60) + ":" + two(t % 60); }
  function idxAt(t){ var n = 0; while (n < steps.length && N(steps[n].t, 0) <= t + 1e-9) n++; return n; }
  /* The state after n steps, always rebuilt from the first one: scrubbing back is the same computation as playing forward. */
  function compute(n){
    var st = {caption: null, ent: O(), ro: O(), dec: null, decAt: -1, log: [], out: null, hidden: O(), zones: O(), notes: [], focus: null,
              screen: O(), patch: O(), tap: null, links: O(), nodes: O(), hops: []};
    steps.slice(0, n).forEach(function(s, i){
      var g = rec(s.stage), t = N(s.t, 0);
      if (typeof s.caption === "string") st.caption = s.caption;
      recs(s.entities).forEach(function(e){ if (typeof e.id === "string") st.ent[e.id] = e; });
      recs(s.readouts).forEach(function(r){ if (typeof r.id === "string") st.ro[r.id] = r; });
      if (isRec(s.decision)){ st.dec = s.decision; st.decAt = i; }
      if (isRec(s.log)) st.log.push({t: t, e: s.log});
      if (isRec(s.outcome)) st.out = s.outcome;
      recs(g.actors).forEach(function(a){ if (typeof a.id === "string" && typeof a.hidden === "boolean") st.hidden[a.id] = a.hidden; });
      recs(g.zones).forEach(function(z){ if (typeof z.id === "string") st.zones[z.id] = z.state; });
      arr(g.drop).forEach(function(id){ st.notes = st.notes.filter(function(x){ return x.id !== id; }); });
      recs(g.notes).forEach(function(x){
        if (typeof x.id !== "string") return;
        st.notes = st.notes.filter(function(y){ return y.id !== x.id; }); st.notes.push(x);
      });
      if (typeof g.focus === "string") st.focus = g.focus;
      st.tap = isRec(g.tap) ? g.tap : null;
      recs(g.show).forEach(function(x){ if (typeof x.device === "string"){ st.screen[x.device] = x.screen; st.patch[x.device] = O(); } });
      recs(g.patch).forEach(function(p){
        if (typeof p.device !== "string" || typeof p.id !== "string" || !isRec(p.set)) return;
        var P = st.patch[p.device] || (st.patch[p.device] = O()), m = P[p.id] || (P[p.id] = O()), k;
        for (k in p.set) if (own(p.set, k)) m[k] = p.set[k];
      });
      if (g.clear === true){ st.links = O(); st.nodes = O(); }
      st.hops = [];
      recs(g.hops).forEach(function(h){ if (typeof h.link === "string"){ st.links[h.link] = h; st.hops.push({link: h.link, t: t}); } });
      recs(g.nodes).forEach(function(x){ if (typeof x.id === "string") st.nodes[x.id] = x; });
    });
    return st;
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
    if (!st.dec) decBox.appendChild(el("div", "dc none", T("No decision yet")));
    else {
      d = st.dec; v = pick(VERD, d.verdict, "info"); card = el("div", "dc" + (playing && st.decAt !== decAt ? " enter" : ""));
      add(card, el("span", "vd tc-" + v, own(VL, v) && typeof VL[v] === "string" ? VL[v] : v), el("h3", null, d.title));
      arr(d.why).slice(0, 3).forEach(function(x){ if (typeof x === "string") card.appendChild(el("p", "wy", x)); });
      ev = recs(d.evidence).slice(0, 6);
      if (ev.length){
        list = el("ul", "ev"); list.setAttribute("aria-label", T("Evidence"));
        ev.forEach(function(x){ list.appendChild(add(el("li", x.ok === true ? "y" : "n"), icon(x.ok === true ? "yes" : "no"), el("span", null, x.text))); });
        card.appendChild(list);
      }
      if (isRec(d.key)) add(card, add(el("div", "ky"), el("b", null, d.key.value), el("span", null, d.key.meaning), basisTag(d.key)), typeof d.key.source === "string" ? srcLine(d.key) : null);
      if (typeof d.record === "string") card.appendChild(el("p", "m rc", T("Record") + " " + d.record));
      decBox.appendChild(card);
    }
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
    scBtns.forEach(function(b, i){ b.el.setAttribute("aria-current", i === ci ? "true" : "false"); b.sl.hidden = !built; });
    segBtns.forEach(function(b){ b[0].setAttribute("aria-pressed", b[1] === built ? "true" : "false"); });
    banner.hidden = !built;
    clear(briefEl);
    recs(cur.brief).slice(0, 4).forEach(function(x){ add(briefEl, el("dt", null, x.label), el("dd", null, x.text)); });
    if (typeof cur.limit === "string") add(briefEl, el("dt", null, T("Where it stops")), el("dd", "lim", cur.limit));
  }
  function render(force){
    var n = idxAt(time), st;
    if (force || n !== shown){ shown = n; st = compute(n); paintPanels(st, n); stage.paint(st, st.ent); }
    stage.frame(time); paintClock();
  }
  /* The clock: one animation frame at a time while playing, or one timeout per step where motion is reduced.
     It is the only timer on the page, and it is cancelled on pause, at the end and when the tab is hidden. */
  function pause(){
    playing = false;
    if (raf) window.cancelAnimationFrame(raf);
    if (timer) window.clearTimeout(timer);
    raf = 0; timer = 0; paintPlayer();
  }
  function tick(now){
    raf = 0;
    if (!playing) return;
    time = Math.min(dur, time + clamp((now - last) / 1000, 0, .25) * speed); last = now;
    render(false);
    if (time >= dur) pause(); else raf = window.requestAnimationFrame(tick);
  }
  function hop(){
    var n = idxAt(time), next = n < steps.length ? N(steps[n].t, 0) : dur;
    timer = window.setTimeout(function(){
      timer = 0;
      if (!playing) return;
      time = Math.min(dur, next); render(false);
      if (time >= dur) pause(); else hop();
    }, clamp((next - time) * 1000 / speed, 300, 6000));
  }
  function play(){
    if (playing) return;
    if (time >= dur) time = 0;
    playing = true; paintPlayer(); render(false);
    if (REDUCED) hop(); else { last = window.performance.now(); raf = window.requestAnimationFrame(tick); }
  }
  function seek(t){
    var was = playing;
    pause(); time = clamp(t, 0, dur); render(false);
    if (was && time < dur) play();
  }
  function load(i){
    var lastT = 0;
    pause();
    ci = clamp(i, 0, Math.max(SC.length - 1, 0)); cur = SC[ci] || O(); steps = recs(cur.steps).slice(0, 40);
    steps.forEach(function(s){ lastT = Math.max(lastT, N(s.t, 0)); });
    dur = clamp(Math.max(N(cur.duration, 0), lastT + 3), 1, 900); time = 0; shown = -1; decAt = -1; logN = 0;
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
    stage.load(cur); paintStatic(); render(true);
  }
  function layout(){
    if (narrowQ && narrowQ.matches) stageEl.style.height = stage.height(stageEl.clientWidth) + "px"; else stageEl.style.removeProperty("height");
    stage.layout();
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
  restB.addEventListener("click", function(){ pause(); time = 0; render(true); });
  spdB.addEventListener("click", function(){ speed = SPEEDS[(SPEEDS.indexOf(speed) + 1) % SPEEDS.length]; paintPlayer(); if (playing && REDUCED){ pause(); play(); } });
  track.addEventListener("pointerdown", function(ev){
    if (ev.target !== track && ev.target !== fill) return;
    drag = true; pause();
    try { track.setPointerCapture(ev.pointerId); } catch (e) {}
    time = at(ev); render(false);
  });
  track.addEventListener("pointermove", function(ev){ if (drag){ time = at(ev); render(false); } });
  ["pointerup", "pointercancel", "lostpointercapture"].forEach(function(n){ track.addEventListener(n, function(){ drag = false; }); });
  track.addEventListener("keydown", function(ev){
    if (ev.key === "ArrowRight" || ev.key === "ArrowLeft"){ ev.preventDefault(); near(ev.key === "ArrowRight" ? 1 : -1); }
    else if (ev.key === "Home"){ ev.preventDefault(); seek(0); } else if (ev.key === "End"){ ev.preventDefault(); seek(dur); }
  });
  document.addEventListener("keydown", function(ev){
    var t = ev.target, tag = t && t.tagName;
    if (ev.key === " " && tag !== "BUTTON" && sections.main.classList.contains("on")){ ev.preventDefault(); if (playing) pause(); else play(); }
  });
  document.addEventListener("visibilitychange", function(){ if (document.hidden) pause(); });
  window.addEventListener("resize", layout);
  window.addEventListener("beforeprint", layout);
  if (typeof window.matchMedia === "function" && typeof window.matchMedia("print").addEventListener === "function") window.matchMedia("print").addEventListener("change", layout);
  if (typeof window.ResizeObserver === "function") new window.ResizeObserver(layout).observe(stageEl);

  /* how it works, why it matters, compared */
  (function(){
    var h = D.how, y = D.why, c = D.compared, v, dg, cards, t, tr, m;
    if (isRec(h)){
      v = add(el("div", "view"), el("h1", null, h.claim), el("p", "lead", h.text));
      if (isRec(h.diagram)){ dg = diagram(h.diagram, false); diagrams.push(dg); v.appendChild(add(el("div", "box"), dg.el)); }
      cards = el("div", "cards");
      recs(h.steps).slice(0, 6).forEach(function(x, i){ cards.appendChild(add(el("div", "card"), el("span", "no", two(i + 1)), el("h3", null, x.title), el("p", null, x.text))); });
      sections.how.appendChild(add(v, cards.firstChild ? cards : null, srcLine(h)));
    }
    if (isRec(y)){
      v = add(el("div", "view"), el("h1", null, y.claim), typeof y.text === "string" ? el("p", "lead", y.text) : null);
      v.appendChild(add(el("div", "duo"), add(el("div", "card"), el("h3", null, rec(y.left).title), bullets(rec(y.left).items)), add(el("div", "card key"), el("h3", null, rec(y.right).title), bullets(rec(y.right).items))));
      if (isRec(y.measure)){
        m = y.measure;
        v.appendChild(add(el("div", "msr"), el("h2", null, m.label), add(el("div", "duo"), add(el("div", "card"), figure(m.today, false, T("Today"))), add(el("div", "card key"), figure(m["with"], true, T("With the product"))))));
      }
      sections.why.appendChild(add(v, srcLine(y)));
    }
    if (isRec(c)){
      v = add(el("div", "view"), el("h1", null, c.claim), typeof c.text === "string" ? el("p", "lead", c.text) : null);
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
      sections.compared.appendChild(add(v, tr, typeof c.note === "string" ? el("p", "note", c.note) : null, srcLine(c)));
    }
  })();
  paintPlayer(); show("main"); load(0);
}

/* ---- direction: a paged deck ---- */
function deck(){
  var PG = recs(D.pages).slice(0, 60), CH = recs(D.chapters).slice(0, 8), chBy = byId(CH), inCh = O(), n = PG.length, at = 0, PROD = rec(D.product);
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
    return add(s, srcLine(p));
  }
  PG.forEach(function(p, i){
    var s = page(p, i), d = btn("dot" + (i && PG[i - 1].chapter !== p.chapter ? " g" : ""), (i + 1) + " " + S(p.title));
    d.addEventListener("click", function(){ go(i); });
    pages.push(s); main.appendChild(s); dotEls.push(d); dots.appendChild(d);
  });
  (function(){                                         /* the index: every page under its chapter */
    var close = btn("ib", T("Close")), grp = null, lastCh = null;
    close.appendChild(icon("no")); close.addEventListener("click", function(){ ix.hidden = true; cntB.focus(); });
    ix.appendChild(add(el("div", "ixh"), el("h2", null, T("Index")), close));
    PG.forEach(function(p, i){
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
}

if (D.mode === "direction") deck(); else demo();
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", help="the data file the skill wrote: product-demo-<slug>.json")
    ap.add_argument("out", nargs="?", help="the page to write: product-demo-<slug>.html")
    ap.add_argument("--check", action="store_true", help="validate only: list every problem, write nothing")
    ap.add_argument("--theme", metavar="FILE", help="a theme file (accent, neutral, fonts, radius, mode); it replaces the data's own 'theme'")
    a = ap.parse_args()
    src, theme = Path(a.data).expanduser(), Path(a.theme).expanduser() if a.theme else None
    if src.is_symlink() or (theme is not None and theme.is_symlink()):
        sys.exit("an input is a symbolic link: it could point at a file that is not this product's. Nothing built")
    d = load(src, "data file")
    if theme is not None:
        t = load(theme, "theme file")
        if isinstance(d, dict):
            d = dict(d, theme=t.get("theme", t) if isinstance(t, dict) else t)
    problems = validate(d)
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
    else:
        line = f"direction, {len(d['pages'])} pages in {len(d['chapters'])} chapter(s), stamp {d['stamp']}"
    if a.check:
        print(f"ok   {safe(src)}: {line}")
        return
    if not a.out:
        sys.exit("give the page to write, or --check")
    out = Path(a.out).expanduser()
    if out.is_symlink():
        sys.exit("the output path is a symbolic link: nothing written")
    if out.suffix.lower() not in (".html", ".htm"):
        sys.exit("the output is a page: give it a name ending in .html")
    if out.resolve() == src.resolve():
        sys.exit("the output would overwrite the data file: nothing written")
    html = render(d)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"ok   {safe(out)}: {line}, {len(html) // 1024} KB")


if __name__ == "__main__":
    main()
