#!/usr/bin/env python3
"""Build a group structure proposal as one self-contained HTML page.

    python3 build_group_page.py --template > group.json            # the JSON to fill
    python3 build_group_page.py --sample > sample.json             # an invented group, filled
    python3 build_group_page.py --data group.json --out corporate-group-proposal.html
    python3 build_group_page.py --selftest                         # checks, no browser needed
    python3 build_group_page.py --selftest --render                # plus a render, where Playwright is installed

The page proposes or revises the structure of a group for the people who must agree to it: a status
block and the counsel notice, then up to thirteen sections, each optional, then Next, what counsel must
confirm and the closing line. The script draws four kinds of chart as inline SVG from the data: the
structure today and the structure proposed (boxes by level, ownership lines with percentages, what has
no owner or stays outside shown apart), the money flow as numbered steps, and one operation before and
after, side by side. Every chart is drawn twice, wide and narrow: the page shows the one that fits the
screen, and prints the wide one.

Rules the script enforces: an amount with no "source" is printed with the word for illustrative; an
open decision needs who decides and by when; text with an em or en dash is refused; every text is
escaped. The page holds no script, no link and nothing loaded from elsewhere, so it opens offline and
prints to PDF from any browser. The same data gives the same file, byte for byte. An existing file is
replaced only with --force.

Standard library only. Nothing here is a rule of law: the page says what is proposed, and its notice
says who must verify it.
"""

import argparse
import html
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from xml.etree import ElementTree

VERSION = "1.0.0"
NAME = "build_group_page.py"

WIDE, NARROW = 760, 340          # widths of the two drawings, in CSS pixels
MAX_PER_LEVEL = 7                # boxes side by side on one level of the wide chart
MAX_LEVELS = 5
WORDS_TEN_MINUTES = 2400         # a page read in ten minutes
ACCENT = "#1155CC"
KINDS = ("control", "minority", "contract")
STATUSES = ("existing", "new", "changed", "later", "closes")
STEP_STATUSES = ("planned", "in progress", "done", "dropped")
DECISION_STATUSES = ("open", "decided")


class PageError(Exception):
    """A problem with the arguments or the data file, reported without a traceback."""


# --------------------------------------------------------------------------------------------------
# Words on the page. Every one can be replaced through "labels", to write the page in another language.
# --------------------------------------------------------------------------------------------------

LABELS = {
    "notice": "Working document, not binding. Every legal, tax and contractual choice described here is a "
              "proposal to verify with a lawyer and a tax adviser before any act. Whether a tax ruling is "
              "asked before the first step is a question for the tax adviser, put before anything is done. "
              "Figures marked illustrative show the mechanism and fix no amount.",
    "closing": "Prepared for review by counsel. Not legal or tax advice.",
    "subject": "Subject", "state": "Status", "revision": "Revision", "date": "Date",
    "prepared_by": "Prepared by", "for": "For", "validation": "Validation",
    "h_current": "Where we start", "h_cost": "What the current structure costs",
    "h_target": "The proposed structure", "h_companies": "What each company does",
    "h_roles": "Roles and responsibilities", "h_money_flow": "How the money moves",
    "h_pay": "Pay in layers", "h_before_after": "The same operation, before and after",
    "h_protections": "The protections", "h_brand": "Name and brand", "h_unchanged": "What stays as it is",
    "h_sequence": "The sequence", "h_decisions": "Decisions still open", "h_next": "Next",
    "h_confirm": "What counsel must confirm", "h_sources": "Where the figures come from",
    "chart_current": "The structure today", "chart_target": "The structure proposed",
    "chart_flow": "The money flow, step by step", "chart_before_after": "One operation, today and with the group",
    "unowned": "No owner today", "outside": "Stays outside the group",
    "held_by": "Held by", "top": "top of the group",
    "kind_control": "ownership", "kind_minority": "minority holding", "kind_contract": "contract, no shares",
    "status_new": "new", "status_changed": "changed", "status_later": "later", "status_closes": "closes",
    "read_from": "Ownership as read from", "not_read": "Ownership not yet checked against the share "
    "register and the official register.", "proposed": "Proposed. To verify with counsel and the tax adviser.",
    "illustrative": "illustrative", "source": "source", "unchanged": "Unchanged",
    "from_to": "{0} to {1}", "cannot_undo": "Cannot be undone.", "not_set": "not set",
    "c_entity": "Company", "c_held": "Held by", "c_does": "What it does", "c_purpose": "Purpose",
    "c_income": "Income", "c_area": "Area", "c_today": "Today", "c_with": "With the group",
    "c_who": "Who", "c_role": "Role", "c_responsible": "Responsible for", "c_not": "Not in scope",
    "c_layer": "Layer", "c_paid_for": "Paid for", "c_how_set": "How it is set", "c_item": "Item",
    "c_protection": "Protection", "c_proposal": "What is proposed", "c_document": "Written in",
    "c_verify": "To verify", "c_owner": "Owner", "c_what": "What", "c_detail": "Detail",
    "c_phase": "Phase", "c_starts": "Starts when", "c_ends": "Ends when", "c_step": "Step",
    "c_act": "Act and filing", "c_due": "Due", "c_depends": "After", "c_status": "Status",
    "c_decision": "Decision", "c_options": "Options", "c_decides": "Who decides", "c_by": "By",
    "c_file": "Read from", "c_date": "Date",
}

# --------------------------------------------------------------------------------------------------
# The shape of the data. "text!" is required text, "text" optional, a tuple a list of allowed words.
# --------------------------------------------------------------------------------------------------

NOTES = "notes"
STRUCTURE = {
    "intro": "text", "source": "text",
    "owners": [{"id": "text!", "name": "text!", "note": "text"}],
    "entities": [{"id": "text!", "name": "text!", "form": "text", "seat": "text", "role": "text",
                  "status": STATUSES, "does": "text", "income": "text"}],
    "holdings": [{"owner": "text!", "entity": "text!", "pct": "num", "kind": KINDS, "label": "text"}],
    "unowned": [{"name": "text!", "note": "text"}],
    "outside": [{"name": "text!", "note": "text"}],
    "notes": NOTES,
}
SPEC = {
    "title": "text!", "subject": "text!", "language": "text", "accent": "text",
    "status": {"state": "text!", "revision": "text", "date": "text", "prepared_by": "text", "for": "text",
               "validation": "text"},
    "labels": "labels",
    "current": STRUCTURE,
    "cost": {"intro": "text", "rows": [{"area": "text!", "today": "text", "with_group": "text"}],
             "notes": NOTES},
    "target": STRUCTURE,
    "companies": {"intro": "text", "rows": [{"entity": "text!", "purpose": "text", "income": "text",
                                             "held": "text"}], "notes": NOTES},
    "roles": {"intro": "text", "rows": [{"who": "text!", "role": "text", "responsible_for": "text",
                                         "not_in_scope": "text"}], "notes": NOTES},
    "money_flow": {"intro": "text", "steps": [{"title": "text!", "text": "text", "from": "text",
                                               "to": "text", "amount": "text", "source": "text"}],
                   "notes": NOTES},
    "pay": {"intro": "text", "rows": [{"layer": "text!", "paid_for": "text", "how_set": "text"}],
            "notes": NOTES},
    "before_after": {"intro": "text", "rows": [{"item": "text!", "today": "text", "with_group": "text",
                                                "unchanged": "text", "amount": "text", "source": "text"}],
                     "notes": NOTES},
    "protections": {"intro": "text", "rows": [{"protection": "text!", "proposal": "text",
                                               "document": "text", "verify": "text"}], "notes": NOTES},
    "brand": {"intro": "text", "rows": [{"item": "text!", "proposal": "text", "owner": "text"}],
              "notes": NOTES},
    "unchanged": {"intro": "text", "rows": [{"what": "text!", "detail": "text"}], "notes": NOTES},
    "sequence": {"intro": "text",
                 "phases": [{"name": "text!", "entry": "text", "exit": "text",
                             "steps": [{"what": "text!", "act": "text", "filing": "text", "owner": "text",
                                        "due": "text", "depends_on": "text", "status": STEP_STATUSES,
                                        "irreversible": "bool"}]}],
                 "notes": NOTES},
    "decisions": {"intro": "text", "rows": [{"decision": "text!", "options": "text", "who": "text!",
                                             "by": "text!", "status": DECISION_STATUSES}], "notes": NOTES},
    "next": [{"what": "text!", "owner": "text!", "date": "text!"}],
    "counsel_must_confirm": "texts",
    "sources": [{"what": "text!", "file": "text!", "date": "text"}],
}
SECTIONS = ("current", "cost", "target", "companies", "roles", "money_flow", "pay", "before_after",
            "protections", "brand", "unchanged", "sequence", "decisions")


def _text(value, where, required=False):
    if value is None or value == "":
        if required:
            raise PageError(f"{where} cannot be empty")
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise PageError(f"{where} must be text, got {value!r}")
    text = " ".join(str(value).split())
    if "\u2014" in text or "\u2013" in text:
        raise PageError(f"{where} holds an em or en dash: write a comma, a colon or two sentences")
    if required and not text:
        raise PageError(f"{where} cannot be empty")
    return text


def _check(value, spec, where):
    """Return the value cleaned against its spec. Unknown keys are refused: nothing is dropped in silence."""
    if isinstance(spec, str):
        if spec in ("text", "text!"):
            return _text(value, where, spec.endswith("!"))
        if spec == "num":
            if value in (None, ""):
                return None
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
                raise PageError(f"{where} is a percentage between 0 and 100, got {value!r}")
            return value
        if spec == "bool":
            if value in (None, ""):
                return False
            if not isinstance(value, bool):
                raise PageError(f"{where} is true or false, got {value!r}")
            return value
        if spec == "texts":
            if not isinstance(value or [], list):
                raise PageError(f"{where} is a list of lines")
            return [t for t in (_text(v, f"{where}, line {i}") for i, v in enumerate(value or [], 1)) if t]
        if spec == "notes":
            if not isinstance(value or [], list):
                raise PageError(f"{where} is a list of notes")
            out = []
            for i, note in enumerate(value or [], 1):
                if isinstance(note, dict):
                    note = _check(note, {"lead": "text", "text": "text!"}, f"{where}, note {i}")
                    out.append((note["lead"], note["text"]))
                elif _text(note, f"{where}, note {i}"):
                    out.append(("", _text(note, f"{where}, note {i}")))
            return out
        if spec == "labels":
            if not isinstance(value or {}, dict):
                raise PageError(f"{where} is an object of label to text")
            out = dict(LABELS)
            for key, text in (value or {}).items():
                if key not in LABELS:
                    raise PageError(f"{where}: unknown label {key!r}. See --template for the list")
                if _text(text, f"{where}.{key}"):
                    out[key] = _text(text, f"{where}.{key}")
            return out
        raise AssertionError(spec)
    if isinstance(spec, tuple):
        if value in (None, ""):
            return spec[0]
        if value not in spec:
            raise PageError(f"{where} is one of: {', '.join(spec)}; got {value!r}")
        return value
    if isinstance(spec, list):
        if not isinstance(value or [], list):
            raise PageError(f"{where} is a list")
        return [_check(v, spec[0], f"{where}, row {i}") for i, v in enumerate(value or [], 1)]
    if not isinstance(value or {}, dict):
        raise PageError(f"{where} is an object")
    value = value or {}
    for key in value:
        if key not in spec:
            raise PageError(f"{where}: unknown key {key!r}. Known: {', '.join(spec)}")
    return {key: _check(value.get(key), sub, f"{where}.{key}" if where else key) for key, sub in spec.items()}


def resolve(data):
    """Check the data and return it complete: every key present, every default filled."""
    if not isinstance(data, dict):
        raise PageError("the data file is a JSON object")
    doc = _check(data, SPEC, "")
    doc["present"] = [s for s in SECTIONS if isinstance(data.get(s), dict) and data.get(s)]
    accent = doc["accent"] or ACCENT
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", accent):
        raise PageError(f"accent is a colour written #RRGGBB, got {accent!r}")
    doc["accent"] = accent.upper()
    lang = doc["language"] or "en"
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", lang):
        raise PageError(f"language is a language tag such as en or it, got {lang!r}")
    doc["language"] = lang
    for key in ("current", "target"):
        if key in doc["present"]:
            _check_structure(doc[key], key)
    for i, row in enumerate(doc["before_after"]["rows"], 1):
        if not row["unchanged"] and not (row["today"] or row["with_group"]):
            raise PageError(f"before_after, row {i}: give today and with_group, or unchanged")
    if len(doc["next"]) > 5:
        raise PageError("next holds five lines at most")
    if len(doc["counsel_must_confirm"]) > 7:
        raise PageError("counsel_must_confirm holds seven lines at most")
    return doc


def _check_structure(struct, where):
    ids = {}
    for kind in ("owners", "entities"):
        for i, node in enumerate(struct[kind], 1):
            if node["id"] in ids:
                raise PageError(f"{where}.{kind}, row {i}: the id {node['id']!r} is used twice")
            ids[node["id"]] = kind
    if not struct["entities"]:
        raise PageError(f"{where}.entities cannot be empty")
    seen = set()
    for i, h in enumerate(struct["holdings"], 1):
        at = f"{where}.holdings, row {i}"
        if h["owner"] not in ids:
            raise PageError(f"{at}: unknown owner id {h['owner']!r}")
        if ids.get(h["entity"]) != "entities":
            raise PageError(f"{at}: entity must be the id of an entity, got {h['entity']!r}")
        if (h["owner"], h["entity"]) in seen or h["owner"] == h["entity"]:
            raise PageError(f"{at}: the same holding twice, or an entity holding itself")
        seen.add((h["owner"], h["entity"]))
    levels(struct, where)


def levels(struct, where="structure"):
    """The level of every box: holders above what they hold. A holder with no holder sits just above."""
    ids = [n["id"] for n in struct["owners"] + struct["entities"]]
    up = {i: [] for i in ids}
    down = {i: [] for i in ids}
    for h in struct["holdings"]:
        up[h["entity"]].append(h["owner"])
        down[h["owner"]].append(h["entity"])
    level, state = {}, {}

    def depth(i):
        if state.get(i) == 1:
            raise PageError(f"{where}: the holdings form a circle through {i!r}")
        if i not in level:
            state[i] = 1
            level[i] = 1 + max((depth(p) for p in up[i]), default=-1)
            state[i] = 2
        return level[i]

    for i in ids:
        depth(i)
    for i in ids:
        if not up[i] and down[i]:
            level[i] = min(level[c] for c in down[i]) - 1
    count = max(level.values()) + 1
    if count > MAX_LEVELS:
        raise PageError(f"{where}: {count} levels, the chart holds {MAX_LEVELS}. Draw the lower part apart")
    rows = [[i for i in ids if level[i] == k] for k in range(count)]
    widest = max(len(r) for r in rows)
    if widest > MAX_PER_LEVEL:
        raise PageError(f"{where}: {widest} boxes on one level, the chart holds {MAX_PER_LEVEL}. "
                        "Group the like ones in one box, for example the project companies")
    return level, rows, up, down


# --------------------------------------------------------------------------------------------------
# Text: width estimated from the Arial metrics, so a line is wrapped without a browser
# --------------------------------------------------------------------------------------------------

_AFM = {" ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191, "(": 333, ")": 333,
        "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278, ":": 278, ";": 278, "<": 584, "=": 584,
        ">": 584, "?": 556, "@": 1015, "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 333,
        "{": 334, "|": 260, "}": 334, "~": 584}
_AFM.update({c: 556 for c in "0123456789abdeghnopqu"})
_AFM.update({c: 500 for c in "cksvxyzJ"})
_AFM.update({c: 222 for c in "ijl"})
_AFM.update({c: 278 for c in "ftI"})
_AFM.update({c: 667 for c in "ABEKPSVXY"})
_AFM.update({c: 722 for c in "CDHNRUw"})
_AFM.update({c: 611 for c in "FTZ"})
_AFM.update({c: 778 for c in "GOQ"})
_AFM.update({"r": 333, "m": 833, "M": 833, "W": 944, "L": 556})


def text_width(text, size, bold=False):
    total = 0
    for ch in text:
        base = unicodedata.normalize("NFD", ch)[0]
        total += _AFM.get(base) or (1000 if ord(ch) >= 0x2E80 else 600)
    return total * size / 1000 * (1.08 if bold else 1.0) * 1.03


def wrap(text, width, size, bold=False):
    """Break text into lines no wider than `width`. A word longer than a line is cut."""
    lines, current = [], ""
    for word in text.split():
        while text_width(word, size, bold) > width and len(word) > 1:
            cut = len(word) - 1
            while cut > 1 and text_width(word[:cut], size, bold) > width:
                cut -= 1
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:cut])
            word = word[cut:]
        trial = f"{current} {word}" if current else word
        if text_width(trial, size, bold) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def esc(value):
    return html.escape(str(value), quote=True)


def num(value):
    """A coordinate as short text, always the same for the same value."""
    return f"{value:.1f}".rstrip("0").rstrip(".")


def pct(value):
    return "" if value is None else f"{value:g}%"


# Styles of the lines of text in a drawing: class, size, bold, line height.
T_NAME, T_SUB, T_ROLE, T_STATUS = ("t-name", 13, True, 17), ("t-sub", 12, False, 15), \
    ("t-role", 12, False, 15), ("t-status", 12, True, 15)
T_HEAD, T_BODY, T_PCT = ("t-head", 13, True, 17), ("t-body", 12.5, False, 16.5), ("t-pct", 12, True, 15)


def block(parts, width):
    """Wrap (style, text) parts to `width`. Returns the lines as (style, text) and their height."""
    lines = []
    for style, text in parts:
        if text:
            lines += [(style, line) for line in wrap(text, width, style[1], style[2])]
    return lines, sum(style[3] for style, _ in lines)


def draw_lines(lines, x, top, anchor="start"):
    """One <text> per line, the first baseline under `top`."""
    out, y = [], top
    for style, line in lines:
        y += style[3]
        out.append(f'<text class="{style[0]}" x="{num(x)}" y="{num(y - style[3] * 0.26)}"'
                   + (f' text-anchor="{anchor}"' if anchor != "start" else "") + f">{esc(line)}</text>")
    return "".join(out)


def svg(width, height, label, body, cls):
    return (f'<svg class="{cls}" viewBox="0 0 {num(width)} {num(height)}" width="{num(width)}" '
            f'height="{num(height)}" role="img" aria-label="{esc(label)}">{body}</svg>')


# --------------------------------------------------------------------------------------------------
# The structure chart
# --------------------------------------------------------------------------------------------------

def node_parts(node, is_owner, L, holders=""):
    if is_owner:
        return [(T_NAME, node["name"]), (T_SUB, node["note"]), (T_SUB, holders)]
    status = "" if node["status"] == "existing" else L["status_" + node["status"]]
    return [(T_NAME, node["name"]), (T_SUB, ", ".join(x for x in (node["form"], node["seat"]) if x)),
            (T_ROLE, node["role"]), (T_STATUS, status), (T_SUB, holders)]


def box_class(node, is_owner):
    if is_owner:
        return "bx bx-owner"
    return {"new": "bx bx-new", "changed": "bx bx-new", "later": "bx bx-later",
            "closes": "bx bx-later"}.get(node["status"], "bx")


def _place(order, want, bw, gap, lo, hi):
    """Centres as close to `want` as the spacing allows: least squares, by merging blocks that touch."""
    step = bw + gap
    blocks = []                                  # [members, sum of (want - offset)]
    for i in order:
        blocks.append([1, want[i]])
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][0] + blocks[-2][0] * step > \
                blocks[-1][1] / blocks[-1][0]:
            n, s = blocks.pop()
            blocks[-1][1] += s - n * blocks[-1][0] * step
            blocks[-1][0] += n
    xs = []
    for n, s in blocks:
        xs += [s / n + k * step for k in range(n)]
    xs[0] = max(xs[0], lo + bw / 2)
    for k in range(1, len(xs)):
        xs[k] = max(xs[k], xs[k - 1] + step)
    xs[-1] = min(xs[-1], hi - bw / 2)
    for k in range(len(xs) - 2, -1, -1):
        xs[k] = min(xs[k], xs[k + 1] - step)
    return dict(zip(order, xs))


def aside(items, title, width, y, per_row):
    """A band of dashed boxes for what sits apart: no owner today, or outside the group."""
    if not items:
        return "", y, []
    out = [draw_lines([(T_HEAD, title)], 2, y)]
    y += T_HEAD[3] + 8
    gap = 12
    bw = (width - 4 - (per_row - 1) * gap) / per_row
    rects = []
    for start in range(0, len(items), per_row):
        row = items[start:start + per_row]
        blocks = [block([(T_NAME, it["name"]), (T_SUB, it["note"])], bw - 20) for it in row]
        h = max(b[1] for b in blocks) + 18
        for k, (lines, _) in enumerate(blocks):
            x = 2 + k * (bw + gap)
            out.append(f'<rect class="bx-aside" x="{num(x)}" y="{num(y)}" width="{num(bw)}" '
                       f'height="{num(h)}" rx="2"/>')
            out.append(draw_lines(lines, x + 10, y + 9))
            rects.append((x, y, bw, h))
        y += h + gap
    return "".join(out), y - gap + 4, rects


def structure_wide(struct, L, label):
    """Boxes by level, holders above; ownership lines run in their own lanes between two levels."""
    level, rows, up, down = levels(struct)
    nodes = {n["id"]: n for n in struct["owners"] + struct["entities"]}
    owners = {n["id"] for n in struct["owners"]}
    edges = struct["holdings"]
    skips = [h for h in edges if level[h["entity"]] - level[h["owner"]] > 1]
    lo = 2 + (8 + 10 * len(skips) if skips else 0)
    hi = WIDE - 2
    widest = max(len(r) for r in rows)
    gap = 18 if widest <= 4 else 12 if widest <= 6 else 10
    bw = min(190, int((hi - lo - (widest - 1) * gap) / widest))

    # Order and place: a few sweeps down (under the holders) and up (over what is held).
    cx = {}
    for row in rows:
        start = (lo + hi) / 2 - (len(row) * bw + (len(row) - 1) * gap) / 2 + bw / 2
        for k, i in enumerate(row):
            cx[i] = start + k * (bw + gap)
    for _ in range(6):
        for direction in (1, -1):
            for k in (range(1, len(rows)) if direction == 1 else range(len(rows) - 2, -1, -1)):
                near = up if direction == 1 else down
                want = {i: sum(cx[j] for j in near[i]) / len(near[i]) if near[i] else cx[i] for i in rows[k]}
                index = {i: n for n, i in enumerate(rows[k])}
                rows[k].sort(key=lambda i: (round(want[i], 3), index[i]))
                cx.update(_place(rows[k], want, bw, gap, lo, hi))
    # Final places: the fullest level is spread evenly and centred; the levels above sit over what they
    # hold, the levels below under their holders.
    anchor = max(range(len(rows)), key=lambda k: (len(rows[k]), -k))
    spread = min(gap * 3, (hi - lo - len(rows[anchor]) * bw) / max(len(rows[anchor]) - 1, 1))
    start = (lo + hi) / 2 - (len(rows[anchor]) * bw + (len(rows[anchor]) - 1) * spread) / 2 + bw / 2
    for k, i in enumerate(rows[anchor]):
        cx[i] = start + k * (bw + spread)
    for k in list(range(anchor - 1, -1, -1)) + list(range(anchor + 1, len(rows))):
        near = down if k < anchor else up
        want = {i: sum(cx[j] for j in near[i]) / len(near[i]) if near[i] else cx[i] for i in rows[k]}
        cx.update(_place(rows[k], want, bw, gap, lo, hi))

    # Text and height of each box. With three holders or more, they are written in the box.
    held = {i: sorted((h for h in edges if h["entity"] == i), key=lambda h: cx[h["owner"]]) for i in nodes}
    lines, height = {}, {}
    for i, node in nodes.items():
        holders = ""
        if len(held[i]) >= 3:
            holders = L["held_by"] + ": " + ", ".join(
                f"{nodes[h['owner']]['name']} {pct(h['pct'])}".strip() for h in held[i])
        lines[i], h = block(node_parts(node, i in owners, L, holders), bw - 16)
        height[i] = h + 18

    # Lanes: between two levels, one horizontal lane per holder and kind of line.
    tracks = [[] for _ in rows]                 # per gap under level k: keys in lane order
    groups = {}
    for h in edges:
        direct = level[h["entity"]] - level[h["owner"]] == 1
        key = (h["owner"], h["kind"]) if direct else (h["owner"], h["kind"], h["entity"])
        groups.setdefault(key, []).append(h)
    for key in sorted(groups, key=lambda k: (cx[k[0]], KINDS.index(k[1]), k[2:] and cx[k[2]] or 0)):
        tracks[level[key[0]]].append(key)
        if len(key) == 3:
            tracks[level[key[2]] - 1].append(key + ("in",))
    for n, h in enumerate(skips):
        h["_lane"] = 6 + 10 * n

    def entry(h):
        k = held[h["entity"]].index(h)
        return cx[h["entity"]] - bw / 2 + bw * (k + 1) / (len(held[h["entity"]]) + 1)

    def stem(owner, kind):
        kinds = sorted({k[1] for k in groups if k[0] == owner}, key=KINDS.index)
        return cx[owner] + 14 * (kinds.index(kind) - (len(kinds) - 1) / 2)

    def shape(key):
        """A lane as (lines coming from above, lines leaving below, left end, right end)."""
        members = groups[key[:3] if len(key) == 4 else key]
        if len(key) == 2:
            above, below = [stem(key[0], key[1])], [entry(h) for h in members]
        elif len(key) == 3:
            above, below = [stem(key[0], key[1])], [members[0]["_lane"]]
        else:
            above, below = [members[0]["_lane"]], [entry(members[0])]
        return above, below, min(above + below), max(above + below)

    def crossed(order):
        shapes, count = [shape(key) for key in order], 0
        for i, a in enumerate(shapes):
            for b in shapes[i + 1:]:                 # a runs above b
                count += sum(1 for x in b[0] if a[2] < x < a[3]) + sum(1 for x in a[1] if b[2] < x < b[3])
        return count

    for k, lanes in enumerate(tracks):               # the order of the lanes that crosses least
        if 1 < len(lanes) <= 7:
            tracks[k] = list(min(itertools.permutations(lanes), key=crossed))
    top, y = {}, 2.0
    lane_y = {}
    for k, row in enumerate(rows):                  # companies of a level share a height; a person or an
        row_h = max(height[i] for i in row)         # outside holder keeps its own and sits on the same base
        for i in row:
            height[i] = max(height[j] for j in row if (j in owners) == (i in owners))
            top[i] = y + row_h - height[i]
        y += row_h
        if k < len(rows) - 1:
            for n, key in enumerate(tracks[k]):
                lane_y[key] = y + 14 + 10 * n
            y += 14 + 10 * max(len(tracks[k]), 1) + 26
    out, rects, labels, paths = [], [], [], []
    for key, members in groups.items():
        owner, kind = key[0], key[1]
        sx, sy = stem(owner, kind), top[owner] + height[owner]
        for h in members:
            ex, ey = entry(h), top[h["entity"]]
            if len(key) == 2:
                pts = [(sx, sy), (sx, lane_y[key]), (ex, lane_y[key]), (ex, ey)]
            else:
                pts = [(sx, sy), (sx, lane_y[key]), (h["_lane"], lane_y[key]),
                       (h["_lane"], lane_y[key + ("in",)]), (ex, lane_y[key + ("in",)]), (ex, ey)]
            paths.append((h, pts))
            d = "M" + " L".join(f"{num(px)} {num(py)}" for px, py in pts)
            out.append(f'<path class="ln ln-{kind}" d="{d}"/>')
            text = pct(h["pct"]) or h["label"]
            if text and len(held[h["entity"]]) <= 2:
                left = len(held[h["entity"]]) == 2 and held[h["entity"]].index(h) == 0
                w = text_width(text, T_PCT[1], True)
                lx = ex - 5 - w if left else ex + 5
                labels.append((lx, ey - 20, w, 15))
                out.append(f'<text class="t-pct" x="{num(ex - 5 if left else ex + 5)}" y="{num(ey - 8)}"'
                           + (' text-anchor="end"' if left else "") + f">{esc(text)}</text>")
    for h in skips:
        del h["_lane"]
    for i, node in nodes.items():
        x = cx[i] - bw / 2
        rects.append((x, top[i], bw, height[i]))
        out.append(f'<rect class="{box_class(node, i in owners)}" x="{num(x)}" y="{num(top[i])}" '
                   f'width="{num(bw)}" height="{num(height[i])}" rx="{12 if i in owners else 2}"/>')
        used = sum(style[3] for style, _ in lines[i])
        out.append(draw_lines(lines[i], cx[i], top[i] + (height[i] - used) / 2, "middle"))
    y += 2
    asides = []
    for key in ("unowned", "outside"):
        if struct[key]:
            part, y, more = aside(struct[key], L[key], WIDE, y + 22, min(4, max(2, len(struct[key]))))
            out.append(part)
            asides += more
    geometry = dict(width=WIDE, height=y + 2, boxes=rects, labels=labels, paths=paths, asides=asides,
                    ids=list(nodes))
    return svg(WIDE, y + 2, label, "".join(out), "wide"), geometry


def structure_narrow(struct, L, label):
    """One box per row, indented under its main holder; every holder is written in the box."""
    level, rows, up, down = levels(struct)
    nodes = {n["id"]: n for n in struct["owners"] + struct["entities"]}
    owners = {n["id"] for n in struct["owners"]}
    held = {i: [h for h in struct["holdings"] if h["entity"] == i] for i in nodes}
    main = {}
    for i in nodes:
        if held[i]:
            main[i] = max(held[i], key=lambda h: (h["pct"] or 0, -list(nodes).index(h["owner"])))["owner"]
    order, depth = [], {}

    def walk(i, d):
        order.append(i)
        depth[i] = d
        for j in nodes:
            if main.get(j) == i:
                walk(j, d + 1)

    for i in nodes:
        if i not in main:
            walk(i, 0)
    out, rects, y = [], [], 2.0
    box = {}
    for i in order:
        node = nodes[i]
        x = 2 + 16 * depth[i]
        w = NARROW - 2 - x
        holders = ""
        if held[i]:
            parts = []
            for h in held[i]:
                kind = "" if h["kind"] == "control" else f" ({L['kind_' + h['kind']]})"
                parts.append(" ".join(t for t in (nodes[h["owner"]]["name"], pct(h["pct"]) or h["label"]) if t)
                             + kind)
            holders = L["held_by"] + ": " + ", ".join(parts)
        lines, h = block(node_parts(node, i in owners, L, holders), w - 20)
        box[i] = (x, y, w, h + 16)
        rects.append(box[i])
        if i in main:
            px, py, _, ph = box[main[i]]
            d = f"M{num(px + 8)} {num(py + ph)} L{num(px + 8)} {num(y + 18)} L{num(x)} {num(y + 18)}"
            out.append(f'<path class="ln" d="{d}"/>')
        out.append(f'<rect class="{box_class(node, i in owners)}" x="{num(x)}" y="{num(y)}" width="{num(w)}" '
                   f'height="{num(h + 16)}" rx="{12 if i in owners else 2}"/>')
        out.append(draw_lines(lines, x + 10, y + 8))
        y += h + 16 + 10
    y -= 6
    asides = []
    for key in ("unowned", "outside"):
        if struct[key]:
            part, y, more = aside(struct[key], L[key], NARROW, y + 18, 1)
            out.append(part)
            asides += more
    geometry = dict(width=NARROW, height=y + 2, boxes=rects, labels=[], paths=[], asides=asides,
                    ids=order)
    return svg(NARROW, y + 2, label, "".join(out), "narrow"), geometry


def legend(struct, L):
    """The kinds of line and of box the chart uses, said in words under it."""
    parts = []
    used = {h["kind"] for h in struct["holdings"]}
    for kind in KINDS:
        if kind in used and len(used) > 1:
            parts.append(f'<span class="key"><svg class="swatch" viewBox="0 0 30 8" width="30" height="8" '
                         f'aria-hidden="true"><path class="ln ln-{kind}" d="M0 4 L30 4"/></svg>'
                         f'{esc(L["kind_" + kind])}</span>')
    for word, cls in (("new", "bx bx-new"), ("later", "bx bx-later")):
        match = ("new", "changed") if word == "new" else ("later", "closes")
        found = sorted({e["status"] for e in struct["entities"] if e["status"] in match}, key=STATUSES.index)
        if found:
            parts.append(f'<span class="key"><svg class="swatch" viewBox="0 0 30 14" width="30" height="14" '
                         f'aria-hidden="true"><rect class="{cls}" x="1.5" y="1.5" width="27" height="11" '
                         f'rx="2"/></svg>{esc(", ".join(L["status_" + s] for s in found))}</span>')
    return "".join(parts)


# --------------------------------------------------------------------------------------------------
# The money flow and the operation before and after
# --------------------------------------------------------------------------------------------------

def amount_text(row, L):
    """An amount with its source, or marked illustrative: a figure never stands alone."""
    if not row.get("amount"):
        return ""
    mark = f"{L['source']}: {row['source']}" if row.get("source") else L["illustrative"]
    return f"{row['amount']} ({mark})"


def flow(steps, L, width, cls):
    out, y, centres = [], 4.0, []
    x = 42
    for n, step in enumerate(steps, 1):
        way = L["from_to"].format(step["from"], step["to"]) if step["from"] and step["to"] else \
            step["from"] or step["to"]
        meta = " · ".join(t for t in (way, amount_text(step, L)) if t)
        lines, h = block([(T_HEAD, step["title"]), (T_SUB, meta), (T_BODY, step["text"])], width - x - 4)
        centres.append(y + 13)
        out.append(f'<circle class="st-n" cx="15" cy="{num(y + 13)}" r="12"/>')
        out.append(f'<text class="t-n" x="15" y="{num(y + 17.5)}" text-anchor="middle">{n}</text>')
        out.append(draw_lines(lines, x, y + 3))
        y += max(h + 6, 30) + 14
    for a, b in zip(centres, centres[1:]):
        out.insert(0, f'<path class="ln ln-flow" d="M15 {num(a + 12)} L15 {num(b - 12)}"/>')
    return svg(width, y - 10, L["chart_flow"], "".join(out), cls), len(steps)


def before_after(rows, L, width, cls):
    wide = width >= 600
    left = 168 if wide else 0
    col = (width - left - 4 - 16) / 2
    xa, xb = left + 2, left + 2 + col + 16
    out, y = [], 2.0
    out.append(draw_lines([(T_HEAD, L["c_today"])], xa + 8, y))
    out.append(draw_lines([(("t-head t-accent", 13, True, 17), L["c_with"])], xb + 8, y))
    y += 17 + 7
    head = y
    out.append(f'<path class="ln" d="M2 {num(y)} L{num(width - 2)} {num(y)}"/>')
    for row in rows:
        y += 9
        item, ih = block([(T_NAME, row["item"])], (left - 14) if wide else width - 20)
        if not wide:
            out.append(draw_lines(item, 10, y))
            y += ih + 4
            ih = 0
        note = amount_text(row, L)
        if row["unchanged"]:
            text = f"{L['unchanged']}. {row['unchanged']}"
            a, ah = block([(T_BODY, text), (T_SUB, note)], 2 * col + 16 - 16)
            b, bh = [], 0
        else:
            a, ah = block([(T_BODY, row["today"])], col - 16)
            b, bh = block([(T_BODY, row["with_group"]), (T_SUB, note)], col - 16)
        if wide:
            out.append(draw_lines(item, 10, y))
        out.append(draw_lines(a, xa + 8, y))
        out.append(draw_lines(b, xb + 8, y))
        h = max(ih, ah, bh)
        if not row["unchanged"]:
            out.append(f'<path class="ln ln-rule" d="M{num(xb - 8)} {num(y - 3)} L{num(xb - 8)} {num(y + h + 3)}"/>')
        y += h + 9
        out.append(f'<path class="ln ln-rule" d="M2 {num(y)} L{num(width - 2)} {num(y)}"/>')
    return svg(width, y + 2, L["chart_before_after"], "".join(out), cls), head


# --------------------------------------------------------------------------------------------------
# The page
# --------------------------------------------------------------------------------------------------

def mix(colour, other, share):
    a = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * share):02X}" for x, y in zip(a, b))


def css(accent):
    light = f"--ink:#111827;--soft:#374151;--rule:#C5CCD6;--paper:#FFFFFF;--accent:{accent}"
    dark = f"--ink:#E8EAED;--soft:#C4C9D1;--rule:#4B5563;--paper:#14171C;--accent:{mix(accent, '#FFFFFF', 0.5)}"
    return (
        ":root{" + light + "}"
        "@media (prefers-color-scheme:dark){:root{" + dark + "}}"
        "*{box-sizing:border-box}"
        "html{-webkit-text-size-adjust:100%}"
        "body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 Arial,Helvetica,sans-serif}"
        "main{max-width:800px;margin:0 auto;padding:28px 20px 56px}"
        "h1{font-size:26px;line-height:1.2;margin:0 0 14px}"
        "h2{font-size:18px;line-height:1.3;margin:0 0 8px}"
        "section{margin:36px 0 0}"
        "p{margin:0 0 10px}"
        "ol,ul{margin:0 0 10px;padding-left:22px}"
        "li{margin:0 0 4px}"
        ".notice{border:1px solid var(--ink);padding:10px 12px;margin:14px 0 0}"
        ".notice p{margin:0}"
        "table{width:100%;border-collapse:collapse;margin:6px 0 12px;font-size:14px;table-layout:fixed}"
        "th,td{text-align:left;vertical-align:top;padding:6px 10px 6px 0;border-bottom:1px solid var(--rule);"
        "overflow-wrap:break-word}"
        "thead th{border-bottom:1px solid var(--ink)}"
        "table.meta{width:auto;table-layout:auto;margin:0}"
        "table.meta th{padding-right:18px;white-space:nowrap}"
        "figure{margin:10px 0 12px}"
        "figcaption{font-size:13px;color:var(--soft);margin-top:8px}"
        "svg{display:block;max-width:100%;height:auto}"
        "svg.narrow{display:none}"
        ".key{display:inline-block;margin:0 16px 2px 0;white-space:nowrap}"
        ".basis{display:block}"
        "svg.swatch{display:inline-block;vertical-align:middle;margin-right:6px}"
        "svg text{font-family:Arial,Helvetica,sans-serif;fill:var(--ink)}"
        ".t-name,.t-head{font-size:13px;font-weight:700}"
        ".t-sub{font-size:12px;fill:var(--soft)}"
        ".t-role{font-size:12px}"
        ".t-body{font-size:12.5px}"
        ".t-status,.t-pct{font-size:12px;font-weight:700}"
        "svg text.t-status,svg text.t-accent{fill:var(--accent)}"
        "svg text.t-n{font-size:13px;font-weight:700;fill:var(--paper)}"
        ".bx{fill:var(--paper);stroke:var(--ink);stroke-width:1.2}"
        ".bx-new{stroke:var(--accent);stroke-width:2.4}"
        ".bx-later{stroke-dasharray:6 4}"
        ".bx-aside{fill:none;stroke:var(--soft);stroke-width:1.1;stroke-dasharray:4 3}"
        ".ln{fill:none;stroke:var(--ink);stroke-width:1.3}"
        ".ln-minority{stroke-dasharray:8 4}"
        ".ln-contract{stroke-dasharray:2 4}"
        ".ln-rule,.ln-flow{stroke:var(--rule);stroke-width:1}"
        ".st-n{fill:var(--accent)}"
        ".closing{margin-top:28px;font-weight:700}"
        "@media (max-width:640px){"
        "main{padding:20px 16px 40px}h1{font-size:22px}"
        "svg.wide{display:none}svg.narrow{display:block;width:100%}"
        "table.rows,table.rows tbody,table.rows tr,table.rows td{display:block;width:auto}"
        "table.rows thead{position:absolute;left:-9999px;top:-9999px}"
        "table.rows tr{border-bottom:1px solid var(--ink);padding:8px 0}"
        "table.rows td{border:0;padding:2px 0}"
        "table.rows td:first-child{font-weight:700}"
        "table.rows td:empty{display:none}"
        "table.rows td:not(:first-child)::before{content:attr(data-label) \": \";font-weight:700}"
        "}"
        "@media print{"
        ":root{" + light + "}"
        "body{font-size:10.5pt}main{max-width:none;padding:0}"
        "h1{font-size:18pt}h2{font-size:13pt}table{font-size:9.5pt}figcaption{font-size:9pt}"
        "section{margin-top:22pt}"
        "svg.wide{display:block!important}svg.narrow{display:none!important}"
        "h2{break-after:avoid}figure,table,tr,.notice,li,.keep{break-inside:avoid}p{orphans:2;widows:2}"
        "}"
        "@page{size:A4;margin:16mm 14mm}"
    )


def table(headers, rows, widths, cls="rows"):
    """A table with its column widths set. On a narrow screen each row becomes a labelled block."""
    cols = "".join(f'<col style="width:{w}%">' for w in widths)
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = ""
    for row in rows:
        body += "<tr>" + "".join(f'<td data-label="{esc(h)}">{esc(v)}</td>' for h, v in zip(headers, row)) \
            + "</tr>"
    return (f'<table class="{cls}"><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table>")


def notes(items):
    out = ""
    for lead, text in items:
        out += "<p>" + (f"<strong>{esc(lead)}</strong> " if lead else "") + esc(text) + "</p>"
    return out


def section(key, L, blocks, intro="", keep=True):
    """A section. In print the heading stays with its first block; a short section stays whole."""
    blocks = [b for b in blocks if b] or [""]
    return (f'<section id="{key.replace("_", "-")}"' + (' class="keep"' if keep else "") + ">"
            f'<div class="keep"><h2>{esc(L["h_" + key])}</h2>' + (f"<p>{esc(intro)}</p>" if intro else "")
            + blocks[0] + "</div>" + "".join(blocks[1:]) + "</section>")


def figure(drawings, caption=""):
    return "<figure>" + "".join(drawings) + (f"<figcaption>{caption}</figcaption>" if caption else "") \
        + "</figure>"


def held_text(struct, entity, L):
    names = {n["id"]: n["name"] for n in struct["owners"] + struct["entities"]}
    parts = [" ".join(t for t in (names[h["owner"]], pct(h["pct"]) or h["label"]) if t)
             for h in struct["holdings"] if h["entity"] == entity]
    return ", ".join(parts) or L["top"]


def structure_section(doc, key, L, info):
    struct = doc[key]
    wide, geometry = structure_wide(struct, L, L["chart_" + key])
    narrow, small = structure_narrow(struct, L, L["chart_" + key])
    info["geometry"][key] = (geometry, small)
    info["crossings"][key] = crossings(geometry["paths"])
    if key == "current":
        basis = f"{L['read_from']}: {struct['source']}." if struct["source"] else L["not_read"]
    else:
        basis = L["proposed"]
    caption = legend(struct, L) + f'<span class="basis">{esc(basis)}</span>'
    blocks = [figure([wide, narrow], caption)]
    rows = [(e["name"], held_text(struct, e["id"], L), e["does"]) for e in struct["entities"] if e["does"]]
    if rows and key == "current":
        blocks.append(table((L["c_entity"], L["c_held"], L["c_does"]), rows, (24, 26, 50)))
    return section(key, L, blocks + [notes(struct["notes"])], struct["intro"], keep=False)


def build(data):
    """Return (page, info). `info` holds what the checks and the report read."""
    doc = resolve(data)
    L = doc["labels"]
    info = dict(geometry={}, crossings={}, charts=0, illustrative=0, sections=list(doc["present"]), words=0)
    parts = []

    def rows_section(key, headers, fields, widths, rows=None):
        sec = doc[key]
        rows = sec["rows"] if rows is None else rows
        body = table([L[h] for h in headers], [[r[f] for f in fields] for r in rows], widths) if rows else ""
        return section(key, L, [body, notes(sec["notes"])], sec["intro"])

    for key in doc["present"]:
        sec = doc[key]
        if key in ("current", "target"):
            parts.append(structure_section(doc, key, L, info))
            info["charts"] += 1
        elif key == "cost":
            parts.append(rows_section(key, ("c_area", "c_today", "c_with"), ("area", "today", "with_group"),
                                      (20, 40, 40)))
        elif key == "companies":
            rows = sec["rows"]
            if not rows and "target" in doc["present"]:
                rows = [dict(entity=e["name"], purpose=e["does"] or e["role"], income=e["income"],
                             held=held_text(doc["target"], e["id"], L)) for e in doc["target"]["entities"]]
            parts.append(rows_section(key, ("c_entity", "c_purpose", "c_income", "c_held"),
                                      ("entity", "purpose", "income", "held"), (19, 39, 20, 22), rows))
        elif key == "roles":
            parts.append(rows_section(key, ("c_who", "c_role", "c_responsible", "c_not"),
                                      ("who", "role", "responsible_for", "not_in_scope"), (16, 20, 40, 24)))
        elif key == "money_flow":
            drawings = [flow(sec["steps"], L, w, c)[0] for w, c in ((WIDE, "wide"), (NARROW, "narrow"))]
            body = figure(drawings) if sec["steps"] else ""
            info["charts"] += bool(sec["steps"])
            info["illustrative"] += sum(1 for s in sec["steps"] if s["amount"] and not s["source"])
            parts.append(section(key, L, [body, notes(sec["notes"])], sec["intro"], keep=False))
        elif key == "pay":
            parts.append(rows_section(key, ("c_layer", "c_paid_for", "c_how_set"),
                                      ("layer", "paid_for", "how_set"), (20, 34, 46)))
        elif key == "before_after":
            drawings = [before_after(sec["rows"], L, w, c)[0] for w, c in ((WIDE, "wide"), (NARROW, "narrow"))]
            body = figure(drawings) if sec["rows"] else ""
            info["charts"] += bool(sec["rows"])
            info["illustrative"] += sum(1 for r in sec["rows"] if r["amount"] and not r["source"])
            parts.append(section(key, L, [body, notes(sec["notes"])], sec["intro"], keep=False))
        elif key == "protections":
            parts.append(rows_section(key, ("c_protection", "c_proposal", "c_document", "c_verify"),
                                      ("protection", "proposal", "document", "verify"), (18, 40, 18, 24)))
        elif key == "brand":
            parts.append(rows_section(key, ("c_item", "c_proposal", "c_owner"), ("item", "proposal", "owner"),
                                      (22, 56, 22)))
        elif key == "unchanged":
            parts.append(rows_section(key, ("c_what", "c_detail"), ("what", "detail"), (28, 72)))
        elif key == "sequence":
            phases, steps = [], []
            for p, phase in enumerate(sec["phases"], 1):
                phases.append((f"{p}. {phase['name']}", phase["entry"], phase["exit"]))
                for s, step in enumerate(phase["steps"], 1):
                    what = step["what"] + (f" {L['cannot_undo']}" if step["irreversible"] else "")
                    act = ". ".join(t.rstrip(".") for t in (step["act"], step["filing"]) if t)
                    steps.append((f"{p}.{s}", what, act, step["owner"] or L["not_set"],
                                  step["due"] or L["not_set"], step["depends_on"], step["status"]))
            body = [table((L["c_phase"], L["c_starts"], L["c_ends"]), phases, (24, 38, 38)) if phases else ""]
            if steps:
                body.append(table((L["c_step"], L["c_what"], L["c_act"], L["c_owner"], L["c_due"],
                                   L["c_depends"], L["c_status"]), steps, (7, 28, 25, 12, 12, 7, 9)))
            info["steps"] = len(steps)
            info["phases"] = len(phases)
            parts.append(section(key, L, body + [notes(sec["notes"])], sec["intro"], keep=False))
        elif key == "decisions":
            parts.append(rows_section(key, ("c_decision", "c_options", "c_decides", "c_by", "c_status"),
                                      ("decision", "options", "who", "by", "status"), (28, 32, 16, 13, 11)))
    if doc["sources"]:
        parts.append(f'<section id="sources" class="keep"><h2>{esc(L["h_sources"])}</h2>'
                     + table((L["c_what"], L["c_file"], L["c_date"]),
                             [(s["what"], s["file"], s["date"]) for s in doc["sources"]], (40, 42, 18))
                     + "</section>")
    if doc["next"]:
        parts.append(f'<section id="next" class="keep"><h2>{esc(L["h_next"])}</h2>'
                     + table((L["c_what"], L["c_owner"], L["c_date"]),
                             [(n["what"], n["owner"], n["date"]) for n in doc["next"]], (60, 22, 18))
                     + "</section>")
    if doc["counsel_must_confirm"]:
        parts.append(f'<section id="confirm" class="keep"><h2>{esc(L["h_confirm"])}</h2><ol>'
                     + "".join(f"<li>{esc(t)}</li>" for t in doc["counsel_must_confirm"]) + "</ol></section>")
    status = doc["status"]
    meta = [("subject", doc["subject"])] + [(k, status[k]) for k in ("state", "revision", "date",
                                                                    "prepared_by", "for", "validation")]
    head = "".join(f"<tr><th>{esc(L[k])}</th><td>{esc(v)}</td></tr>" for k, v in meta if v)
    page = (
        f'<!DOCTYPE html>\n<html lang="{esc(doc["language"])}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        f"<title>{esc(doc['title'])}: {esc(doc['subject'])}</title>\n"
        f"<style>{css(doc['accent'])}</style>\n</head>\n<body>\n<main>\n"
        f"<h1>{esc(doc['title'])}</h1>\n"
        f'<table class="meta"><tbody>{head}</tbody></table>\n'
        f'<div class="notice"><p>{esc(L["notice"])}</p></div>\n'
        + "\n".join(parts)
        + f'\n<p class="closing">{esc(L["closing"])}</p>\n</main>\n</body>\n</html>\n')
    info["words"] = len(re.sub(r'<style>.*?</style>|<svg class="narrow".*?</svg>|<[^>]+>', " ", page,
                               flags=re.S).split())
    info["open_decisions"] = sum(1 for r in doc["decisions"]["rows"] if r["status"] == "open")
    return page, info


def make(out, data, force=False):
    if not out.lower().endswith((".html", ".htm")):
        raise PageError("--out must end in .html")
    if os.path.exists(out) and not force:
        raise PageError(f"{out} already exists: pass --force to replace it")
    page, info = build(data)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf8", newline="\n") as fh:
        fh.write(page)
    return info


def report(info):
    lines = [f"sections: {len(info['sections'])} ({', '.join(info['sections'])})",
             f"charts drawn: {info['charts']} · words: {info['words']}"
             + (f" (over {WORDS_TEN_MINUTES}: longer than a ten minute read, cut)"
                if info["words"] > WORDS_TEN_MINUTES else ""),
             f"amounts marked illustrative: {info['illustrative']} · open decisions: {info['open_decisions']}"]
    if "steps" in info:
        lines.append(f"sequence: {info['phases']} phases, {info['steps']} steps")
    for key, n in info["crossings"].items():
        boxes = len(info["geometry"][key][0]["boxes"])
        lines.append(f"chart of {key}: {boxes} boxes, ownership lines crossing: {n}"
                     + (" (look at it; group like companies in one box if it is hard to read)" if n else ""))
    return lines


def template():
    def blank(spec):
        if isinstance(spec, str):
            return {"labels": dict(LABELS), "notes": [""], "texts": [""], "num": 0, "bool": False}.get(spec, "")
        if isinstance(spec, tuple):
            return " | ".join(spec)
        if isinstance(spec, list):
            return [blank(spec[0])]
        return {k: blank(v) for k, v in spec.items()}
    return blank(SPEC)


# --------------------------------------------------------------------------------------------------
# A sample with invented names, and the checks
# --------------------------------------------------------------------------------------------------

SAMPLE = {
    "title": "Group structure proposal", "subject": "Group A",
    "status": {"state": "Draft", "revision": "02", "date": "2027-01-15", "prepared_by": "Partner 1",
               "for": "Partner 2 and Partner 3", "validation": "To validate with counsel and the tax adviser"},
    "current": {
        "intro": "Three companies that each work, and nothing above them. No company owns what the three "
                 "build together.",
        "source": "share registers of the three companies, read on 2027-01-10",
        "owners": [{"id": "p1", "name": "Partner 1"}, {"id": "p2", "name": "Partner 2"},
                   {"id": "p3", "name": "Partner 3", "note": "not active in the business"}],
        "entities": [
            {"id": "a", "name": "Company A", "form": "limited company", "seat": "City A",
             "role": "holds Partner 1's stake", "does": "Holds the stake in Company C and private assets."},
            {"id": "b", "name": "Company B", "form": "limited company", "seat": "City A",
             "role": "operations and banking", "does": "Runs part of the operations and the bank relations."},
            {"id": "c", "name": "Company C", "form": "limited company", "seat": "City B",
             "role": "joint vehicle", "does": "The vehicle both sides work through. One employee."},
        ],
        "holdings": [{"owner": "p1", "entity": "a", "pct": 100}, {"owner": "p2", "entity": "b", "pct": 70},
                     {"owner": "p3", "entity": "b", "pct": 30}, {"owner": "a", "entity": "c", "pct": 50},
                     {"owner": "b", "entity": "c", "pct": 50}],
        "unowned": [{"name": "Name and trade mark", "note": "used with clients, registered by nobody"},
                    {"name": "Track record", "note": "spread over three companies and two people"},
                    {"name": "Client materials", "note": "rebuilt for each project"},
                    {"name": "Business development", "note": "nobody's job"}],
        "notes": [{"lead": "What works stays.", "text": "Delivery, quality and bank relations are not in "
                   "question. What is missing is a company that owns the common business."}],
    },
    "cost": {
        "intro": "Six areas where the structure limits growth. None is about the quality of the work.",
        "rows": [
            {"area": "Raising money", "today": "Per project, from zero, as individuals.",
             "with_group": "As one group, with one track record and a pipeline."},
            {"area": "Diligence by a lender", "today": "No consolidated accounts, no board, no minutes.",
             "with_group": "Accounts, a board, minutes and a data room."},
            {"area": "Name and trade mark", "today": "Belong to no company.",
             "with_group": "Owned by the holding, licensed to the companies below."},
            {"area": "Hiring", "today": "Unclear which company hires, and with what prospect.",
             "with_group": "One employer per activity, roles defined."},
            {"area": "Administration", "today": "Done three times, not coordinated.",
             "with_group": "The same work in one perimeter."},
            {"area": "Continuity", "today": "Depends on two people being present every day.",
             "with_group": "A company with value that can be passed on or sold."},
        ],
    },
    "target": {
        "intro": "One holding owned in equal halves, the operating companies under it, one project company "
                 "per project.",
        "owners": [{"id": "p1", "name": "Partner 1 side", "note": "Partner 1 and family"},
                   {"id": "p2", "name": "Partner 2 side"},
                   {"id": "m", "name": "Manager M", "note": "leads Design F"},
                   {"id": "inv", "name": "Co-investors", "note": "per project"}],
        "entities": [
            {"id": "h", "name": "Holding H", "form": "company limited by shares", "seat": "City A",
             "role": "holds shares, name and trade mark", "status": "new",
             "does": "Owns the shares, the name, the trade mark and the client materials. No operations.",
             "income": "dividends, licence fee"},
            {"id": "d", "name": "Development D", "form": "company limited by shares", "seat": "City A",
             "role": "originates projects", "status": "new",
             "does": "Finds and structures projects, sets up the project companies, deals with investors.",
             "income": "share of project profit, fees"},
            {"id": "e", "name": "Delivery E", "form": "company limited by shares", "seat": "City B",
             "role": "delivers, today Company C", "status": "changed",
             "does": "Delivers each project under contract with the project company.",
             "income": "margin on delivery contracts"},
            {"id": "f", "name": "Design F", "form": "company limited by shares", "seat": "City A",
             "role": "design and permits", "status": "new",
             "does": "Designs for the group and for third parties.", "income": "design fees"},
            {"id": "g", "name": "Services G", "form": "company limited by shares", "seat": "City A",
             "role": "management for third parties", "status": "later",
             "does": "Not needed today. Ready for recurring management mandates.", "income": "management fees"},
            {"id": "s1", "name": "Project company 1", "role": "one project", "status": "new",
             "does": "Owns one project, from start to sale, then closes.", "income": "project profit"},
            {"id": "s2", "name": "Project company 2", "role": "one project", "status": "later",
             "does": "The same, for the next project.", "income": "project profit"},
        ],
        "holdings": [
            {"owner": "p1", "entity": "h", "pct": 50}, {"owner": "p2", "entity": "h", "pct": 50},
            {"owner": "h", "entity": "d", "pct": 100}, {"owner": "h", "entity": "e", "pct": 100},
            {"owner": "h", "entity": "f", "pct": 80}, {"owner": "m", "entity": "f", "pct": 20, "kind": "minority"},
            {"owner": "h", "entity": "g", "pct": 100},
            {"owner": "d", "entity": "s1", "pct": 30}, {"owner": "inv", "entity": "s1", "pct": 70,
                                                         "kind": "minority"},
            {"owner": "d", "entity": "s2", "pct": 30},
        ],
        "outside": [{"name": "Company A", "note": "stays with Partner 1, keeps its private assets"},
                    {"name": "Company B", "note": "stays with Partner 2 and Partner 3, own activity"}],
        "notes": [{"lead": "Why delivery sits inside.", "text": "Its margin is the largest and the most "
                   "predictable. Outside the group it would be a related party to every investor."}],
    },
    "companies": {"intro": "One purpose per company."},
    "roles": {
        "intro": "Shares give dividends. Roles give salary and bonus. The two are kept apart.",
        "rows": [
            {"who": "Partner 1", "role": "Business development", "responsible_for": "Growth of the group, "
             "investors, financing structure, name and materials.", "not_in_scope": "Running the projects."},
            {"who": "Partner 2", "role": "Operations", "responsible_for": "Delivery, suppliers, cost, quality "
             "and safety. Answers to the board for Delivery E.", "not_in_scope": "Raising money."},
            {"who": "Partner 1 family member", "role": "Finance", "responsible_for": "Controlling, treasury, "
             "banks, plans and reporting.", "not_in_scope": "Delivery decisions."},
            {"who": "Manager M", "role": "Head of Design F", "responsible_for": "Design for the group and "
             "third parties. Brings own clients.", "not_in_scope": "Group strategy."},
        ],
    },
    "money_flow": {
        "intro": "From the profit of one project to the dividend, in six steps. Each step is one company "
                 "with its own accounts.",
        "steps": [
            {"title": "The project makes its profit", "from": "Buyers", "to": "Project company 1",
             "text": "The project company sells, repays the bank and closes.", "amount": "100"},
            {"title": "The profit is split with the co-investors", "from": "Project company 1",
             "to": "Co-investors and Development D",
             "text": "Under the agreement of that project, after the investors have their capital back."},
            {"title": "The group's share stays in a company", "from": "Project company 1",
             "to": "Development D", "text": "Not paid to individuals. It builds equity and a track record.",
             "amount": "30"},
            {"title": "The service companies earn their margin", "from": "Project company 1",
             "to": "Delivery E and Design F", "text": "Each invoices at a price an outsider would pay."},
            {"title": "Each company pays the bonus of those who run it", "from": "Each company",
             "to": "its managers", "text": "Before any dividend, on targets set at the start of the year."},
            {"title": "What is left goes up and becomes the dividend", "from": "Operating companies",
             "to": "Holding H, then both sides", "text": "Split by shares. A part stays as equity."},
        ],
        "notes": [{"lead": "A working model.", "text": "How margin moves between related companies has tax "
                   "effects. The tax adviser designs it before it is written in any contract."}],
    },
    "pay": {
        "intro": "The mechanism, not the amounts.",
        "rows": [
            {"layer": "Salary", "paid_for": "The role held", "how_set": "A cost of the company, the same in "
             "a good or a bad year."},
            {"layer": "Bonus", "paid_for": "The margin of the company one runs", "how_set": "A share of that "
             "company's profit, on targets set by the board at the start of the year."},
            {"layer": "Dividend", "paid_for": "Ownership", "how_set": "What is left, by shares, after a part "
             "is kept as equity."},
        ],
    },
    "before_after": {
        "intro": "One typical project. The profit is the same. What changes is where each part lands.",
        "rows": [
            {"item": "Profit of the project", "unchanged": "The structure creates no profit and takes "
             "nothing from the investor."},
            {"item": "Group's share", "today": "To Company C, then split between the partners.",
             "with_group": "To Development D, where it builds equity."},
            {"item": "Delivery margin", "today": "In Company C, in no group accounts.",
             "with_group": "In Delivery E, consolidated.", "amount": "8 of 100"},
            {"item": "Design fees", "today": "Mostly to outside firms.",
             "with_group": "Partly kept, through Design F."},
        ],
    },
    "protections": {
        "intro": "Two equal halves have no majority. The rules are written before they are needed.",
        "rows": [
            {"protection": "Reserved matters", "proposal": "New shareholders, sale of shares or main assets, "
             "debt above a limit, new activities, directors' pay, use of the name: both sides agree.",
             "document": "Shareholders agreement", "verify": "The limits, and what the law reserves"},
            {"protection": "Exclusivity", "proposal": "From an agreed date every new project of the "
             "partners goes through the group.", "document": "Shareholders agreement",
             "verify": "Scope and duration"},
            {"protection": "Deadlock", "proposal": "Escalation, then mediation, then a buy or sell "
             "mechanism at a price the proposer must accept.", "document": "Shareholders agreement",
             "verify": "Enforceability"},
            {"protection": "Exit of a partner", "proposal": "First refusal, independent valuation, tag "
             "along, drag along, rules for death and incapacity.", "document": "Shareholders agreement, "
             "articles", "verify": "What must be in the articles"},
            {"protection": "The board", "proposal": "Equal seats, a chair with no casting vote, a meeting "
             "each quarter with minutes.", "document": "Board regulations", "verify": "Casting vote rule"},
        ],
    },
    "brand": {
        "rows": [
            {"item": "Name and trade mark", "proposal": "One name for the group, registered once.",
             "owner": "Holding H"},
            {"item": "Use by the companies", "proposal": "Licensed to each company under a written licence.",
             "owner": "Holding H"},
            {"item": "Client materials", "proposal": "Portfolio, models and templates belong to the group.",
             "owner": "Holding H"},
        ],
    },
    "unchanged": {
        "rows": [
            {"what": "Company A", "detail": "Stays with Partner 1. Not emptied, not closed."},
            {"what": "Company B", "detail": "Stays with Partner 2 and Partner 3. Partner 3 is not involved."},
            {"what": "Projects under way", "detail": "Finish where they are. They count in the track record."},
        ],
    },
    "sequence": {
        "intro": "Three phases. A phase starts when its entry condition is met.",
        "phases": [
            {"name": "Agree and prepare", "entry": "Both sides want to look at it.",
             "exit": "Agreement in principle signed; the tax adviser's answer in hand.",
             "steps": [
                 {"what": "Check the state of Company C: form, capital, contracts, staff, insurance.",
                  "owner": "Partner 2", "due": "2027-02-15", "status": "in progress"},
                 {"what": "Agreement in principle on shares, roles and pay.", "act": "Signed term sheet",
                  "owner": "Both sides", "due": "2027-03-01", "depends_on": "1.1", "status": "planned"},
                 {"what": "Put the tax questions to the adviser, a ruling included.",
                  "act": "Request prepared by the tax adviser", "owner": "Tax adviser", "due": "2027-03-15",
                  "depends_on": "1.2", "status": "planned"},
             ]},
            {"name": "Build the holding", "entry": "Phase 1 closed.",
             "exit": "Holding H entered in the register and holding the shares of Company C.",
             "steps": [
                 {"what": "Incorporate Holding H.", "act": "Deed of incorporation, form as read",
                  "filing": "Entry in the commercial register", "owner": "Counsel", "due": "2027-04-30",
                  "depends_on": "1.3", "status": "planned"},
                 {"what": "Sign the shareholders agreement, with the articles.",
                  "act": "Agreement signed by both sides", "owner": "Both sides", "due": "2027-04-30",
                  "depends_on": "2.1", "status": "planned"},
                 {"what": "Contribute the shares of Company C to Holding H.",
                  "act": "Contribution agreement, capital increase", "filing": "Capital increase filed",
                  "owner": "Counsel", "due": "2027-05-31", "depends_on": "2.2", "status": "planned",
                  "irreversible": True},
             ]},
            {"name": "Move the business", "entry": "Phase 2 closed.",
             "exit": "Every new project starts inside the group.",
             "steps": [
                 {"what": "Rename Company C as Delivery E and change its purpose.",
                  "act": "Shareholders resolution amending the articles", "filing": "Change filed",
                  "owner": "Counsel", "due": "2027-06-30", "depends_on": "2.3", "status": "planned"},
                 {"what": "Register the trade mark in the name of Holding H.", "act": "Application",
                  "owner": "Partner 1", "due": "2027-06-30", "depends_on": "2.1", "status": "planned"},
                 {"what": "Sign the agreements between group companies.", "act": "Licence, services",
                  "owner": "Finance", "due": "2027-07-31", "depends_on": "3.1", "status": "planned"},
             ]},
        ],
    },
    "decisions": {
        "rows": [
            {"decision": "Who holds the shares of Holding H", "options": "The partners in person, or their "
             "existing companies", "who": "Both sides, after the tax adviser", "by": "2027-03-01"},
            {"decision": "Form and capital of Holding H", "options": "As counsel proposes",
             "who": "Both sides", "by": "2027-03-01"},
            {"decision": "Limits that trigger the reserved matters", "options": "Debt and investment limits",
             "who": "Both sides", "by": "2027-04-15"},
            {"decision": "Start date of the exclusivity", "options": "At signature, or after projects under "
             "way", "who": "Both sides", "by": "2027-04-15"},
        ],
    },
    "next": [
        {"what": "Read this page and mark what you disagree with", "owner": "Partner 2", "date": "2027-01-31"},
        {"what": "Ask counsel and the tax adviser for a quote on phases 1 and 2", "owner": "Partner 1",
         "date": "2027-02-05"},
    ],
    "counsel_must_confirm": [
        "Whether the contribution of the shares of Company C can be tax neutral, and on what conditions.",
        "Whether a ruling should be asked before phase 2, and how long it takes.",
        "Form, capital and seat of Holding H.",
        "Which reserved matters must be in the articles to bind third parties.",
    ],
    "sources": [{"what": "Ownership today", "file": "share registers of Company A, B and C", "date": "2027-01-10"}],
}


def stress(n_entities=12):
    """An invented group of twelve entities on four levels, to test the chart."""
    ents = [{"id": "h", "name": "Holding H", "form": "company limited by shares", "seat": "City A",
             "role": "holding"}]
    holds = [{"owner": "o1", "entity": "h", "pct": 40}, {"owner": "o2", "entity": "h", "pct": 35},
             {"owner": "o3", "entity": "h", "pct": 25}]
    for k in range(5):
        ents.append({"id": f"s{k}", "name": f"Operating company {k + 1}", "form": "limited company",
                     "seat": f"City {'ABCDE'[k]}", "role": "operating", "status": STATUSES[k]})
        holds.append({"owner": "h", "entity": f"s{k}", "pct": 100})
    for k in range(n_entities - 6):
        ents.append({"id": f"v{k}", "name": f"Project company {k + 1}", "role": "one project"})
        holds.append({"owner": f"s{k % 2}", "entity": f"v{k}", "pct": 60})
        holds.append({"owner": "o3" if k == 0 else f"s{2 + k % 2}", "entity": f"v{k}", "pct": 40,
                      "kind": "minority"})
    return {"title": "Stress", "subject": "Group S", "status": {"state": "Draft"},
            "target": {"owners": [{"id": "o1", "name": "Owner 1"}, {"id": "o2", "name": "Owner 2"},
                                  {"id": "o3", "name": "Owner 3", "note": "also invests in project 1"}],
                       "entities": ents, "holdings": holds,
                       "unowned": [{"name": f"Asset {k + 1}", "note": "no owner"} for k in range(5)]}}


class Checks:
    def __init__(self):
        self.passed, self.failed = 0, []

    def ok(self, condition, message):
        if condition:
            self.passed += 1
        else:
            self.failed.append(message)


def _overlap(a, b, pad=0.0):
    return a[0] < b[0] + b[2] - pad and b[0] < a[0] + a[2] - pad and a[1] < b[1] + b[3] - pad \
        and b[1] < a[1] + a[3] - pad


def _segments(paths):
    for h, pts in paths:
        for a, b in zip(pts, pts[1:]):
            yield h, a, b


def crossings(paths):
    """Lines of two different holders that cross each other."""
    count, segs = 0, list(_segments(paths))
    for i, (h1, a, b) in enumerate(segs):
        for h2, c, d in segs[i + 1:]:
            if h1["owner"] == h2["owner"] or (a[0] == b[0]) == (c[0] == d[0]):
                continue
            v, hz = ((a, b), (c, d)) if a[0] == b[0] else ((c, d), (a, b))
            x, y = v[0][0], hz[0][1]
            if min(hz[0][0], hz[1][0]) < x < max(hz[0][0], hz[1][0]) and \
                    min(v[0][1], v[1][1]) < y < max(v[0][1], v[1][1]):
                count += 1
    return count


def check_geometry(geometry, ck, tag):
    boxes, w, h = geometry["boxes"] + geometry["asides"], geometry["width"], geometry["height"]
    for i, a in enumerate(boxes):
        ck.ok(a[0] >= 0 and a[1] >= 0 and a[0] + a[2] <= w and a[1] + a[3] <= h, f"{tag}: a box leaves the drawing")
        for b in boxes[i + 1:]:
            ck.ok(not _overlap(a, b), f"{tag}: two boxes overlap: {a} and {b}")
    for i, a in enumerate(geometry["labels"]):
        ck.ok(a[0] >= 0 and a[0] + a[2] <= w, f"{tag}: a percentage leaves the drawing")
        for b in boxes:
            ck.ok(not _overlap(a, b, 0.5), f"{tag}: a percentage sits on a box")
        for b in geometry["labels"][i + 1:]:
            ck.ok(not _overlap(a, b), f"{tag}: two percentages overlap")
    for _, a, b in _segments(geometry["paths"]):
        seg = (min(a[0], b[0]) - 0.5, min(a[1], b[1]) - 0.5, abs(a[0] - b[0]) + 1, abs(a[1] - b[1]) + 1)
        for box in boxes:
            ck.ok(not _overlap(seg, box, 1.5), f"{tag}: a line runs through a box")
        for lab in geometry["labels"]:
            ck.ok(not _overlap(seg, lab, 1.0), f"{tag}: a line runs through a percentage")


def check_page(page, ck, tag):
    ck.ok("<script" not in page.lower(), f"{tag}: a script tag")
    ck.ok(not re.search(r"""(?:src|href)\s*=|url\(|@import|@font-face|<link|<img|<iframe""", page, re.I),
          f"{tag}: something is loaded from outside the page")
    ck.ok("\u2014" not in page and "\u2013" not in page, f"{tag}: an em or en dash")
    ck.ok(LABELS["closing"] in page and 'class="notice"' in page, f"{tag}: notice and closing line present")
    ck.ok(not re.search(r"letter-spacing|text-transform", page), f"{tag}: spaced or forced capitals")
    for part in re.findall(r"<svg.*?</svg>", page, re.S):     # our own output, every text escaped
        try:
            ElementTree.fromstring(part)
            ck.ok(True, "")
        except ElementTree.ParseError as exc:
            ck.ok(False, f"{tag}: a drawing is not well formed: {exc}")
    ck.ok(page.count('class="wide"') == page.count('class="narrow"'), f"{tag}: every chart is drawn wide and narrow")


def render_checks(path, ck, tag, shots=None):
    """Open the page in Chromium: no sideways scroll, every text inside its drawing, pages of the PDF."""
    from playwright.sync_api import sync_playwright
    probe = """() => {
      const bad = [];
      for (const s of document.querySelectorAll('svg.wide, svg.narrow')) {
        if (getComputedStyle(s).display === 'none') continue;
        const box = s.getBoundingClientRect();
        for (const t of s.querySelectorAll('text')) {
          const r = t.getBoundingClientRect();
          if (r.left < box.left - 1 || r.right > box.right + 1) bad.push(t.textContent);
        }
        const rects = [...s.querySelectorAll('rect')].map(r => r.getBoundingClientRect());
        for (const t of s.querySelectorAll('text.t-name, text.t-sub, text.t-role, text.t-status')) {
          const r = t.getBoundingClientRect(), cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2;
          const home = rects.find(q => cx > q.left && cx < q.right && cy > q.top && cy < q.bottom);
          if (home && (r.left < home.left + 1 || r.right > home.right - 1)) bad.push(t.textContent);
        }
      }
      return {bad, scroll: document.documentElement.scrollWidth, width: window.innerWidth,
              shown: [...document.querySelectorAll('svg.wide, svg.narrow')]
                       .filter(s => getComputedStyle(s).display !== 'none').length};
    }"""
    pages = None
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, width, scheme in (("desktop", 1280, "light"), ("phone", 390, "light"), ("dark", 1280, "dark")):
            ctx = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
            view = ctx.new_page()
            view.goto("file://" + os.path.abspath(path))
            got = view.evaluate(probe)
            ck.ok(got["scroll"] <= got["width"], f"{tag}, {name}: the page scrolls sideways "
                                                 f"({got['scroll']} over {got['width']})")
            ck.ok(not got["bad"], f"{tag}, {name}: text outside its box or drawing: {got['bad'][:4]}")
            ck.ok(got["shown"] > 0, f"{tag}, {name}: no chart shown")
            if shots:
                view.screenshot(path=os.path.join(shots, f"{tag}-{name}.png"), full_page=True)
            if name == "desktop":
                pdf = os.path.join(shots or os.path.dirname(path), f"{tag}.pdf")
                view.pdf(path=pdf, format="A4", print_background=True, prefer_css_page_size=True)
                with open(pdf, "rb") as fh:
                    pages = len(re.findall(rb"/Type\s*/Page[^s]", fh.read()))
            ctx.close()
        browser.close()
    return pages


def selftest(render=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="group-page-selftest-")
    os.makedirs(work, exist_ok=True)
    lines = []
    try:
        cases = [("sample", SAMPLE), ("stress", stress())]
        cases += [(f"stress-{n}", stress(n)) for n in (7, 9)]
        cases.append(("two", {"title": "T", "subject": "S", "status": {"state": "Draft"},
                              "current": {"entities": [{"id": "a", "name": "Company A"},
                                                       {"id": "b", "name": "Company B"}],
                                          "holdings": [{"owner": "a", "entity": "b", "pct": 100}]}}))
        skip = json.loads(json.dumps(stress(8)))
        skip["target"]["holdings"].append({"owner": "o1", "entity": "v0", "label": "licence", "kind": "contract"})
        cases.append(("skip", skip))
        for tag, data in cases:
            path = os.path.join(work, f"{tag}.html")
            info = make(path, json.loads(json.dumps(data)), force=True)
            page = open(path, encoding="utf8").read()
            check_page(page, ck, tag)
            for key, (wide, narrow) in info["geometry"].items():
                check_geometry(wide, ck, f"{tag}, {key}, wide")
                check_geometry(narrow, ck, f"{tag}, {key}, narrow")
                n = len(data[key].get("owners", [])) + len(data[key]["entities"])
                ck.ok(len(wide["boxes"]) == n and len(narrow["boxes"]) == n, f"{tag}, {key}: a box is missing")
                if tag in ("sample", "two"):
                    ck.ok(crossings(wide["paths"]) == 0, f"{tag}, {key}: ownership lines cross")
                else:
                    lines.append(f"{tag}, {key}: {n} boxes, {crossings(wide['paths'])} line crossings")
            if tag == "sample":
                ck.ok(info["charts"] == 4 and len(info["sections"]) == 13, "sample: 13 sections, 4 charts")
                ck.ok(info["phases"] == 3 and info["steps"] == 9, "sample: three phases, nine steps")
                ck.ok(info["illustrative"] == 3 and page.count("(illustrative)") == 6,
                      "sample: every amount with no source is marked illustrative, wide and narrow")
                ck.ok(info["words"] <= WORDS_TEN_MINUTES, f"sample: {info['words']} words, over ten minutes")
                ck.ok("Cannot be undone." in page, "sample: the step that cannot be undone says so")
                lines += [f"sample: {x}" for x in report(info)]
                if render:
                    try:
                        pages = render_checks(path, ck, tag, keep)
                        ck.ok(pages is not None and pages <= 13, f"sample: {pages} pages, over one per section")
                        lines.append(f"sample: rendered at 1280 and 390, light and dark; PDF pages: {pages}")
                    except ImportError:
                        lines.append("Playwright is not installed: the render is skipped")
            elif render and tag in ("stress", "skip"):
                try:
                    render_checks(path, ck, tag, keep)
                except ImportError:
                    pass
        a, b = build(json.loads(json.dumps(SAMPLE)))[0], build(json.loads(json.dumps(SAMPLE)))[0]
        ck.ok(a == b, "two builds of the same data differ")
        try:
            make(os.path.join(work, "sample.html"), json.loads(json.dumps(SAMPLE)))
            ck.ok(False, "an existing file was replaced without --force")
        except PageError:
            ck.ok(True, "")
        only = build({"title": "T", "subject": "S", "status": {"state": "Draft"},
                      "decisions": {"rows": [{"decision": "x", "who": "y", "by": "z"}]}})
        ck.ok(only[1]["sections"] == ["decisions"] and only[1]["charts"] == 0, "sections are optional")
        ck.ok("&lt;b&gt;" in build({"title": "<b>", "subject": "S", "status": {"state": "D"}})[0],
              "text is not escaped")
        translated = build({"title": "T", "subject": "S", "status": {"state": "D"}, "language": "it",
                            "labels": {"closing": "Preparato per la revisione del legale."}})[0]
        ck.ok('lang="it"' in translated and "Preparato per la revisione" in translated, "labels not applied")
        shape = template()
        ck.ok(set(shape) == set(SPEC) and shape["labels"] == LABELS, "template lists every key and label")
        base = {"title": "T", "subject": "S", "status": {"state": "Draft"}}
        ent = [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]
        for bad in (
            {"title": "T"}, dict(base, nope=1), dict(base, title="a \u2014 b"), dict(base, accent="blue"),
            dict(base, decisions={"rows": [{"decision": "x", "who": "y"}]}),
            dict(base, next=[{"what": "x", "owner": "y"}]),
            dict(base, current={"entities": []}),
            dict(base, current={"entities": ent, "holdings": [{"owner": "a", "entity": "zz"}]}),
            dict(base, current={"entities": ent, "holdings": [{"owner": "a", "entity": "b"},
                                                              {"owner": "b", "entity": "a"}]}),
            dict(base, current={"entities": ent + [{"id": "a", "name": "again"}]}),
            dict(base, current={"entities": ent, "holdings": [{"owner": "a", "entity": "b", "pct": 120}]}),
            dict(base, current={"entities": ent, "holdings": [{"owner": "a", "entity": "b", "kind": "x"}]}),
            dict(base, target={"entities": [{"id": f"e{k}", "name": "E"} for k in range(9)]}),
            dict(base, before_after={"rows": [{"item": "x"}]}),
            dict(base, labels={"nope": "x"}),
            dict(base, sequence={"phases": [{"name": "p", "steps": [{"what": "s", "status": "late"}]}]}),
        ):
            try:
                build(bad)
                ck.ok(False, f"bad data accepted: {json.dumps(bad)[:90]}")
            except PageError:
                ck.ok(True, "")
        source = open(os.path.abspath(__file__), encoding="utf8").read()
        ck.ok(chr(0x2014) not in source and chr(0x2013) not in source, "a dash in the script")
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)
    for line in lines:
        print(line)
    mode = "structure and render" if render else "structure"
    if ck.failed:
        print(f"SELFTEST FAILED ({mode}): {len(ck.failed)} of {ck.passed + len(ck.failed)} checks")
        for message in ck.failed[:40]:
            print("  - " + message)
        return 1
    print(f"selftest ok ({mode}): {ck.passed} checks")
    return 0


# --------------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------------

def parser():
    p = argparse.ArgumentParser(
        prog=NAME,
        description="Build a group structure proposal as one self-contained HTML page: status block, counsel "
                    "notice, up to thirteen optional sections, charts drawn as inline SVG from the data.",
        epilog="The page holds no script and loads nothing. Print it to PDF from the browser.")
    p.add_argument("--data", metavar="FILE.json", help="the proposal; see --template")
    p.add_argument("--out", metavar="PAGE.html", help="the page to write")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--template", action="store_true", help="print the JSON to fill, with every label")
    p.add_argument("--sample", action="store_true", help="print a filled JSON with invented names")
    p.add_argument("--selftest", action="store_true", help="build samples in a temporary folder and check them")
    p.add_argument("--render", action="store_true",
                   help="with --selftest: also open the page in Chromium through Playwright, if installed")
    p.add_argument("--keep", metavar="DIR", help="with --selftest: keep the pages, screenshots and PDF in DIR")
    p.add_argument("--version", action="version", version=f"{NAME} {VERSION}")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.selftest:
            return selftest(render=args.render, keep=args.keep)
        if args.template or args.sample:
            json.dump(template() if args.template else SAMPLE, sys.stdout, indent=2, ensure_ascii=False)
            sys.stdout.write("\n")
            return 0
        if not args.data or not args.out:
            p.error("--data and --out are required")
        try:
            with open(args.data, encoding="utf8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            raise PageError(f"cannot read --data {args.data}: {exc}")
        info = make(args.out, data, force=args.force)
        print(f"wrote {args.out}")
        for line in report(info):
            print(line)
        return 0
    except PageError as exc:
        sys.stderr.write(f"{NAME}: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
