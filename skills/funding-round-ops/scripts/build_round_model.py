#!/usr/bin/env python3
"""Build the workbook of one financing round: funding-round-<name>.xlsx.

    python3 build_round_model.py --out funding-round-seed.xlsx --name "Seed"
    python3 build_round_model.py --out round.xlsx --name "Series A" --currency EUR --inputs inputs.json
    python3 build_round_model.py --template            # the JSON of inputs to fill, on stdout
    python3 build_round_model.py --selftest             # structure checks, no office suite needed
    python3 build_round_model.py --selftest --recalc    # plus a LibreOffice recalculation, where installed

Tabs, in this order: Round at a glance, Inputs, Valuation, Cap table after, Waterfall, Terms, Closing, Notes.

Every figure is typed once, on Inputs (yellow cells), with its source and its status: confirmed, to
document or assumed. The pre-money is a range (Low, Base, High), never a point. Price per share,
conversion shares (cap against discount, the better for the holder), the pool, the cap table after the
round and the exit waterfall are formulas. The opening tab reads the other tabs and types nothing.

With no --inputs file the script writes placeholder values marked assumed, so the model computes and the
opening tab shows how many inputs are still assumed. They are placeholders, not market figures.

--inputs is a JSON object (see --template): input key to {"value", "source", "status", "note"}, plus
  "exit_values":  six exit values to test, ascending
  "holders":      [{"name", "class", "shares", "preference", "source", "status", "note"}, ...]
                  typed, or exported from the cap table of the company
  "convertibles": [{"name", "principal", "interest", "months", "cap", "discount", "source", "status"}, ...]
  "valuation":    {method key: {"low", "base", "high", "weight", "inputs", "source", "status", "note"}}
  "terms":        {term key: {"position", "standard", "offered", "class", "source", "note"}}
  "closing":      [{"phase", "step", "owner", "due", "status", "evidence"}, ...]   replaces the default list
  "about":        {"jurisdiction", "reference_standard"}
Rates are fractions: 0.2 for 20%.

Standard library plus openpyxl. The same arguments and the same --date give the same file, byte for byte.
Formulas use functions that Excel, Google Sheets and LibreOffice all have. The script refuses to overwrite
an existing file unless --force.
"""

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.chart import BarChart, LineChart, Reference
    from openpyxl.chart.marker import Marker
    from openpyxl.chart.text import RichText, Text
    from openpyxl.chart.title import Title
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
    from openpyxl.drawing.text import (CharacterProperties, Font as DrawingFont, Paragraph,
                                       ParagraphProperties, RegularTextRun)
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.hyperlink import Hyperlink
    from openpyxl.worksheet.properties import PageSetupProperties
except ImportError:  # pragma: no cover
    sys.stderr.write("build_round_model.py needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.0.0"

CASES = ("Low", "Base", "High")
STATUSES = ("confirmed", "to document", "assumed")
TERM_CLASSES = ("GREEN", "YELLOW", "RED")
CLOSING_STATUSES = ("to do", "in progress", "done", "blocked", "not applicable")
IN_CLASSES = ("Founders", "Other common", "Earlier investors", "Options granted", "Pool unallocated")
POOL_CLASSES = ("Options granted", "Pool unallocated")
CLASSES = ("Founders", "Other common", "Earlier investors", "Option pool", "Convertible holders",
           "New investors")
HOLDER_SLOTS, CONV_SLOTS, EXIT_SLOTS, TERM_SPARE, CLOSING_ROWS = 12, 5, 6, 4, 30
LINES = HOLDER_SLOTS + CONV_SLOTS + 2          # holders, convertibles, new investors, new pool
BIG = 1e15                                      # a price per share no round reaches

TAB_DASH, TAB_INPUTS, TAB_VAL, TAB_CAP = "Round at a glance", "Inputs", "Valuation", "Cap table after"
TAB_WF, TAB_TERMS, TAB_CLOSE, TAB_NOTES = "Waterfall", "Terms", "Closing", "Notes"
TABS = (TAB_DASH, TAB_INPUTS, TAB_VAL, TAB_CAP, TAB_WF, TAB_TERMS, TAB_CLOSE, TAB_NOTES)

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND, C_INPUT, C_LINK = "000000", "E3E8EF", "F7F9FB", "FFF2CC", "1155CC"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
STATUS_TONE = {"confirmed": "green", "to document": "amber", "assumed": "red"}
CLASS_TONE = {"GREEN": "green", "YELLOW": "amber", "RED": "red"}
CLOSING_TONE = {"done": "green", "in progress": "amber", "blocked": "red"}
SERIES_GREYS = ("1F2933", "52606D", "7B8794", "9AA5B1", "CBD2D9", "E4E7EB")   # founders in the one accent

F_MONEY, F_SHARES, F_PCT, F_PRICE, F_MULT, F_DATE = "#,##0", "#,##0", "0.0%", "#,##0.0000", '0.0"x"', "yyyy-mm-dd"
F_POINTS = "+0.0;-0.0;0.0"
# The same, with nothing shown for a zero: the rows of unused slots stay quiet.
Z_SHARES, Z_PCT, Z_PRICE, Z_POINTS = "#,##0;-#,##0;", "0.0%;-0.0%;", "#,##0.0000;-#,##0.0000;", "+0.0;-0.0;"
Z_MONEY = Z_SHARES
F_SWITCH = '[>=100000000000000]"no cap";[<0]"none";#,##0.0000'
FMT = {"money": F_MONEY, "rate": F_PCT, "mult": F_MULT, "shares": F_SHARES, "months": "0"}

PLACEHOLDER = "Placeholder written by the script, not a real figure."
FORBIDDEN_FUNCTIONS = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY",
                       "LAMBDA", "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY", "MAXIFS", "MINIFS")
ERRORS = ("#DIV/0!", "#N/A", "#NAME?", "#NULL!", "#NUM!", "#REF!", "#VALUE!", "Err:")


class ModelError(Exception):
    """A problem with the arguments or the inputs file, reported without a traceback."""


# --------------------------------------------------------------------------------------------------
# What the model needs
# --------------------------------------------------------------------------------------------------

def scalar_specs(cur):
    """One dict per single-value input: key, group, label, placeholder, kind, unit, note."""
    return [
        dict(key="new_money", group="Round", label="New money", value=1000000, kind="money", unit=cur,
             note="The amount this round raises in cash. Converting instruments are not new money."),
        dict(key="pre_low", group="Round", label="Pre-money valuation, Low", value=4000000, kind="money",
             unit=f"{cur}, fully diluted", note="The lowest pre-money we would sign."),
        dict(key="pre_base", group="Round", label="Pre-money valuation, Base", value=5000000, kind="money",
             unit=f"{cur}, fully diluted", note="The case the cap table and the waterfall are built on."),
        dict(key="pre_high", group="Round", label="Pre-money valuation, High", value=6000000, kind="money",
             unit=f"{cur}, fully diluted", note="The highest pre-money the methods support."),
        dict(key="conv_in_pre", group="Round", label="Conversion shares counted in the pre-money",
             value="yes", kind="yesno", unit="yes or no",
             note="yes: the converting instruments dilute the existing holders only. no: they dilute "
                  "the new investors too."),
        dict(key="pool_target", group="Round", label="Option pool target", value=0.10, kind="rate",
             unit="unallocated pool, % of fully diluted after the round",
             note="Zero where the round asks for no pool."),
        dict(key="pool_timing", group="Round", label="Pool created before or after the money",
             value="before", kind="timing", unit="before or after",
             note="before: the new pool sits inside the pre-money and dilutes the existing holders "
                  "only. after: it dilutes everybody."),
        dict(key="pref_multiple", group="Preference", label="Liquidation preference, multiple", value=1,
             kind="mult", unit="times the amount paid",
             note="Applies to the new shares and to the conversion shares. Zero for none."),
        dict(key="participating", group="Preference", label="Participating", value="no", kind="yesno",
             unit="yes or no",
             note="no: the greater of the preference and the as-converted share. yes: the preference, "
                  "then a share of the rest."),
        dict(key="participation_cap", group="Preference", label="Cap on participation", value=0,
             kind="mult", unit="times the amount paid, in total",
             note="Zero for no cap. Read only when Participating is yes."),
        dict(key="senior", group="Preference", label="New shares rank ahead of earlier preferences",
             value="no", kind="yesno", unit="yes or no",
             note="Decides who is paid first when an exit does not cover every preference. no: all "
                  "preferences share pro rata."),
        dict(key="vc_exit_low", group="Valuation", label="Exit value, Low", value=30000000, kind="money",
             unit=cur, note="Venture capital method: what a buyer would pay at exit, low case."),
        dict(key="vc_exit_base", group="Valuation", label="Exit value, Base", value=50000000, kind="money",
             unit=cur, note="Venture capital method, base case."),
        dict(key="vc_exit_high", group="Valuation", label="Exit value, High", value=80000000, kind="money",
             unit=cur, note="Venture capital method, high case."),
        dict(key="vc_multiple", group="Valuation", label="Target return multiple", value=10, kind="mult",
             unit="times the investment", note="What an investor at this stage asks on the money invested."),
        dict(key="vc_dilution", group="Valuation", label="Dilution from later rounds until exit",
             value=0.40, kind="rate", unit="% of this round's stake",
             note="The part of the stake bought now that later rounds take away."),
        dict(key="dilution_min", group="Valuation", label="Dilution the founders accept, from",
             value=0.15, kind="rate", unit="% of fully diluted after the round, to the new money",
             note="Cross-check: the smallest stake the new money is expected to buy."),
        dict(key="dilution_max", group="Valuation", label="Dilution the founders accept, to",
             value=0.25, kind="rate", unit="% of fully diluted after the round, to the new money",
             note="Cross-check: the largest stake the founders would give for the new money."),
    ]


def default_exits():
    return [500000, 2000000, 5000000, 10000000, 25000000, 50000000]


def default_holders():
    return [
        dict(name="Founder A", cls="Founders", shares=450000, preference=0),
        dict(name="Founder B", cls="Founders", shares=450000, preference=0),
        dict(name="Options granted", cls="Options granted", shares=40000, preference=0),
        dict(name="Pool not yet granted", cls="Pool unallocated", shares=60000, preference=0),
    ]


def default_convertibles():
    return [dict(name="Convertible loan 1", principal=200000, interest=0.05, months=12, cap=4000000,
                 discount=0.20)]


def method_specs():
    """The valuation methods: key, label, what it needs (shown until the method is filled)."""
    return [
        dict(key="comparables", label="Comparable rounds",
             needs="Needs rounds of the same stage, sector and region: pre-money, amount, date, source."),
        dict(key="multiples", label="Multiples of comparable companies",
             needs="Needs a revenue or profit figure of ours and the multiple of named peers, dated."),
        dict(key="vc_method", label="Venture capital method",
             needs="Computed from Inputs: exit value, target return multiple, dilution until exit, "
                   "less the new money."),
        dict(key="scorecard", label="Scorecard, before revenue",
             needs="Needs the median pre-money of comparable rounds and our score on each factor."),
        dict(key="dcf", label="Discounted cash flow",
             needs="Only where cash flows exist. Needs the plan's cash flows, a discount rate and a "
                   "terminal value."),
        dict(key="last_round", label="Last round or secondary",
             needs="Needs the price per share of the last round or sale, its date and what changed since."),
    ]


def term_specs():
    """The term sheet as a checklist, the terms that decide the round first."""
    return [
        ("amount", "Amount and investors"),
        ("valuation", "Valuation and price per share"),
        ("share_class", "Share class and ranking"),
        ("liquidation_preference", "Liquidation preference"),
        ("anti_dilution", "Anti-dilution"),
        ("board", "Board and observer seats"),
        ("shareholder_matters", "Important shareholder matters"),
        ("board_matters", "Important board matters"),
        ("information_rights", "Information rights"),
        ("vesting", "Founder vesting and leaver terms"),
        ("transfer", "Transfer restrictions"),
        ("option_pool", "Option pool"),
        ("dividends", "Dividends"),
        ("use_of_proceeds", "Use of proceeds"),
        ("warranties", "Warranties and their limits"),
        ("conditions", "Conditions to closing"),
        ("exclusivity", "Exclusivity"),
        ("costs", "Costs and expenses"),
        ("confidentiality", "Confidentiality"),
        ("documents", "Documents and timetable"),
        ("binding", "Binding and non-binding parts"),
        ("law", "Governing law and venue"),
    ]


def default_closing():
    """Phase, step, who usually owns it, what proves it. The form of each step is read from the law."""
    rows = [
        ("Before signing", "Term sheet signed; exclusivity end noted", "Company", "Signed term sheet"),
        ("Before signing", "Diligence answered; room frozen", "Company", "Question list closed; room index"),
        ("Before signing", "Long-form documents agreed", "Counsel",
         "Investment agreement, shareholders agreement, articles, board regulations"),
        ("Before signing", "Disclosure against the warranties complete", "Company", "Disclosure annexes"),
        ("Before signing", "Approvals and waivers collected", "Company",
         "Board and shareholder approvals, subscription right waivers, consents of convertible holders"),
        ("Before signing", "Signature packet checked", "Company", "Final form, parties, signatories, annexes"),
        ("Signing", "Agreements signed by every party", "All parties", "Executed copies"),
        ("Closing", "Subscription forms delivered", "Investors", "One form per investor"),
        ("Closing", "Money received on the required account", "Investors", "Bank confirmation"),
        ("Closing", "Shareholders' meeting held", "Company",
         "Minutes: capital increase, articles, elections, in the form the law requires"),
        ("Closing", "Board resolutions passed", "Board",
         "Capital increase carried out, constitution of the board, board regulations"),
        ("Closing", "Convertibles converted", "Company", "Conversion notices, set-off, shares issued"),
        ("Closing", "Register filing prepared", "Counsel", "Application and its annexes, ready to file"),
        ("After closing", "Registration confirmed; money released", "Company", "Register extract"),
        ("After closing", "Share register updated", "Company",
         "Share register and register of beneficial owners"),
        ("After closing", "Cap table updated to the registered state", "Company", "Cap table workbook"),
        ("After closing", "Option pool created or increased", "Board", "Resolution; grants approved apart"),
        ("After closing", "Issue taxes and duties assessed", "Tax adviser", "Assessment or filing"),
        ("After closing", "Dated obligations on the calendar", "Company", "Calendar rows with owners"),
        ("After closing", "Room archived; executed copies filed", "Company", "Closing set"),
        ("After closing", "Investors moved to regular reporting", "Company", "Reporting list"),
    ]
    return [dict(phase=p, step=s, owner=o, due=None, status="to do", evidence=e) for p, s, o, e in rows]


# --------------------------------------------------------------------------------------------------
# Reading and checking the inputs
# --------------------------------------------------------------------------------------------------

def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ModelError(f"{what}: a number is needed, got {value!r}")
    return value


def _text(value, what, limit=300):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ModelError(f"{what}: text is needed, got {value!r}")
    value = value.strip()
    if len(value) > limit:
        raise ModelError(f"{what}: {len(value)} characters, at most {limit}. Put the reasoning in the note "
                         "document and keep the cell short.")
    return value


def _check_date(text, what):
    try:
        return dt.date.fromisoformat(text)
    except (TypeError, ValueError):
        raise ModelError(f"{what}: a date as YYYY-MM-DD is needed, got {text!r}")


def _check_status(status, source, what):
    if status not in STATUSES:
        raise ModelError(f"{what}: status is one of {', '.join(STATUSES)}, got {status!r}")
    if status != "assumed" and not source:
        raise ModelError(f"{what}: status {status!r} needs a source (who, channel, date, or the document)")
    return status


def _source_status(item, what, default_source):
    source = _text(item.get("source"), f"{what} source")
    status = _check_status(item.get("status", "assumed"), source, what)
    return source or default_source, status


def _check_scalar(spec, value):
    what, kind = spec["key"], spec["kind"]
    if kind == "yesno":
        if value not in ("yes", "no"):
            raise ModelError(f"{what}: yes or no, got {value!r}")
        return value
    if kind == "timing":
        if value not in ("before", "after"):
            raise ModelError(f"{what}: before or after, got {value!r}")
        return value
    value = _number(value, what)
    if kind == "rate" and not 0 <= value < 1:
        raise ModelError(f"{what}: a fraction from 0 to under 1 (0.2 for 20%), got {value!r}")
    if kind == "money" and value <= 0:
        raise ModelError(f"{what}: must be above zero, got {value!r}")
    if kind == "mult" and value < 0:
        raise ModelError(f"{what}: cannot be negative, got {value!r}")
    return value


def resolve_inputs(cur, data=None):
    """Merge the JSON over the placeholders, check everything, return what the tabs are written from."""
    data = dict(data or {})
    for key in data:
        if not isinstance(key, str):
            raise ModelError("the inputs file is a JSON object")
    specs = scalar_specs(cur)
    known = {s["key"] for s in specs} | {"exit_values", "holders", "convertibles", "valuation", "terms",
                                         "closing", "about"}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ModelError(f"unknown input: {', '.join(unknown)}. See --template for the keys.")

    for s in specs:
        s.update(source=f"Placeholder. To get from {_origin(s['key'])}.", status="assumed",
                 note=f"{s['note']} {PLACEHOLDER}")
        item = data.get(s["key"])
        if item is None:
            continue
        if not isinstance(item, dict) or "value" not in item:
            raise ModelError(f'{s["key"]}: give {{"value": ..., "source": ..., "status": ...}}')
        s["value"] = _check_scalar(s, item["value"])
        s["source"], s["status"] = _source_status(item, s["key"], "Our estimate.")
        extra = _text(item.get("note"), f"{s['key']} note")
        s["note"] = extra or scalar_note(cur, s["key"])
    values = {s["key"]: s["value"] for s in specs}
    if not (values["pre_low"] <= values["pre_base"] <= values["pre_high"]
            and values["pre_low"] < values["pre_high"]):
        raise ModelError("pre-money: Low, Base and High must rise and Low must be under High. "
                         "A valuation is a range, never a point.")
    if not (values["vc_exit_low"] <= values["vc_exit_base"] <= values["vc_exit_high"]
            and values["vc_exit_low"] < values["vc_exit_high"]):
        raise ModelError("exit value: Low, Base and High must rise and Low must be under High")
    if values["vc_multiple"] <= 0:
        raise ModelError("vc_multiple: must be above zero")
    if not 0 < values["dilution_min"] < values["dilution_max"]:
        raise ModelError("dilution the founders accept: 'from' must be above zero and under 'to'")
    if values["pool_target"] > 0.5:
        raise ModelError("pool_target: a fraction up to 0.5")
    if values["participation_cap"] and values["participation_cap"] < values["pref_multiple"]:
        raise ModelError("participation_cap: zero for no cap, otherwise at least the preference multiple")

    exits = data.get("exit_values")
    exit_note = "A test point, not a forecast."
    if exits is None:
        exits, exit_source = default_exits(), "Placeholder test points."
    else:
        exit_source = "Test points chosen for this round."
        if not isinstance(exits, list) or len(exits) != EXIT_SLOTS:
            raise ModelError(f"exit_values: a list of {EXIT_SLOTS} amounts")
        exits = [_number(x, "exit_values") for x in exits]
        if any(x <= 0 for x in exits) or any(b <= a for a, b in zip(exits, exits[1:])):
            raise ModelError("exit_values: above zero and rising")

    holders = _resolve_holders(data.get("holders"))
    convs = _resolve_convertibles(data.get("convertibles"))
    if len(holders) > HOLDER_SLOTS:
        raise ModelError(f"holders: at most {HOLDER_SLOTS} rows. Group the small holders by class.")
    if len(convs) > CONV_SLOTS:
        raise ModelError(f"convertibles: at most {CONV_SLOTS} rows. Group the ones on identical terms.")
    issued = sum(h["shares"] for h in holders if h["cls"] not in POOL_CLASSES)
    if issued <= 0:
        raise ModelError("holders: at least one holder of issued shares is needed")

    result = dict(specs=specs, values=values, exits=exits, exit_source=exit_source, exit_note=exit_note,
                  holders=holders, convs=convs, methods=_resolve_methods(data.get("valuation")),
                  terms=_resolve_terms(data.get("terms")), closing=_resolve_closing(data.get("closing")),
                  about=_resolve_about(data.get("about")))
    for case in CASES:
        try:
            reference_round(result, case)
        except ModelError as exc:
            raise ModelError(f"{case}: {exc}")
    return result


def _origin(key):
    if key.startswith("pre_") or key.startswith("vc_"):
        return "the valuation note"
    if key.startswith("dilution_"):
        return "the founders"
    return "the plan of the round"


def scalar_note(cur, key):
    return next(s["note"] for s in scalar_specs(cur) if s["key"] == key)


def _resolve_holders(items):
    if items is None:
        return [dict(h, source="Placeholder. To read from the cap table.", status="assumed",
                     note=PLACEHOLDER) for h in default_holders()]
    if not isinstance(items, list) or not items:
        raise ModelError("holders: a list of at least one holder")
    out = []
    for i, item in enumerate(items, 1):
        what = f"holders[{i}]"
        if not isinstance(item, dict):
            raise ModelError(f"{what}: an object is needed")
        name = _text(item.get("name"), f"{what} name", 60)
        cls = item.get("class")
        if not name:
            raise ModelError(f"{what}: a name is needed (a role or a group, where a name is not needed)")
        if cls not in IN_CLASSES:
            raise ModelError(f"{what}: class is one of {', '.join(IN_CLASSES)}, got {cls!r}")
        shares = _number(item.get("shares"), f"{what} shares")
        if shares <= 0 or shares != int(shares):
            raise ModelError(f"{what}: shares are a whole number above zero")
        preference = _number(item.get("preference", 0), f"{what} preference")
        if preference < 0 or (preference and cls != "Earlier investors"):
            raise ModelError(f"{what}: a preference is zero or more, and only for Earlier investors")
        source, status = _source_status(item, what, "Our estimate.")
        out.append(dict(name=name, cls=cls, shares=int(shares), preference=preference, source=source,
                        status=status, note=_text(item.get("note"), f"{what} note")))
    return out


def _resolve_convertibles(items):
    if items is None:
        return [dict(c, source="Placeholder. To read from the signed instrument.", status="assumed",
                     note=PLACEHOLDER) for c in default_convertibles()]
    if not isinstance(items, list):
        raise ModelError("convertibles: a list (empty where nothing converts)")
    out = []
    for i, item in enumerate(items, 1):
        what = f"convertibles[{i}]"
        if not isinstance(item, dict):
            raise ModelError(f"{what}: an object is needed")
        name = _text(item.get("name"), f"{what} name", 60)
        if not name:
            raise ModelError(f"{what}: a name is needed")
        principal = _number(item.get("principal"), f"{what} principal")
        interest = _number(item.get("interest", 0), f"{what} interest")
        months = _number(item.get("months", 0), f"{what} months")
        cap = _number(item.get("cap", 0), f"{what} cap")
        discount = _number(item.get("discount", 0), f"{what} discount")
        if principal <= 0:
            raise ModelError(f"{what}: principal must be above zero")
        if not 0 <= interest < 1 or not 0 <= months <= 120 or cap < 0 or not 0 <= discount <= 0.9:
            raise ModelError(f"{what}: interest and discount are fractions, months 0 to 120, cap zero "
                             "for none")
        source, status = _source_status(item, what, "Our estimate.")
        out.append(dict(name=name, principal=principal, interest=interest, months=months, cap=cap,
                        discount=discount, source=source, status=status,
                        note=_text(item.get("note"), f"{what} note")))
    return out


def _resolve_methods(items):
    items = items or {}
    if not isinstance(items, dict):
        raise ModelError("valuation: an object of method key to its range")
    specs = method_specs()
    unknown = sorted(set(items) - {m["key"] for m in specs})
    if unknown:
        raise ModelError(f"valuation: unknown method {', '.join(unknown)}")
    for m in specs:
        item = items.get(m["key"])
        computed = m["key"] == "vc_method"
        m.update(low=None, base=None, high=None, weight=1 if computed else 0, inputs=m["needs"],
                 source="Inputs" if computed else "", status="", note="")
        if item is None:
            continue
        if not isinstance(item, dict):
            raise ModelError(f"valuation {m['key']}: an object is needed")
        what = f"valuation {m['key']}"
        m["weight"] = _number(item.get("weight", 1), f"{what} weight")
        if m["weight"] < 0:
            raise ModelError(f"{what}: weight cannot be negative")
        m["note"] = _text(item.get("note"), f"{what} note")
        if computed:
            if any(k in item for k in ("low", "base", "high")):
                raise ModelError(f"{what}: computed from Inputs, give only a weight and a note")
            continue
        low, base, high = (_number(item.get(k), f"{what} {k}") for k in ("low", "base", "high"))
        if not (0 < low <= base <= high and low < high):
            raise ModelError(f"{what}: low, base and high must rise and low must be under high. "
                             "A method gives a range, never a point.")
        m.update(low=low, base=base, high=high)
        m["inputs"] = _text(item.get("inputs"), f"{what} inputs") or m["needs"]
        m["source"] = _text(item.get("source"), f"{what} source")
        m["status"] = _check_status(item.get("status", "assumed"), m["source"], what)
        m["source"] = m["source"] or "Our estimate."
    return specs


def _resolve_terms(items):
    items = items or {}
    if not isinstance(items, dict):
        raise ModelError("terms: an object of term key to its row")
    keys = [k for k, _ in term_specs()]
    unknown = sorted(set(items) - set(keys))
    if unknown:
        raise ModelError(f"terms: unknown term {', '.join(unknown)}")
    out = []
    for key, label in term_specs():
        item = items.get(key) or {}
        if not isinstance(item, dict):
            raise ModelError(f"terms {key}: an object is needed")
        cls = item.get("class", "")
        if cls not in ("",) + TERM_CLASSES:
            raise ModelError(f"terms {key}: class is one of {', '.join(TERM_CLASSES)}, got {cls!r}")
        row = dict(key=key, label=label, cls=cls)
        for field in ("position", "standard", "offered", "source", "note"):
            row[field] = _text(item.get(field), f"terms {key} {field}", 200)
        if cls and not row["offered"]:
            raise ModelError(f"terms {key}: a class needs what is offered")
        out.append(row)
    return out


def _resolve_closing(items):
    if items is None:
        return default_closing()
    if not isinstance(items, list) or not items or len(items) > CLOSING_ROWS:
        raise ModelError(f"closing: a list of 1 to {CLOSING_ROWS} steps")
    out = []
    for i, item in enumerate(items, 1):
        what = f"closing[{i}]"
        if not isinstance(item, dict):
            raise ModelError(f"{what}: an object is needed")
        step = _text(item.get("step"), f"{what} step", 200)
        if not step:
            raise ModelError(f"{what}: a step is needed")
        status = item.get("status", "to do")
        if status not in CLOSING_STATUSES:
            raise ModelError(f"{what}: status is one of {', '.join(CLOSING_STATUSES)}, got {status!r}")
        due = _check_date(item["due"], f"{what} due") if item.get("due") else None
        out.append(dict(phase=_text(item.get("phase"), f"{what} phase", 40), step=step,
                        owner=_text(item.get("owner"), f"{what} owner", 60), due=due, status=status,
                        evidence=_text(item.get("evidence"), f"{what} evidence", 200)))
    return out


def _resolve_about(item):
    item = item or {}
    if not isinstance(item, dict) or set(item) - {"jurisdiction", "reference_standard"}:
        raise ModelError('about: {"jurisdiction": ..., "reference_standard": ...}')
    return dict(jurisdiction=_text(item.get("jurisdiction"), "about jurisdiction", 80) or "to name",
                reference_standard=_text(item.get("reference_standard"), "about reference_standard", 120)
                or "to name, with its edition and the date read")


def template(cur):
    """The JSON to fill: every key, with the placeholder values."""
    out = {}
    for s in scalar_specs(cur):
        out[s["key"]] = {"value": s["value"], "source": "", "status": "assumed",
                         "note": f"{s['label']} ({s['unit']}). {s['note']}"}
    out["exit_values"] = default_exits()
    out["holders"] = [{"name": h["name"], "class": h["cls"], "shares": h["shares"], "preference": 0,
                       "source": "", "status": "assumed"} for h in default_holders()]
    out["convertibles"] = [dict(c, source="", status="assumed") for c in default_convertibles()]
    out["valuation"] = {m["key"]: ({"weight": 1, "note": m["needs"]} if m["key"] == "vc_method" else
                                   {"low": 0, "base": 0, "high": 0, "weight": 0, "inputs": m["needs"],
                                    "source": "", "status": "assumed", "note": "Delete a method not used."})
                        for m in method_specs()}
    out["terms"] = {key: {"position": "", "standard": "", "offered": "", "class": "", "source": "",
                          "note": label} for key, label in term_specs()}
    out["closing"] = [{"phase": c["phase"], "step": c["step"], "owner": c["owner"], "due": "",
                       "status": "to do", "evidence": c["evidence"]} for c in default_closing()]
    out["about"] = {"jurisdiction": "", "reference_standard": ""}
    return out


# --------------------------------------------------------------------------------------------------
# The same round computed in Python, from the definitions and not from the workbook's formulas
# --------------------------------------------------------------------------------------------------

def whole(x):
    """Whole shares, rounded down, as INT(ROUND(x, 6)) does in the workbook."""
    return math.floor(x + 5e-7)


def reference_round(inp, case):
    """Price, shares and ownership of one case.

    The price is found by bisection on its definition: price times the shares the pre-money counts
    equals the pre-money. Nothing here uses the closed forms the workbook's candidates use.
    """
    v, holders, convs = inp["values"], inp["holders"], inp["convs"]
    pre, money, target = v["pre_" + case.lower()], v["new_money"], v["pool_target"]
    counted, before = v["conv_in_pre"] == "yes", v["pool_timing"] == "before"
    s0 = sum(h["shares"] for h in holders)
    u0 = sum(h["shares"] for h in holders if h["cls"] == "Pool unallocated")
    balances = [c["principal"] * (1 + c["interest"] * c["months"] / 12) for c in convs]

    def conv_price(c, price):
        by_discount = price * (1 - c["discount"])
        return min(by_discount, c["cap"] / s0) if c["cap"] > 0 else by_discount

    def conv_shares(price):
        return [b / conv_price(c, price) for b, c in zip(balances, convs)]

    def pool(price, shares):
        return max(0.0, (target * (s0 + sum(shares) + money / price) - u0) / (1 - target))

    def counted_value(price):
        shares = conv_shares(price)
        return price * (s0 + (pool(price, shares) if before else 0.0) + (sum(shares) if counted else 0.0))

    lo, hi = 1e-12, 1.0
    while counted_value(hi) < pre:
        hi *= 2
        if hi > 1e18:
            raise ModelError("no positive price per share: the convertibles and the pool take more "
                             "than the pre-money")
    if counted_value(lo) > pre:
        raise ModelError("no positive price per share: the convertibles and the pool take more than "
                         "the pre-money")
    for _ in range(300):
        mid = (lo + hi) / 2
        if counted_value(mid) < pre:
            lo = mid
        else:
            hi = mid
    price = (lo + hi) / 2
    prices = [conv_price(c, price) for c in convs]
    shares = [whole(b / p) for b, p in zip(balances, prices)]
    new = whole(money / price)
    new_pool = max(0, math.floor((target * (s0 + sum(shares) + new) - u0) / (1 - target) + 0.5))
    fd_after = s0 + sum(shares) + new + new_pool
    founders = sum(h["shares"] for h in holders if h["cls"] == "Founders")
    return dict(price=price, balances=balances, conv_prices=prices, conv_shares=shares, new=new,
                pool=new_pool, fd_before=s0, fd_after=fd_after, post=price * fd_after,
                new_pct=new / fd_after, founders_pct=founders / fd_after,
                decided=["cap" if c["cap"] > 0 and c["cap"] / s0 < price * (1 - c["discount"])
                         else ("discount" if c["discount"] > 0 else "round price") for c in convs])


def reference_lines(inp, base):
    """The lines of the Base cap table after the round: name, class, shares, paid, preference, cap."""
    v = inp["values"]
    mult, part, cap = v["pref_multiple"], v["participating"] == "yes", v["participation_cap"]
    lines = []
    for h in inp["holders"]:
        cls = "Option pool" if h["cls"] in POOL_CLASSES else h["cls"]
        lines.append(dict(name=h["name"], cls=cls, before=h["shares"], shares=h["shares"],
                          pref=h["preference"], part=False, ceiling=math.inf, new=False))

    def new_class(name, cls, shares, paid):
        return dict(name=name, cls=cls, before=0, shares=shares, pref=mult * paid, part=part,
                    ceiling=max(cap * paid, mult * paid) if (part and cap > 0) else math.inf, new=True)

    for c, shares, balance in zip(inp["convs"], base["conv_shares"], base["balances"]):
        lines.append(new_class(c["name"], "Convertible holders", shares, balance if shares else 0))
    lines.append(new_class("New investors", "New investors", base["new"], base["new"] * base["price"]))
    lines.append(dict(name="New option pool", cls="Option pool", before=0, shares=base["pool"], pref=0,
                      part=False, ceiling=math.inf, new=False))
    return lines


def reference_waterfall(inp, lines, exit_value):
    """Who gets what at one exit value. Above the preferences, the price per share is found by bisection."""
    senior = inp["values"]["senior"] == "yes"
    total_pref = sum(x["pref"] for x in lines)
    if exit_value < total_pref:
        pref_new = sum(x["pref"] for x in lines if x["new"])
        pref_old = total_pref - pref_new
        out = []
        for x in lines:
            if not x["pref"]:
                out.append(0.0)
            elif not senior:
                out.append(exit_value * x["pref"] / total_pref)
            elif x["new"]:
                out.append(min(exit_value, pref_new) * x["pref"] / pref_new)
            else:
                out.append(max(0.0, min(exit_value - pref_new, pref_old)) * x["pref"] / pref_old)
        return out

    def paid(x, p):
        as_converted = x["shares"] * p
        if x["part"]:
            return max(min(x["pref"] + as_converted, x["ceiling"]), as_converted)
        return max(x["pref"], as_converted)

    lo, hi = 0.0, 1.0
    while sum(paid(x, hi) for x in lines) < exit_value:
        hi *= 2
    for _ in range(300):
        mid = (lo + hi) / 2
        if sum(paid(x, mid) for x in lines) < exit_value:
            lo = mid
        else:
            hi = mid
    return [paid(x, (lo + hi) / 2) for x in lines]


def reference(inp):
    """Everything the checks compare: the three cases, the Base cap table, the Base waterfall."""
    cases = {case: reference_round(inp, case) for case in CASES}
    lines = reference_lines(inp, cases["Base"])
    fd_before, fd_after = cases["Base"]["fd_before"], cases["Base"]["fd_after"]
    payouts = [reference_waterfall(inp, lines, e) for e in inp["exits"]]
    by_class = [{cls: sum(p for p, x in zip(row, lines) if x["cls"] == cls) for cls in CLASSES}
                for row in payouts]
    v = inp["values"]
    vc = {case: v["vc_exit_" + case.lower()] * (1 - v["vc_dilution"]) / v["vc_multiple"] - v["new_money"]
          for case in CASES}
    used = [(m["weight"], vc if m["key"] == "vc_method" else
             {"Low": m["low"], "Base": m["base"], "High": m["high"]}) for m in inp["methods"]
            if m["weight"] > 0 and (m["key"] == "vc_method" or m["base"] is not None)]
    weight = sum(w for w, _ in used)
    blend = {case: sum(w * r[case] for w, r in used) / weight for case in CASES} if weight else None
    return dict(cases=cases, lines=lines, payouts=payouts, by_class=by_class, vc=vc, blend=blend,
                pct_before=[x["before"] / fd_before for x in lines],
                pct_after=[x["shares"] / fd_after for x in lines],
                total_pref=sum(x["pref"] for x in lines))


# --------------------------------------------------------------------------------------------------
# Cells and look
# --------------------------------------------------------------------------------------------------

def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, col, value=None, *, bold=False, fill=None, fmt=None, wrap=True, link=False, text=False,
        right=False, shrink=False, indent=0):
    """Write one cell in the house look. `text=True` forces a string, so a leading = is never a formula.

    A cell with a number format, or `right=True`, is right aligned with a small indent, so a figure never
    touches the text of the next column. `shrink=True` fits a long text to its cell on the opening tab.
    """
    right = right or fmt is not None
    c = ws.cell(row=row, column=col)
    if value is not None:
        c.value = value
        if text and isinstance(value, str):
            c.data_type = "s"
    c.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=bold, color=C_LINK if link else C_TEXT,
                  underline="single" if link else None)
    if fill:
        c.fill = _fill(fill)
    c.alignment = Alignment(vertical="top", wrap_text=wrap and not shrink, shrink_to_fit=shrink,
                            horizontal="right" if right else ("left" if indent else None),
                            indent=1 if right else indent)
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, col, labels, wrap=True, right=(), fmt=None, indent=()):
    """A header row. `right` lists the positions (0 based) that sit over numbers."""
    for i, label in enumerate(labels):
        c = put(ws, row, col + i, label, bold=True, fill=C_HEADER, wrap=wrap, right=i in right,
                indent=1 if i in indent else 0)
        if fmt and isinstance(label, str) and label.startswith("="):
            c.number_format = fmt


def band(index):
    return C_BAND if index % 2 else None


def widths(ws, values):
    for i, w in enumerate(values, 1):
        ws.column_dimensions[L(i)].width = w


def chips(ws, rng, tones):
    for text, tone in tones.items():
        bg, fg = CHIPS[tone]
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{text}"'],
                                                      fill=_fill(bg), font=Font(color=fg)))


def chip_formula(ws, rng, formula, tone):
    bg, fg = CHIPS[tone]
    ws.conditional_formatting.add(rng, FormulaRule(formula=[formula], fill=_fill(bg), font=Font(color=fg)))


def choice(ws, rng, options, blank=True):
    dv = DataValidation(type="list", formula1='"{}"'.format(",".join(options)), allow_blank=blank)
    dv.add(rng)
    ws.add_data_validation(dv)


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


def q(sheet):
    """A sheet name as it is written in a formula."""
    return f"'{sheet}'" if " " in sheet else sheet


def at(sheet, col, row):
    """An absolute address on another sheet. `col` is a letter."""
    return f"{q(sheet)}!${col}${row}"


def title(ws, row, col, text):
    put(ws, row, col, text, bold=True, wrap=False)


# --------------------------------------------------------------------------------------------------
# The tabs
# --------------------------------------------------------------------------------------------------

def write_inputs(ws, book, inp, cur):
    header(ws, 1, 1, ["Group", "Input", "Value", "Unit", "Class", "Preference", "Interest", "Months", "Cap",
                      "Discount", "Source", "Status", "Note"], right=(2, 5, 6, 7, 8, 9))
    r = 2

    def row_base(group, label, unit, source, status, note, name_input=False):
        b = band(r - 2)
        put(ws, r, 1, group, fill=b)
        put(ws, r, 2, label, fill=C_INPUT if name_input else b, text=True)
        put(ws, r, 4, unit, fill=b)
        for col in range(5, 11):
            put(ws, r, col, fill=b)
        put(ws, r, 11, source, fill=b, text=True)
        put(ws, r, 12, status, fill=b)
        put(ws, r, 13, note, fill=b, text=True)

    for s in inp["specs"]:
        row_base(s["group"], s["label"], s["unit"], s["source"], s["status"], s["note"])
        put(ws, r, 3, s["value"], fill=C_INPUT, fmt=FMT.get(s["kind"]), right=True)
        if s["kind"] == "yesno":
            choice(ws, f"C{r}", ("yes", "no"), blank=False)
        elif s["kind"] == "timing":
            choice(ws, f"C{r}", ("before", "after"), blank=False)
        book["inp"][s["key"]] = at(TAB_INPUTS, "C", r)
        book["inp_row"][s["key"]] = r
        r += 1

    book["exit_rows"] = (r, r + EXIT_SLOTS - 1)
    for i, value in enumerate(inp["exits"]):
        row_base("Exit values", f"Exit value to test {i + 1}", cur, inp["exit_source"], "", inp["exit_note"])
        put(ws, r, 3, value, fill=C_INPUT, fmt=F_MONEY)
        r += 1

    book["holder_rows"] = (r, r + HOLDER_SLOTS - 1)
    for i in range(HOLDER_SLOTS):
        h = inp["holders"][i] if i < len(inp["holders"]) else None
        row_base("Holders before the round", h["name"] if h else None, "shares",
                 h["source"] if h else None, h["status"] if h else None, h["note"] if h else None,
                 name_input=True)
        put(ws, r, 3, h["shares"] if h else None, fill=C_INPUT, fmt=F_SHARES)
        put(ws, r, 5, h["cls"] if h else None, fill=C_INPUT)
        put(ws, r, 6, (h["preference"] or None) if h else None, fill=C_INPUT, fmt=F_MONEY)
        r += 1
    h0, h1 = book["holder_rows"]
    choice(ws, f"E{h0}:E{h1}", IN_CLASSES)

    book["conv_rows"] = (r, r + CONV_SLOTS - 1)
    for i in range(CONV_SLOTS):
        c = inp["convs"][i] if i < len(inp["convs"]) else None
        row_base("Convertibles", c["name"] if c else None, f"{cur}, principal",
                 c["source"] if c else None, c["status"] if c else None, c["note"] if c else None,
                 name_input=True)
        put(ws, r, 3, c["principal"] if c else None, fill=C_INPUT, fmt=F_MONEY)
        put(ws, r, 7, c["interest"] if c else None, fill=C_INPUT, fmt=F_PCT)
        put(ws, r, 8, c["months"] if c else None, fill=C_INPUT, fmt="0")
        put(ws, r, 9, (c["cap"] or None) if c else None, fill=C_INPUT, fmt=F_MONEY)
        put(ws, r, 10, c["discount"] if c else None, fill=C_INPUT, fmt=F_PCT)
        r += 1
    last = book["inp_last"] = r - 1
    chips(ws, f"L2:L{last}", STATUS_TONE)
    choice(ws, f"L2:L{last}", STATUSES)
    widths(ws, [22, 40, 14, 30, 18, 12, 10, 9, 13, 11, 40, 13, 60])
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:M{last}"
    page(ws)


def write_valuation(ws, book, inp):
    I = book["inp"]
    header(ws, 1, 1, ["Method", "Low", "Base", "High", "Weight", "Inputs", "Source", "Status", "Note"],
           right=(1, 2, 3, 4))
    methods = inp["methods"]
    first, last = 2, 1 + len(methods)
    for i, m in enumerate(methods):
        r, b = 2 + i, band(i)
        put(ws, r, 1, m["label"], fill=b)
        if m["key"] == "vc_method":
            for j, case in enumerate(CASES):
                put(ws, r, 2 + j, f"={I['vc_exit_' + case.lower()]}*(1-{I['vc_dilution']})/{I['vc_multiple']}"
                                  f"-{I['new_money']}", fill=b, fmt=F_MONEY)
        else:
            for j, key in enumerate(("low", "base", "high")):
                put(ws, r, 2 + j, m[key], fill=C_INPUT, fmt=F_MONEY)
        put(ws, r, 5, m["weight"], fill=C_INPUT, fmt="0.0")
        put(ws, r, 6, m["inputs"], fill=b, text=True)
        put(ws, r, 7, m["source"], fill=b, text=True)
        put(ws, r, 8, m["status"], fill=b)
        put(ws, r, 9, m["note"], fill=b, text=True)
    used = f"$E${first}:$E${last}*ISNUMBER($C${first}:$C${last})"
    blend, cross, round_row = last + 1, last + 2, last + 3
    put(ws, blend, 1, "Blended range of the methods", bold=True)
    for j in range(3):
        col = L(2 + j)
        put(ws, blend, 2 + j, f'=IF(SUMPRODUCT({used})=0,"",SUMPRODUCT({used}*ISNUMBER({col}${first}:{col}${last})'
                              f"*{col}${first}:{col}${last})/SUMPRODUCT({used}))", bold=True, fmt=F_MONEY)
    put(ws, blend, 5, f"=SUMPRODUCT({used})", fmt="0.0")
    put(ws, blend, 6, "Weighted by the Weight column. A method counts when its Base is filled and its "
                      "weight is above zero.")
    b = band(1)
    put(ws, cross, 1, "Cross-check: implied by the dilution the founders accept", fill=b)
    put(ws, cross, 2, f"={I['new_money']}/{I['dilution_max']}-{I['new_money']}", fill=b, fmt=F_MONEY)
    put(ws, cross, 3, f"={I['new_money']}/(({I['dilution_min']}+{I['dilution_max']})/2)-{I['new_money']}",
        fill=b, fmt=F_MONEY)
    put(ws, cross, 4, f"={I['new_money']}/{I['dilution_min']}-{I['new_money']}", fill=b, fmt=F_MONEY)
    put(ws, cross, 5, fill=b)
    put(ws, cross, 6, "New money divided by the stake it may buy, less the new money. Not in the blend.",
        fill=b)
    for col in (7, 8, 9):
        put(ws, cross, col, fill=b)
    put(ws, round_row, 1, "Used in this round (Inputs)", bold=True)
    for j, case in enumerate(CASES):
        put(ws, round_row, 2 + j, f"={I['pre_' + case.lower()]}", bold=True, fmt=F_MONEY)
    put(ws, round_row, 6, f'=IF(C{blend}="","No method filled yet",IF(AND(C{round_row}>=B{blend},'
                          f'C{round_row}<=D{blend}),"Base inside the blended range",IF(C{round_row}>D{blend},'
                          f'"Base above the blended range","Base below the blended range")))')
    book["val"] = dict(first=first, last=last, blend=blend, cross=cross, round=round_row)
    chips(ws, f"H{first}:H{last}", STATUS_TONE)
    choice(ws, f"H{first}:H{last}", STATUSES)
    widths(ws, [44, 14, 14, 14, 9, 64, 40, 13, 50])
    ws.freeze_panes = "B2"
    page(ws)


def write_cap(ws, book, inp):
    I = book["inp"]
    hi0, hi1 = book["holder_rows"]
    ci0, ci1 = book["conv_rows"]
    h0, h1 = 2, 1 + HOLDER_SLOTS
    c0, c1 = h1 + 1, h1 + CONV_SLOTS
    new, pool, tot = c1 + 1, c1 + 2, c1 + 3
    cap = book["cap"] = dict(h0=h0, h1=h1, c0=c0, c1=c1, new=new, pool=pool, tot=tot, first=h0, last=pool)
    header(ws, 1, 1, ["Holder", "Class", "Shares before", "% before", "Conversion shares", "New shares",
                      "Pool shares", "Shares after", "% after", "Change, pts", "Diluted by"],
           right=range(2, 11), wrap=False)

    # Round arithmetic, conversion and price candidates sit under the table; their rows are fixed first.
    ra_title = tot + 2
    ra_keys = ["pre", "money", "fd_before", "pool_before", "price", "conv", "new", "pool", "fd_after",
               "post", "new_pct", "founders_pct", "pool_pct", "check"]
    ra = {k: ra_title + 2 + i for i, k in enumerate(ra_keys)}
    cv_title = ra_title + 2 + len(ra_keys) + 1
    cv0, cv1 = cv_title + 2, cv_title + 1 + CONV_SLOTS
    cd_title = cv1 + 2
    cd0, cd1 = cd_title + 2, cd_title + 2 + CONV_SLOTS
    case_col = dict(zip(CASES, "CDE"))                       # round arithmetic
    price_col, share_col = dict(zip(CASES, "GIK")), dict(zip(CASES, "HJL"))   # conversion
    plain_col, top_col = dict(zip(CASES, "EGI")), dict(zip(CASES, "FHJ"))     # candidates
    cap.update(ra=ra, case_col=case_col, cv0=cv0, cv1=cv1, cd0=cd0, cd1=cd1, price_col=price_col,
               share_col=share_col, plain_col=plain_col, top_col=top_col)

    def body(r, i, name, cls, before=None, conv=None, new_shares=None, pool_shares=None):
        b = band(i)
        put(ws, r, 1, name, fill=b)
        put(ws, r, 2, cls, fill=b)
        put(ws, r, 3, before, fill=b, fmt=Z_SHARES)
        put(ws, r, 4, f"=IF($C${tot}=0,0,C{r}/$C${tot})", fill=b, fmt=Z_PCT)
        put(ws, r, 5, conv, fill=b, fmt=Z_SHARES)
        put(ws, r, 6, new_shares, fill=b, fmt=Z_SHARES)
        put(ws, r, 7, pool_shares, fill=b, fmt=Z_SHARES)
        put(ws, r, 8, f"=SUM(C{r},E{r}:G{r})", fill=b, fmt=Z_SHARES)
        put(ws, r, 9, f"=IF($H${tot}=0,0,H{r}/$H${tot})", fill=b, fmt=Z_PCT)
        put(ws, r, 10, f"=(I{r}-D{r})*100", fill=b, fmt=Z_POINTS)
        put(ws, r, 11, f'=IF(D{r}=0,"",1-I{r}/D{r})', fill=b, fmt=F_PCT)

    for i in range(HOLDER_SLOTS):
        name, cls, shares = (at(TAB_INPUTS, col, hi0 + i) for col in "BEC")
        body(h0 + i, i, f'=IF({name}="","",{name})',
             f'=IF(OR({cls}="{POOL_CLASSES[0]}",{cls}="{POOL_CLASSES[1]}"),"Option pool",IF({cls}="","",{cls}))',
             before=f"=IF(ISNUMBER({shares}),{shares},0)")
    for j in range(CONV_SLOTS):
        name = at(TAB_INPUTS, "B", ci0 + j)
        body(c0 + j, HOLDER_SLOTS + j, f'=IF({name}="","",{name})',
             f'=IF(E{c0 + j}=0,"","Convertible holders")', conv=f"=${share_col['Base']}${cv0 + j}")
    body(new, LINES - 2, "New investors", "New investors", new_shares=f"=${case_col['Base']}${ra['new']}")
    body(pool, LINES - 1, "New option pool", "Option pool", pool_shares=f"=${case_col['Base']}${ra['pool']}")
    put(ws, tot, 1, "Fully diluted", bold=True)
    for col in (3, 4, 5, 6, 7, 8, 9):
        put(ws, tot, col, f"=SUM({L(col)}{h0}:{L(col)}{pool})", bold=True,
            fmt=F_PCT if col in (4, 9) else F_SHARES)

    # Round arithmetic: one column per case.
    title(ws, ra_title, 1, "Round arithmetic")
    header(ws, ra_title + 1, 1, ["Line", "Unit", "Low", "Base", "High"], right=(2, 3, 4))
    cur = book["cur"]
    target, timing, counted = I["pool_target"], I["pool_timing"], I["conv_in_pre"]
    in_classes = f"{q(TAB_INPUTS)}!$E${hi0}:$E${hi1}"
    in_shares = f"{q(TAB_INPUTS)}!$C${hi0}:$C${hi1}"

    def line(key, label, unit, fmt, formula):
        r, b = ra[key], band(ra_keys.index(key))
        put(ws, r, 1, label, fill=b)
        put(ws, r, 2, unit, fill=b)
        for case in CASES:
            x = case_col[case]
            put(ws, r, 3 + CASES.index(case), formula(case, x), fill=b, fmt=fmt, right=True)

    line("pre", "Pre-money valuation", cur, F_MONEY, lambda case, x: f"={I['pre_' + case.lower()]}")
    line("money", "New money", cur, F_MONEY, lambda case, x: f"={I['new_money']}")
    line("fd_before", "Fully diluted shares before", "shares", F_SHARES, lambda case, x: f"=$C${tot}")
    line("pool_before", "Unallocated pool before", "shares", F_SHARES,
         lambda case, x: f'=SUMIF({in_classes},"Pool unallocated",{in_shares})')
    line("price", "Price per share", cur, F_PRICE,
         lambda case, x: f"=MIN({plain_col[case]}{cd0}:{top_col[case]}{cd1})")
    line("conv", "Conversion shares", "shares", F_SHARES,
         lambda case, x: f"=SUM({share_col[case]}{cv0}:{share_col[case]}{cv1})")
    line("new", "New shares", "shares", F_SHARES,
         lambda case, x: f"=IF({x}{ra['price']}>0,INT(ROUND({x}{ra['money']}/{x}{ra['price']},6)),0)")
    line("pool", "New pool shares", "shares", F_SHARES,
         lambda case, x: f"=MAX(0,ROUND(({target}*({x}{ra['fd_before']}+{x}{ra['conv']}+{x}{ra['new']})"
                         f"-{x}{ra['pool_before']})/(1-{target}),0))")
    line("fd_after", "Fully diluted shares after", "shares", F_SHARES,
         lambda case, x: f"={x}{ra['fd_before']}+{x}{ra['conv']}+{x}{ra['new']}+{x}{ra['pool']}")
    line("post", "Post-money valuation, fully diluted", cur, F_MONEY,
         lambda case, x: f"={x}{ra['price']}*{x}{ra['fd_after']}")
    line("new_pct", "New investors, % after", "% of fully diluted", F_PCT,
         lambda case, x: f"=IF({x}{ra['fd_after']}=0,0,{x}{ra['new']}/{x}{ra['fd_after']})")
    line("founders_pct", "Founders, % after", "% of fully diluted", F_PCT,
         lambda case, x: f'=IF({x}{ra["fd_after"]}=0,0,SUMIF($B${h0}:$B${h1},"Founders",$C${h0}:$C${h1})'
                         f'/{x}{ra["fd_after"]})')
    line("pool_pct", "Unallocated pool, % after", "% of fully diluted", F_PCT,
         lambda case, x: f"=IF({x}{ra['fd_after']}=0,0,({x}{ra['pool_before']}+{x}{ra['pool']})"
                         f"/{x}{ra['fd_after']})")
    line("check", "Price check", "ok or fix", None,
         lambda case, x: f'=IF(ISNUMBER({x}{ra["price"]}),IF({x}{ra["price"]}>0,"ok","fix"),"fix")')

    # Conversion: one row per instrument, the price and the shares in each case.
    title(ws, cv_title, 1, "Conversion of each instrument")
    header(ws, cv_title + 1, 1, ["Instrument", "Balance", "Discount", "Cap price", "Per unit at cap",
                                 "Switch price", "Low price", "Low shares", "Base price", "Base shares",
                                 "High price", "High shares"], right=range(1, 12), wrap=False)
    s0 = f"$C${tot}"
    for j in range(CONV_SLOTS):
        r, b, ir = cv0 + j, band(j), ci0 + j
        name, principal, interest, months, cap_in, discount = (at(TAB_INPUTS, col, ir) for col in "BCGHIJ")
        put(ws, r, 1, f'=IF({name}="","",{name})', fill=b)
        put(ws, r, 2, f"=IF(ISNUMBER({principal}),{principal}*(1+N({interest})*N({months})/12),0)", fill=b,
            fmt=Z_MONEY)
        put(ws, r, 3, f"=N({discount})", fill=b, fmt=Z_PCT)
        put(ws, r, 4, f"=IF(AND(B{r}>0,N({cap_in})>0,{s0}>0),{cap_in}/{s0},0)", fill=b, fmt=Z_PRICE)
        put(ws, r, 5, f"=IF(D{r}>0,1/D{r},0)", fill=b, fmt="0.000000;-0.000000;")
        put(ws, r, 6, f"=IF(D{r}>0,D{r}/(1-C{r}),{BIG:.0E})", fill=b, fmt=F_SWITCH)
        for case in CASES:
            p, n, price = price_col[case], share_col[case], f"${case_col[case]}${ra['price']}"
            put(ws, r, "ABCDEFGHIJKL".index(p) + 1,
                f"=IF($B{r}=0,0,IF($D{r}>0,MIN({price}*(1-$C{r}),$D{r}),{price}*(1-$C{r})))", fill=b,
                fmt=Z_PRICE)
            put(ws, r, "ABCDEFGHIJKL".index(n) + 1, f"=IF({p}{r}>0,INT(ROUND($B{r}/{p}{r},6)),0)", fill=b,
                fmt=Z_SHARES)

    # Price candidates: the price is the lowest of them.
    title(ws, cd_title, 1, "Price per share: the candidates, the lowest holds")
    header(ws, cd_title + 1, 1, ["Candidate", "Switch price", "At the discount", "At the cap", "Low",
                                 "Low, top-up", "Base", "Base, top-up", "High", "High, top-up"],
           right=range(1, 10), wrap=False)
    switch, bal, disc, inv = (f"${col}${cv0}:${col}${cv1}" for col in "FBCE")
    w0 = f'IF({counted}="yes",1,0)'
    w1 = f'IF({counted}="yes",1,{target})'
    for k in range(CONV_SLOTS + 1):
        r, b = cd0 + k, band(k)
        if k == 0:
            put(ws, r, 1, "No instrument at its cap", fill=b)
            put(ws, r, 2, -1, fill=b, fmt=F_SWITCH)
        else:
            put(ws, r, 1, f'=IF(A{cv0 + k - 1}="","Not used","At the cap up to "&A{cv0 + k - 1})', fill=b)
            put(ws, r, 2, f"=F{cv0 + k - 1}", fill=b, fmt=F_SWITCH)
        put(ws, r, 3, f"=SUMPRODUCT(({switch}>B{r})*{bal}/(1-{disc}))", fill=b, fmt=F_MONEY)
        put(ws, r, 4, f"=SUMPRODUCT(({switch}<=B{r})*{bal}*{inv})", fill=b, fmt=F_SHARES)
        for case in CASES:
            x = case_col[case]
            pre, money, fd, ub = (f"${x}${ra[k2]}" for k2 in ("pre", "money", "fd_before", "pool_before"))
            plain = f"({pre}-{w0}*$C{r})/({fd}+{w0}*$D{r})"
            put(ws, r, "ABCDEFGHIJ".index(plain_col[case]) + 1, f"={plain}", fill=b, fmt=F_PRICE)
            put(ws, r, "ABCDEFGHIJ".index(top_col[case]) + 1,
                f'=IF(AND({timing}="before",{target}>0),({pre}*(1-{target})-{target}*{money}-{w1}*$C{r})'
                f"/({fd}-{ub}+{w1}*$D{r}),{plain})", fill=b, fmt=F_PRICE)
    widths(ws, [36, 20, 16, 16, 19, 16, 15, 15, 15, 15, 15, 15])
    ws.freeze_panes = "B2"
    page(ws)


def write_waterfall(ws, book, inp):
    I, cap = book["inp"], book["cap"]
    e0, _ = book["exit_rows"]
    hi0, _ = book["holder_rows"]
    ra, base = cap["ra"], cap["case_col"]["Base"]
    first, last, tot = cap["first"], cap["last"], cap["tot"]
    price_row, seg_row, check_row = tot + 1, tot + 2, tot + 3
    x0 = 10                                                   # first exit column, J
    xcols = [L(x0 + j) for j in range(EXIT_SLOTS)]
    exits = [f"={at(TAB_INPUTS, 'C', e0 + j)}" for j in range(EXIT_SLOTS)]
    header(ws, 1, 1, ["Holder", "Class", "Shares after", "Paid in", "Preference", "Ceiling", "No cap",
                      "Point 1", "Point 2"] + exits, right=range(2, 9 + EXIT_SLOTS), fmt=F_MONEY, wrap=False)
    cls_title = check_row + 2
    cls0 = cls_title + 2
    pt_title = cls0 + len(CLASSES) + 2
    pt0 = pt_title + 2
    pt1 = pt0 + 2 * LINES + 1                                 # zero, every point, the far end
    wf = book["wf"] = dict(first=first, last=last, tot=tot, price=price_row, seg=seg_row, check=check_row,
                           cls0=cls0, pt0=pt0, pt1=pt1, xcols=xcols)
    mult, part, capm, senior = I["pref_multiple"], I["participating"], I["participation_cap"], I["senior"]
    pref_new = f"SUM($E${cap['c0']}:$E${cap['new']})"
    pref_old = f"SUM($E${cap['h0']}:$E${cap['h1']})"
    points_t, points_f = f"$B${pt0}:$B${pt1}", f"$C${pt0}:$C${pt1}"

    for i, r in enumerate(range(first, last + 1)):
        b = band(i)
        is_holder, is_conv, is_new = r <= cap["h1"], cap["c0"] <= r <= cap["c1"], r == cap["new"]
        put(ws, r, 1, f"={at(TAB_CAP, 'A', r)}", fill=b)
        put(ws, r, 2, f"={at(TAB_CAP, 'B', r)}", fill=b)
        put(ws, r, 3, f"={at(TAB_CAP, 'H', r)}", fill=b, fmt=Z_SHARES)
        if is_conv:
            put(ws, r, 4, f"=IF(C{r}>0,{at(TAB_CAP, 'B', cap['cv0'] + r - cap['c0'])},0)", fill=b, fmt=Z_MONEY)
        elif is_new:
            put(ws, r, 4, f"=C{r}*{at(TAB_CAP, base, ra['price'])}", fill=b, fmt=Z_MONEY)
        else:
            put(ws, r, 4, fill=b, fmt=Z_MONEY)
        if is_holder:
            put(ws, r, 5, f"=N({at(TAB_INPUTS, 'F', hi0 + r - cap['h0'])})", fill=b, fmt=Z_MONEY)
            put(ws, r, 6, f"=E{r}", fill=b, fmt=Z_MONEY)
            put(ws, r, 7, 0, fill=b, fmt="0;-0;")
        elif is_conv or is_new:
            put(ws, r, 5, f"={mult}*D{r}", fill=b, fmt=Z_MONEY)
            put(ws, r, 6, f'=IF(AND({part}="yes",{capm}>0),MAX({capm}*D{r},E{r}),E{r})', fill=b, fmt=Z_MONEY)
            put(ws, r, 7, f'=IF(AND({part}="yes",{capm}=0),1,0)', fill=b, fmt="0;-0;")
        else:
            put(ws, r, 5, 0, fill=b, fmt=Z_MONEY)
            put(ws, r, 6, 0, fill=b, fmt=Z_MONEY)
            put(ws, r, 7, 0, fill=b, fmt="0;-0;")
        put(ws, r, 8, f"=IF(OR(C{r}=0,G{r}=1),0,(F{r}-E{r})/C{r})", fill=b, fmt=Z_PRICE)
        put(ws, r, 9, f"=IF(OR(C{r}=0,G{r}=1),0,F{r}/C{r})", fill=b, fmt=Z_PRICE)
        if is_holder:
            under = (f'IF({senior}="yes",IF({pref_old}=0,0,MAX(0,MIN({{x}}$1-{pref_new},{pref_old}))'
                     f"*$E{r}/{pref_old}),{{x}}$1*$E{r}/$E${tot})")
        elif is_conv or is_new:
            under = (f'IF({senior}="yes",IF({pref_new}=0,0,MIN({{x}}$1,{pref_new})*$E{r}/{pref_new}),'
                     f"{{x}}$1*$E{r}/$E${tot})")
        else:
            under = "0"
        for x in xcols:
            put(ws, r, "ABCDEFGHIJKLMNOPQRSTUVWXYZ".index(x) + 1,
                f'=IF($C{r}=0,"",IF({x}$1<$E${tot},{under.format(x=x)},$C{r}*{x}${price_row}+$G{r}*$E{r}'
                f"+(1-$G{r})*MAX(0,MIN($E{r},$F{r}-$C{r}*{x}${price_row}))))", fill=b, fmt=F_MONEY)

    put(ws, tot, 1, "Total", bold=True)
    for col in (3, 4, 5):
        put(ws, tot, col, f"=SUM({L(col)}{first}:{L(col)}{last})", bold=True,
            fmt=F_SHARES if col == 3 else F_MONEY)
    put(ws, price_row, 1, "Price per share, as converted", fill=C_BAND)
    put(ws, seg_row, 1, "Conversion point reached")
    put(ws, check_row, 1, "Check: paid out equals the exit value", fill=C_BAND)
    for col in range(2, x0):
        put(ws, price_row, col, fill=C_BAND)
        put(ws, check_row, col, fill=C_BAND)
    for j, x in enumerate(xcols):
        col = x0 + j
        put(ws, tot, col, f"=SUM({x}{first}:{x}{last})", bold=True, fmt=F_MONEY)
        seg = f"{x}${seg_row}"
        put(ws, price_row, col,
            f"=IF({x}$1<=$E${tot},0,INDEX({points_t},{seg})+({x}$1-INDEX({points_f},{seg}))"
            f"*(INDEX({points_t},{seg}+1)-INDEX({points_t},{seg}))"
            f"/(INDEX({points_f},{seg}+1)-INDEX({points_f},{seg})))", fill=C_BAND, fmt=F_PRICE)
        put(ws, seg_row, col, f"=IF({x}$1<=$E${tot},0,MATCH({x}$1,{points_f},1))", fmt="0")
        put(ws, check_row, col, f'=IF(ABS({x}{tot}-{x}$1)<=0.000001*MAX(1,{x}$1),"ok","fix")', fill=C_BAND,
            right=True)

    # By holder class.
    title(ws, cls_title, 1, "Proceeds by holder class")
    header(ws, cls_title + 1, 1, ["Holder class"] + [""] * 8 + [f"={x}$1" for x in xcols],
           right=range(9, 9 + EXIT_SLOTS), fmt=F_MONEY)
    for i, cls in enumerate(CLASSES):
        r, b = cls0 + i, band(i)
        put(ws, r, 1, cls, fill=b)
        for col in range(2, x0):
            put(ws, r, col, fill=b)
        for j, x in enumerate(xcols):
            put(ws, r, x0 + j, f"=SUMIF($B${first}:$B${last},$A{r},{x}${first}:{x}${last})", fill=b,
                fmt=F_MONEY)

    # Conversion points: the prices per share at which a holder's payout changes shape.
    title(ws, pt_title, 1, "Conversion points: total paid out at each price per share")
    header(ws, pt_title + 1, 1, ["Point", "Price per share", "Total paid out"], right=(1, 2))
    n, p, qq, u = (f"${col}${first}:${col}${last}" for col in "CEFG")
    for k, r in enumerate(range(pt0, pt1 + 1)):
        b = band(k)
        put(ws, r, 1, k, fill=b, fmt="0")
        if r == pt0:
            put(ws, r, 2, 0, fill=b, fmt=F_PRICE)
        elif r == pt1:
            put(ws, r, 2, BIG, fill=b, fmt="0.0E+00")
        else:
            put(ws, r, 2, f"=SMALL($H${first}:$I${last},{k})", fill=b, fmt=F_PRICE)
        y = f"({p}+{qq}-{n}*B{r}-ABS({p}-{qq}+{n}*B{r}))/2"
        put(ws, r, 3, f"=SUMPRODUCT({n}*B{r}+{u}*{p}+(1-{u})*({y}+ABS({y}))/2)", fill=b,
            fmt="0.0E+00" if r == pt1 else F_MONEY)
    widths(ws, [36, 20, 15, 15, 15, 15, 8, 12, 12] + [15] * EXIT_SLOTS)
    ws.freeze_panes = "B2"
    page(ws)


def write_terms(ws, book, inp):
    I, cur = book["inp"], book["cur"]
    header(ws, 1, 1, ["Term", "Our position", "Standard", "Offered", "Class", "Source", "Note", "Open no."],
           right=(7,))
    computed = {
        "amount": f'=FIXED({I["new_money"]},0)&" {cur} of new money"',
        "valuation": f'="Pre-money "&FIXED({I["pre_low"]},0)&" to "&FIXED({I["pre_high"]},0)&" {cur}, '
                     f'fully diluted"',
        "liquidation_preference": f'={I["pref_multiple"]}&"x, "&IF({I["participating"]}="yes","participating"'
                                  f'&IF({I["participation_cap"]}>0," up to "&{I["participation_cap"]}&"x",'
                                  f'""),"non-participating")',
        "option_pool": f'=ROUND({I["pool_target"]}*100,1)&"% unallocated after the round, created "'
                       f'&{I["pool_timing"]}&" the money"',
    }
    rows = inp["terms"]
    first, last = 2, 1 + len(rows) + TERM_SPARE
    for i in range(len(rows) + TERM_SPARE):
        r, b = 2 + i, band(i)
        t = rows[i] if i < len(rows) else None
        put(ws, r, 1, t["label"] if t else None, fill=b)
        if t and not t["position"] and t["key"] in computed:
            put(ws, r, 2, computed[t["key"]], fill=b)
        else:
            put(ws, r, 2, (t["position"] or None) if t else None, fill=b, text=True)
        for col, field in ((3, "standard"), (4, "offered"), (6, "source"), (7, "note")):
            put(ws, r, col, (t[field] or None) if t else None, fill=b, text=True)
        put(ws, r, 5, (t["cls"] or None) if t else None, fill=b)
        put(ws, r, 8, f'=IF(E{r}="RED",COUNTIF(E${first}:E{r},"RED"),IF(E{r}="YELLOW",'
                      f'COUNTIF(E${first}:E${last},"RED")+COUNTIF(E${first}:E{r},"YELLOW"),""))', fill=b,
            fmt="0")
    book["terms"] = dict(first=first, last=last, filled=len(rows))
    chips(ws, f"E{first}:E{last}", CLASS_TONE)
    choice(ws, f"E{first}:E{last}", TERM_CLASSES)
    widths(ws, [44, 44, 44, 44, 10, 36, 50, 10])
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:H{last}"
    page(ws)


def write_closing(ws, book, inp):
    header(ws, 1, 1, ["Phase", "Step", "Owner", "Due", "Status", "Evidence", "Next no."], right=(6,))
    first, last = 2, 1 + CLOSING_ROWS
    rows = inp["closing"]
    live = (f'(B${first}:B${last}<>"")*(E${first}:E${last}<>"done")*(E${first}:E${last}<>"not applicable")')
    key_all = f'((D${first}:D${last}="")*99999+D${first}:D${last}+ROW(D${first}:D${last})/1000)'
    for i in range(CLOSING_ROWS):
        r, b = 2 + i, band(i)
        c = rows[i] if i < len(rows) else None
        put(ws, r, 1, c["phase"] if c else None, fill=b)
        put(ws, r, 2, c["step"] if c else None, fill=b, text=True)
        put(ws, r, 3, (c["owner"] or None) if c else None, fill=b)
        put(ws, r, 4, c["due"] if c else None, fill=b, fmt=F_DATE)
        put(ws, r, 5, c["status"] if c else None, fill=b)
        put(ws, r, 6, (c["evidence"] or None) if c else None, fill=b, text=True)
        put(ws, r, 7, f'=IF(OR(B{r}="",E{r}="done",E{r}="not applicable"),"",SUMPRODUCT({live}*({key_all}'
                      f'<((D{r}="")*99999+D{r}+ROW()/1000)))+1)', fill=b, fmt="0")
    book["closing"] = dict(first=first, last=last, filled=len(rows))
    chips(ws, f"E{first}:E{last}", CLOSING_TONE)
    chip_formula(ws, f"D{first}:D{last}", f'AND(D{first}<>"",D{first}<TODAY(),E{first}<>"done",'
                                         f'E{first}<>"not applicable")', "red")
    choice(ws, f"E{first}:E{last}", CLOSING_STATUSES)
    dv = DataValidation(type="date", operator="greaterThan", formula1="36526", allow_blank=True)
    dv.error, dv.errorTitle = "Type a date, year first: 2027-03-31.", "Due"
    dv.add(f"D{first}:D{last}")
    ws.add_data_validation(dv)
    widths(ws, [16, 76, 16, 12, 14, 50, 10])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{last}"
    page(ws)


def notes_content(cur):
    tabs = [
        (TAB_DASH, "The page people read: the state, the ask and the valuation in Low, Base and High, "
                   "ownership before and after, the option pool, what converts, proceeds at each exit "
                   "value, key terms, open points, next dates. Formulas only."),
        (TAB_INPUTS, "Every figure of the round, typed once, with its source and its status. Yellow "
                     "cells are yours to change. Twelve holder rows and five convertible rows: group "
                     "the small ones."),
        (TAB_VAL, "One row per valuation method with its range, weight, source and status, the blended "
                  "range, the cross-check on dilution and the range the round uses."),
        (TAB_CAP, "Base case, per holder: shares and percent before, conversion shares, new shares, "
                  "pool, after. Under it: the round arithmetic in the three cases, the conversion of "
                  "each instrument, the price candidates."),
        (TAB_WF, "Base case: who gets what at each exit value under the preferences. Under it: "
                 "proceeds by holder class and the conversion points."),
        (TAB_TERMS, "The term sheet as a table: our position, the standard of the model documentation, "
                    "what is offered, the class, the source. The first seven rows show on the opening "
                    "tab."),
        (TAB_CLOSE, "The checklist from signing to money received and registers updated: owner, due, "
                    "status, evidence."),
        (TAB_NOTES, "This tab: what each tab is for, the method, the limits, the colours, the version."),
    ]
    method = [
        ("Fully diluted", "Issued shares, options granted and the unallocated pool. Convertibles are "
                          "not in it before the round."),
        ("Price per share", "Pre-money divided by the shares it counts: fully diluted shares before, "
                            "the new pool when created before the money, the conversion shares when "
                            "Inputs counts them. The count depends on the price, so the tab lists "
                            "every candidate and the lowest holds."),
        ("Conversion", "Balance is principal plus simple interest for the months typed. Conversion "
                       "price is the lower of the round price less the discount and the cap divided by "
                       "the fully diluted shares before. The lower price gives more shares. Shares "
                       "are rounded down."),
        ("Option pool", "New pool shares bring the unallocated pool to the target share of the fully "
                        "diluted shares after the round. Before the money they sit inside the "
                        "pre-money; after the money they dilute everybody."),
        ("Post-money", "Price per share times fully diluted shares after the round."),
        ("Preference", "The multiple times the amount paid: the new money for the new shares, the "
                       "balance converted for conversion shares, the amount typed for earlier "
                       "investors."),
        ("Waterfall, under", "Where the exit value is under the total of the preferences, preference "
                             "holders share it: pro rata, or the new shares first when Inputs ranks "
                             "them ahead."),
        ("Waterfall, above", "Not participating: the greater of the preference and the as-converted "
                             "share. Participating: the preference plus a share of the rest, up to "
                             "the cap, or conversion when that pays more."),
        ("Waterfall, price", "The price per share that makes the payouts add up to the exit value is "
                             "read between the two conversion points around it."),
        ("Waterfall, columns", "Ceiling is the most a holder takes before converting; No cap marks "
                               "participation without a cap; Point 1 and Point 2 are the prices per "
                               "share at which its payout changes shape."),
        ("Blended range", "The average of the methods' Low, Base and High, weighted by Weight. A "
                          "method counts when its Base is filled."),
    ]
    limits = [
        ("Earlier preferences", "Typed as an amount per holder and treated as non-participating. "
                                "Participating earlier classes, several ranks and anti-dilution "
                                "adjustments are not modelled: say so where they exist."),
        ("Cap basis", "A cap is read against the fully diluted shares before the round. An instrument "
                      "whose cap is defined after its own conversion needs its cap restated first."),
        ("Options", "The pool is counted in full and strike prices are ignored, so the proceeds of "
                    "the other holders are slightly understated."),
        ("Exit costs and debt", "An exit value is what reaches the shareholders. Deduct debt and "
                                "transaction costs before typing it."),
        ("Placeholders", "A figure marked assumed with a placeholder source is not a market figure "
                         "and is never quoted."),
    ]
    return tabs, method, limits


def write_notes(ws, book, cfg, inp):
    tabs, method, limits = notes_content(cfg["currency"])
    r = 1

    def block(name, head, rows, start):
        title(ws, start, 1, name)
        header(ws, start + 1, 1, head)
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                put(ws, start + 2 + i, 1 + j, v, fill=band(i), text=isinstance(v, str))
        return start + 2 + len(rows) + 1

    start = r
    r = block("Tabs", ["Tab", "What it is for"], tabs, r)
    for i, (name, _) in enumerate(tabs):
        c = put(ws, start + 2 + i, 1, name, fill=band(i), link=True)
        c.hyperlink = Hyperlink(ref=c.coordinate, location=f"{q(name)}!A1", display=name)
    r = block("Method", ["Step", "How it is computed"], method, r)
    r = block("Limits", ["Not modelled", "What to do"], limits, r)

    start = r
    legend = [
        ("", "Yellow: a value you can change, on Inputs and on Valuation."),
        ("confirmed", "Green chip: confirmed by a named source. Also GREEN on Terms and done on Closing."),
        ("to document", "Amber chip: the source is known, the evidence is not filed yet. Also YELLOW "
                        "on Terms and in progress on Closing."),
        ("assumed", "Red chip: an estimate nobody has confirmed. Also RED on Terms, blocked on "
                    "Closing and a due date in the past."),
        (TAB_INPUTS, "Blue and underlined: a link."),
        ("", "Grey-blue header and banded rows: layout only, no meaning."),
    ]
    r = block("Colour legend", ["Sample", "Meaning"], legend, r)
    ws.cell(row=start + 2, column=1).fill = _fill(C_INPUT)
    chips(ws, f"A{start + 3}:A{start + 5}", STATUS_TONE)
    c = put(ws, start + 6, 1, TAB_INPUTS, fill=band(4), link=True)
    c.hyperlink = Hyperlink(ref=c.coordinate, location=f"{TAB_INPUTS}!A1", display=TAB_INPUTS)

    version = [
        ("Round", cfg["name"]),
        ("Currency", cfg["currency"]),
        ("Model date", cfg["date"].isoformat()),
        ("Jurisdiction", inp["about"]["jurisdiction"]),
        ("Reference standard", inp["about"]["reference_standard"]),
        ("Built with", f"build_round_model.py {VERSION}"),
        ("Reviewed by counsel", "not yet"),
        ("Closed on", "not yet"),
        ("Closing line", "Prepared for review by counsel. Not legal or tax advice."),
    ]
    start = r
    block("Version", ["Field", "Value"], version, r)
    for i, (name, _) in enumerate(version):
        book["notes"][name] = at(TAB_NOTES, "B", start + 2 + i)
        ws.cell(row=start + 2 + i, column=2).alignment = Alignment(vertical="top", wrap_text=True,
                                                                  horizontal="left")
    widths(ws, [30, 120])
    page(ws)


def chart_text(size=900, bold=False):
    return CharacterProperties(latin=DrawingFont(typeface=FONT_NAME), sz=size, b=bold, solidFill=C_TEXT)


def _rich(size=900, bold=False):
    return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text(size, bold)),
                                 endParaRPr=chart_text(size, bold))])


def style_chart(chart, name, value_format):
    run = RegularTextRun(rPr=chart_text(1000, True), t=name)
    chart.title = Title(tx=Text(rich=RichText(p=[Paragraph(
        pPr=ParagraphProperties(defRPr=chart_text(1000, True)), r=[run])])), overlay=False)
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False
        axis.txPr = _rich()
    chart.y_axis.number_format = value_format
    chart.legend.position = "r"
    chart.legend.txPr = _rich()


def place(chart, col0, row0, col1, row1):
    """Anchor a chart from the top left of (col0, row0) to the bottom right of (col1, row1), 1 based."""
    chart.anchor = TwoCellAnchor(editAs="twoCell")
    chart.anchor._from = AnchorMarker(col=col0 - 1, row=row0 - 1)
    chart.anchor.to = AnchorMarker(col=col1, row=row1)


def write_dashboard(ws, book, cfg, inp):
    """The opening tab: blocks on a grid, a blank row and a blank column between them."""
    I, cap, wf, val, terms, closing, notes = (book[k] for k in ("inp", "cap", "wf", "val", "terms",
                                                                 "closing", "notes"))
    cur, ra, case_col = cfg["currency"], cap["ra"], cap["case_col"]
    blocks, dash = [], book["dash"]
    status = f"{TAB_INPUTS}!$L$2:$L${book['inp_last']}"
    term_class = f"{TAB_TERMS}!$E${terms['first']}:$E${terms['last']}"
    term_offer = f"{TAB_TERMS}!$D${terms['first']}:$D${terms['last']}"
    RIGHT = 9                                                  # column I

    def arith(key, case):
        return at(TAB_CAP, case_col[case], ra[key])

    # State and checks.
    put(ws, 1, 1, f'="Round "&{notes["Round"]}&" ({cur}), model dated "&{notes["Model date"]}&": "'
                  f'&COUNTIF({status},"assumed")&" of "&COUNTA({status})&" inputs still assumed, "'
                  f'&COUNTIF({status},"to document")&" to document. Terms offered: "&COUNTA({term_offer})'
                  f'&", of which RED "&COUNTIF({term_class},"RED")&", YELLOW "&COUNTIF({term_class},"YELLOW")'
                  f'&". Closing steps open: "&COUNT({TAB_CLOSE}!$G${closing["first"]}:$G${closing["last"]})&"."',
        bold=True, wrap=False)
    new_pct = arith("new_pct", "Base")
    put(ws, 2, 1,
        f'="Checks: price per share "&{arith("check", "Base")}&", waterfall adds up "'
        f'&IF(COUNTIF({q(TAB_WF)}!${wf["xcols"][0]}${wf["check"]}:${wf["xcols"][-1]}${wf["check"]},"ok")'
        f'={EXIT_SLOTS},"ok","fix")&". "&{at(TAB_VAL, "F", val["round"])}&". The new money buys "'
        f'&ROUND({new_pct}*100,1)&"% in Base, "&IF({new_pct}<{I["dilution_min"]},"under",IF({new_pct}>'
        f'{I["dilution_max"]},"over","inside"))&" what the founders accept. Measured against: "'
        f'&{notes["Reference standard"]}&"."', wrap=False)
    blocks.append(("State", 1, 1, 2, RIGHT + 3))

    # The ask and the valuation.
    top = 4
    title(ws, top, 1, f"The ask and the valuation ({cur})")
    header(ws, top + 1, 1, ["Figure", "Low", "Base", "High"], wrap=False, right=(1, 2, 3))
    figures = [
        ("money", "New money", F_MONEY, lambda c: "=" + arith("money", c)),
        ("pre", "Pre-money valuation", F_MONEY, lambda c: "=" + arith("pre", c)),
        ("post", "Post-money valuation, fully diluted", F_MONEY, lambda c: "=" + arith("post", c)),
        ("price", "Price per share", F_PRICE, lambda c: "=" + arith("price", c)),
        ("new", "New shares", F_SHARES, lambda c: "=" + arith("new", c)),
        ("conv", "Conversion shares", F_SHARES, lambda c: "=" + arith("conv", c)),
        ("pool", "New pool shares", F_SHARES, lambda c: "=" + arith("pool", c)),
        ("new_pct", "New investors, % after", F_PCT, lambda c: "=" + arith("new_pct", c)),
        ("founders_pct", "Founders, % after", F_PCT, lambda c: "=" + arith("founders_pct", c)),
        ("blend", "Blended range of the methods", F_MONEY,
         lambda c: "=" + at(TAB_VAL, "BCD"[CASES.index(c)], val["blend"])),
    ]
    for i, (key, label, fmt, f) in enumerate(figures):
        r, b = top + 2 + i, band(i)
        put(ws, r, 1, label, fill=b, wrap=False)
        for j, case in enumerate(CASES):
            put(ws, r, 2 + j, f(case), fill=b, fmt=fmt, wrap=False)
        dash[key] = {case: f"{'BCD'[j]}{r}" for j, case in enumerate(CASES)}
    end = top + 1 + len(figures)
    blocks.append(("The ask and the valuation", top, 1, end, 4))

    # Ownership before and after, by class.
    own = end + 2
    title(ws, own, 1, "Ownership before and after the round, Base (fully diluted)")
    header(ws, own + 1, 1, ["Holder class", "Before", "After", "Change, pts"], wrap=False,
           right=(1, 2, 3))
    cls_rng = f"{q(TAB_CAP)}!$B${cap['first']}:$B${cap['last']}"
    for i, cls in enumerate(CLASSES):
        r, b = own + 2 + i, band(i)
        put(ws, r, 1, cls, fill=b, wrap=False)
        put(ws, r, 2, f"=SUMIF({cls_rng},$A{r},{q(TAB_CAP)}!$D${cap['first']}:$D${cap['last']})", fill=b,
            fmt=F_PCT, wrap=False)
        put(ws, r, 3, f"=SUMIF({cls_rng},$A{r},{q(TAB_CAP)}!$I${cap['first']}:$I${cap['last']})", fill=b,
            fmt=F_PCT, wrap=False)
        put(ws, r, 4, f"=(C{r}-B{r})*100", fill=b, fmt=F_POINTS, wrap=False)
    own0, own1 = own + 2, own + 1 + len(CLASSES)
    put(ws, own1 + 1, 1, "Fully diluted", bold=True, wrap=False)
    put(ws, own1 + 1, 2, f"=SUM(B{own0}:B{own1})", bold=True, fmt=F_PCT, wrap=False)
    put(ws, own1 + 1, 3, f"=SUM(C{own0}:C{own1})", bold=True, fmt=F_PCT, wrap=False)
    dash["own"] = (own0, own1)
    blocks.append(("Ownership", own, 1, own1 + 1, 4))

    # Option pool.
    pl = own1 + 3
    put(ws, pl, 1, f'="Option pool: target "&ROUND({I["pool_target"]}*100,1)&"% unallocated after the '
                   f'round, created "&{I["pool_timing"]}&" the money"', bold=True, wrap=False)
    header(ws, pl + 1, 1, ["Option pool, Base", "Before", "After"], wrap=False, right=(1, 2))
    hi0, hi1 = book["holder_rows"]
    granted = (f'SUMIF({q(TAB_INPUTS)}!$E${hi0}:$E${hi1},"Options granted",'
               f"{q(TAB_INPUTS)}!$C${hi0}:$C${hi1})")
    ub, np_, fb, fa = (arith(k, "Base") for k in ("pool_before", "pool", "fd_before", "fd_after"))
    pool_rows = [
        ("Options granted, shares", f"={granted}", f"={granted}", F_SHARES),
        ("Unallocated pool, shares", f"={ub}", f"={ub}+{np_}", F_SHARES),
        ("Unallocated pool, % of fully diluted", f"=IF({fb}=0,0,{ub}/{fb})",
         f"={arith('pool_pct', 'Base')}", F_PCT),
    ]
    for i, (label, before, after, fmt) in enumerate(pool_rows):
        r, b = pl + 2 + i, band(i)
        put(ws, r, 1, label, fill=b, wrap=False)
        put(ws, r, 2, before, fill=b, fmt=fmt, wrap=False)
        put(ws, r, 3, after, fill=b, fmt=fmt, wrap=False)
    dash["pool_rows"] = (pl + 2, pl + 1 + len(pool_rows))
    blocks.append(("Option pool", pl, 1, pl + 1 + len(pool_rows), 3))

    # What converts.
    cv = pl + len(pool_rows) + 3
    title(ws, cv, 1, f"What converts, Base ({cur})")
    header(ws, cv + 1, 1, ["Instrument", "Balance", "Price", "Shares", "Decided by"], wrap=False,
           right=(1, 2, 3), indent=(4,))
    price = arith("price", "Base")
    for j in range(CONV_SLOTS):
        r, b, src = cv + 2 + j, band(j), cap["cv0"] + j
        name, bal, disc, capp = (at(TAB_CAP, col, src) for col in "ABCD")
        cprice, cshares = at(TAB_CAP, cap["price_col"]["Base"], src), at(TAB_CAP, cap["share_col"]["Base"], src)
        put(ws, r, 1, f'=IF({name}="","",{name})', fill=b, wrap=False)
        put(ws, r, 2, f'=IF({bal}=0,"",{bal})', fill=b, fmt=F_MONEY, wrap=False)
        put(ws, r, 3, f'=IF({bal}=0,"",{cprice})', fill=b, fmt=F_PRICE, wrap=False)
        put(ws, r, 4, f'=IF({bal}=0,"",{cshares})', fill=b, fmt=F_SHARES, wrap=False)
        put(ws, r, 5, f'=IF({bal}=0,"",IF(AND({capp}>0,{capp}<{price}*(1-{disc})),"cap",'
                      f'IF({disc}>0,"discount","round price")))', fill=b, wrap=False, indent=1)
    dash["conv_rows"] = (cv + 2, cv + 1 + CONV_SLOTS)
    blocks.append(("What converts", cv, 1, cv + 1 + CONV_SLOTS, 5))

    # Proceeds by holder class at each exit value.
    pr = cv + CONV_SLOTS + 3
    title(ws, pr, 1, f"Proceeds by holder class at each exit value, Base ({cur})")
    header(ws, pr + 1, 1, ["Holder class"] + [f"={q(TAB_WF)}!{x}$1" for x in wf["xcols"]], wrap=False,
           right=range(1, 1 + EXIT_SLOTS), fmt=F_MONEY)
    for i, cls in enumerate(CLASSES):
        r, b = pr + 2 + i, band(i)
        put(ws, r, 1, cls, fill=b, wrap=False)
        for j, x in enumerate(wf["xcols"]):
            put(ws, r, 2 + j, f"={q(TAB_WF)}!{x}${wf['cls0'] + i}", fill=b, fmt=F_MONEY, wrap=False)
    pr0, pr1 = pr + 2, pr + 1 + len(CLASSES)
    dash["proceeds"] = (pr0, pr1)
    blocks.append(("Proceeds", pr, 1, pr1, 1 + EXIT_SLOTS))

    # Right side. Key terms against the standard: the first rows of Terms.
    kt, last_col = own, RIGHT + 3
    title(ws, kt, RIGHT, "Key terms against the standard")
    header(ws, kt + 1, RIGHT, ["Term", "Standard", "Offered", "Class"], wrap=False)
    key_terms = 7
    for i in range(key_terms):
        r, b, src = kt + 2 + i, band(i), terms["first"] + i
        for j, col in enumerate("ACDE"):
            cell = at(TAB_TERMS, col, src)
            put(ws, r, RIGHT + j, f'=IF({cell}="","",{cell})', fill=b, shrink=j < 3, wrap=False)
    chips(ws, f"{L(last_col)}{kt + 2}:{L(last_col)}{kt + 1 + key_terms}", CLASS_TONE)
    dash["key_terms"] = (kt + 2, kt + 1 + key_terms)
    blocks.append(("Key terms", kt, RIGHT, kt + 1 + key_terms, last_col))

    # Open points: the RED and YELLOW terms, RED first.
    op = kt + key_terms + 3
    open_rows = 4
    title(ws, op, RIGHT, "Open points: terms to negotiate, RED first")
    header(ws, op + 1, RIGHT, ["Term", "Offered", "Note", "Class"], wrap=False)
    order = f"{TAB_TERMS}!$H${terms['first']}:$H${terms['last']}"
    for k in range(1, open_rows + 1):
        r, b = op + 1 + k, band(k - 1)
        for j, col in enumerate("ADGE"):
            rng = f"{TAB_TERMS}!${col}${terms['first']}:${col}${terms['last']}"
            empty = '"No term classed RED or YELLOW"' if (k == 1 and j == 0) else '""'
            put(ws, r, RIGHT + j, f'=IFERROR(INDEX({rng},MATCH({k},{order},0))&"",{empty})', fill=b,
                shrink=j < 3, wrap=False)
    chips(ws, f"{L(last_col)}{op + 2}:{L(last_col)}{op + 1 + open_rows}", CLASS_TONE)
    dash["open"] = (op + 2, op + 1 + open_rows)
    blocks.append(("Open points", op, RIGHT, op + 1 + open_rows, last_col))

    # Next dates: the open closing steps, earliest due first.
    nd = op + open_rows + 3
    next_rows = 4
    title(ws, nd, RIGHT, "Next dates: open closing steps, earliest first")
    header(ws, nd + 1, RIGHT, ["Step", "Owner", "Due", "Status"], wrap=False, right=(2,))
    order = f"{TAB_CLOSE}!$G${closing['first']}:$G${closing['last']}"
    for k in range(1, next_rows + 1):
        r, b = nd + 1 + k, band(k - 1)
        for j, col in enumerate("BCDE"):
            rng = f"{TAB_CLOSE}!${col}${closing['first']}:${col}${closing['last']}"
            pick = f"INDEX({rng},MATCH({k},{order},0))"
            if col == "D":
                put(ws, r, RIGHT + j, f'=IFERROR(IF({pick}="","no date",{pick}),"")', fill=b, fmt=F_DATE,
                    wrap=False)
            else:
                empty = '"Every step is done"' if (k == 1 and j == 0) else '""'
                put(ws, r, RIGHT + j, f'=IFERROR({pick}&"",{empty})', fill=b, shrink=j < 2, wrap=False)
    due = f"{L(RIGHT + 2)}{nd + 2}"
    chip_formula(ws, f"{due}:{L(RIGHT + 2)}{nd + 1 + next_rows}", f"AND(ISNUMBER({due}),{due}<TODAY())", "red")
    chips(ws, f"{L(last_col)}{nd + 2}:{L(last_col)}{nd + 1 + next_rows}", CLOSING_TONE)
    dash["next"] = (nd + 2, nd + 1 + next_rows)
    blocks.append(("Next dates", nd, RIGHT, nd + 1 + next_rows, last_col))

    # Layout.
    widths(ws, [31] + [13] * EXIT_SLOTS + [2, 40, 24, 30, 11])
    chart2_end = max(pr1 + 3, pr + 11)
    for r in range(1, chart2_end + 1):
        ws.row_dimensions[r].height = 15

    # Chart 1: ownership before and after, one stacked column each.
    bar = BarChart()
    bar.type, bar.grouping, bar.overlap, bar.gapWidth = "col", "percentStacked", 100, 55
    bar.add_data(Reference(ws, min_col=1, max_col=3, min_row=own0, max_row=own1), from_rows=True,
                 titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=2, max_col=3, min_row=own + 1))
    style_chart(bar, "Ownership before and after the round, Base (fully diluted)", "0%")
    for series, colour in zip(bar.series, SERIES_GREYS):
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = "FFFFFF"
        series.graphicalProperties.line.width = 6350
    place(bar, RIGHT, top, last_col, end)
    ws.add_chart(bar)
    blocks.append(("Chart: ownership", top, RIGHT, end, last_col))

    # Chart 2: proceeds by holder class across the exit values.
    line = LineChart()
    line.add_data(Reference(ws, min_col=1, max_col=1 + EXIT_SLOTS, min_row=pr0, max_row=pr1),
                  from_rows=True, titles_from_data=True)
    line.set_categories(Reference(ws, min_col=2, max_col=1 + EXIT_SLOTS, min_row=pr + 1))
    style_chart(line, f"Proceeds by holder class at each exit value, Base ({cur})", "#,##0")
    looks = (("1F2933", None, 28575), ("52606D", "dash", 19050), ("7B8794", "sysDot", 19050),
             ("9AA5B1", "dashDot", 19050), ("52606D", "lgDash", 19050), ("1F2933", "sysDash", 19050))
    for series, (colour, dash_style, width) in zip(line.series, looks):
        series.graphicalProperties.line.solidFill = colour
        series.graphicalProperties.line.width = width
        if dash_style:
            series.graphicalProperties.line.dashStyle = dash_style
        series.marker = Marker(symbol="none")
        series.smooth = False
    place(line, RIGHT, pr, last_col, chart2_end)
    ws.add_chart(line)
    blocks.append(("Chart: proceeds", pr, RIGHT, chart2_end, last_col))

    ws.sheet_view.showGridLines = False
    ws.print_options.gridLines = False
    page(ws, one_page=True)
    book["blocks"] = blocks


# --------------------------------------------------------------------------------------------------
# Build and save
# --------------------------------------------------------------------------------------------------

def build(cfg, data=None):
    """Return (workbook, book). `book` holds the addresses the checks read."""
    inp = resolve_inputs(cfg["currency"], data)
    book = dict(inp={}, inp_row={}, notes={}, dash={}, cur=cfg["currency"], inputs=inp)
    wb = Workbook()
    wb._fonts[0] = Font(name=FONT_NAME, size=FONT_SIZE, family=2, color=C_TEXT)  # the default cell font
    sheets = {}
    for i, name in enumerate(TABS):
        sheets[name] = wb.active if i == 0 else wb.create_sheet()
        sheets[name].title = name
    write_inputs(sheets[TAB_INPUTS], book, inp, cfg["currency"])
    write_valuation(sheets[TAB_VAL], book, inp)
    write_cap(sheets[TAB_CAP], book, inp)
    write_waterfall(sheets[TAB_WF], book, inp)
    write_terms(sheets[TAB_TERMS], book, inp)
    write_closing(sheets[TAB_CLOSE], book, inp)
    write_notes(sheets[TAB_NOTES], book, cfg, inp)
    write_dashboard(sheets[TAB_DASH], book, cfg, inp)
    stamp = dt.datetime.combine(cfg["date"], dt.time(0, 0))
    wb.properties.creator = "build_round_model.py"
    wb.properties.title = f"Funding round: {cfg['name']}"
    wb.properties.created = wb.properties.modified = stamp
    wb.active = 0
    return wb, book


def save(wb, path, stamp):
    """Write the workbook, then rewrite the archive with fixed dates so the same build gives the same bytes."""
    tmp = f"{path}.tmp"
    wb.save(tmp)
    iso = stamp.strftime("%Y-%m-%dT%H:%M:%SZ")
    with zipfile.ZipFile(tmp) as src:
        items = [(info.filename, src.read(info.filename)) for info in src.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as dst:
        for name, payload in items:
            if name == "docProps/core.xml":
                payload = re.sub(rb"(<dcterms:(created|modified)[^>]*>)[^<]*(</dcterms:\2>)",
                                 lambda m: m.group(1) + iso.encode() + m.group(3), payload)
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            dst.writestr(info, payload)
    os.remove(tmp)


def make(out, name="Round A", currency="CHF", data=None, date=None, force=False):
    """Build one workbook on disk. Returns `book`, the addresses the checks read."""
    if not re.match(r"^[A-Za-z]{2,5}$", currency or ""):
        raise ModelError(f"--currency is a short code such as CHF, got {currency!r}")
    name = (name or "").strip()
    if not name or len(name) > 60:
        raise ModelError("--name is the round's name, 1 to 60 characters")
    if not out.lower().endswith(".xlsx"):
        raise ModelError("--out must end in .xlsx")
    if os.path.exists(out) and not force:
        raise ModelError(f"{out} already exists. Pass --force to replace it: everything typed in it "
                         "since (terms, closing dates, sources) would be lost.")
    cfg = dict(name=name, currency=currency.upper(), date=date or dt.date.today())
    wb, book = build(cfg, data)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    save(wb, out, dt.datetime.combine(cfg["date"], dt.time(0, 0)))
    book["cfg"] = cfg
    return book


# --------------------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------------------

def sample_inputs():
    """A made-up round that exercises the model: a cap that bites in Base and not in Low, a discount,
    an earlier preference, a pool top-up. Not market figures."""
    said = dict(source="Founders, planning call, 2027-01-04", status="confirmed")
    closing = default_closing()
    for c, (due, status) in zip(closing, (("2027-01-20", "done"), ("2027-02-05", "in progress"),
                                          ("2027-02-19", "to do"), ("2027-02-12", "to do"),
                                          (None, "to do"), ("2027-02-24", "to do"),
                                          ("2027-02-26", "to do"))):
        c.update(due=due, status=status)
    return {
        "new_money": dict(value=2000000, **said),
        "pre_low": dict(value=7000000, source="Valuation note, 2027-01-04", status="to document"),
        "pre_base": dict(value=8000000, source="Valuation note, 2027-01-04", status="to document"),
        "pre_high": dict(value=10000000, source="Valuation note, 2027-01-04", status="to document"),
        "conv_in_pre": dict(value="yes", **said),
        "pool_target": dict(value=0.10, **said),
        "pool_timing": dict(value="before", **said),
        "pref_multiple": dict(value=1, **said),
        "participating": dict(value="no", **said),
        "participation_cap": dict(value=0, **said),
        "senior": dict(value="no", **said),
        "vc_exit_low": dict(value=60000000, status="assumed"),
        "vc_exit_base": dict(value=90000000, status="assumed"),
        "vc_exit_high": dict(value=150000000, status="assumed"),
        "vc_multiple": dict(value=10, status="assumed"),
        "vc_dilution": dict(value=0.35, status="assumed"),
        "dilution_min": dict(value=0.15, **said),
        "dilution_max": dict(value=0.22, **said),
        "exit_values": [1500000, 4000000, 8000000, 15000000, 40000000, 120000000],
        "holders": [
            dict(name="Founder A", shares=400000, source="Share register, 2027-01-04", status="confirmed",
                 **{"class": "Founders"}),
            dict(name="Founder B", shares=350000, source="Share register, 2027-01-04", status="confirmed",
                 **{"class": "Founders"}),
            dict(name="First employees", shares=50000, source="Share register, 2027-01-04",
                 status="confirmed", **{"class": "Other common"}),
            dict(name="Angel investors", shares=100000, preference=300000,
                 source="Share register and first shareholders agreement, 2027-01-04", status="confirmed",
                 **{"class": "Earlier investors"}),
            dict(name="Options granted", shares=40000, source="Option register, 2027-01-04",
                 status="confirmed", **{"class": "Options granted"}),
            dict(name="Pool not yet granted", shares=60000, source="Option register, 2027-01-04",
                 status="confirmed", **{"class": "Pool unallocated"}),
        ],
        "convertibles": [
            dict(name="Convertible loan 1", principal=200000, interest=0.06, months=12, cap=5000000,
                 discount=0.20, source="Signed loan agreement, sections 2, 3 and annex 1",
                 status="confirmed"),
            dict(name="Convertible loan 2", principal=100000, interest=0, months=6, cap=0, discount=0.15,
                 source="Draft loan agreement, version 2", status="to document"),
        ],
        "valuation": {
            "comparables": dict(low=6000000, base=8500000, high=11000000, weight=2,
                                inputs="Nine seed rounds, same sector and region, last 24 months.",
                                source="Two named databases, read 2027-01-04", status="to document"),
            "scorecard": dict(low=6500000, base=7500000, high=9000000, weight=1,
                              inputs="Median of the nine rounds times our factor score.",
                              status="assumed"),
            "vc_method": dict(weight=1),
        },
        "terms": {
            "liquidation_preference": dict(standard="1x, non-participating", offered="1x, participating, no cap",
                                           source="Investor term sheet, version 1, clause 6", **{"class": "RED"},
                                           note="Ask non-participating, else a cap."),
            "valuation": dict(standard="Fully diluted pre-money", offered="Pre-money 7,000,000",
                              source="Investor term sheet, version 1, clause 3", **{"class": "YELLOW"},
                              note="Inside the range, at its low end."),
            "anti_dilution": dict(position="Broad-based weighted average",
                                  standard="Broad-based weighted average",
                                  offered="Broad-based weighted average",
                                  source="Investor term sheet, version 1, clause 7", **{"class": "GREEN"}),
            "board": dict(position="Founders keep the majority", standard="One seat per lead investor",
                          offered="Two investor seats of five",
                          source="Investor term sheet, version 1, clause 9", **{"class": "YELLOW"},
                          note="Offer one seat and one observer."),
        },
        "closing": [dict(c, due=c["due"] or "") for c in closing],
        "about": dict(jurisdiction="Jurisdiction A", reference_standard="Model documentation A, edition "
                                                                         "and date read"),
    }


def sample_variants():
    def vary(**changes):
        data = sample_inputs()
        for key, value in changes.items():
            if key in ("convertibles", "exit_values", "holders"):
                data[key] = value
            else:
                data[key] = dict(data[key], value=value)
        return data

    return [
        ("placeholders", None),
        ("sample", sample_inputs()),
        ("capped", vary(participating="yes", participation_cap=2, pool_timing="after", conv_in_pre="no",
                        senior="yes")),
        ("participating", vary(participating="yes", conv_in_pre="no", pref_multiple=1.5, senior="yes")),
        ("plain", vary(pool_target=0, convertibles=[], pref_multiple=0)),
    ]


class Checks:
    def __init__(self):
        self.passed, self.failed = 0, []

    def ok(self, condition, message):
        if condition:
            self.passed += 1
        else:
            self.failed.append(message)

    def close(self, a, b, message, tol=1e-6):
        good = isinstance(a, (int, float)) and not isinstance(a, bool) and abs(a - b) <= tol * max(1.0, abs(b))
        self.ok(good, f"{message}: workbook {a!r}, expected {b!r}")


def _rgb(colour):
    return (colour.rgb or "")[-6:] if colour is not None and isinstance(colour.rgb, str) else ""


def check_structure(path, book, ck, tag):
    wb = load_workbook(path)
    ck.ok(tuple(wb.sheetnames) == TABS, f"{tag}: tabs are {wb.sheetnames}")
    dash = wb[TAB_DASH]
    ck.ok(wb.active.title == TAB_DASH, f"{tag}: the opening tab is active")
    ck.ok(dash.sheet_view.showGridLines is False, f"{tag}: gridlines off on the opening tab")
    ck.ok(dash.page_setup.fitToHeight == 1, f"{tag}: the opening tab prints on one page")
    function = re.compile(r"\b(" + "|".join(FORBIDDEN_FUNCTIONS) + r")\(")
    allowed_fills = {"", "000000", C_HEADER, C_BAND, C_INPUT}
    formulas = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if v is None and not c.has_style:
                    continue
                where = f"{tag}/{ws.title}!{c.coordinate}"
                fill = _rgb(c.fill.start_color) if c.fill.fill_type else ""
                ck.ok(fill in allowed_fills, f"{where}: fill {fill}")
                if fill == C_INPUT:
                    ck.ok(ws.title in (TAB_INPUTS, TAB_VAL, TAB_NOTES), f"{where}: an input cell outside Inputs")
                if v is None:
                    continue
                ck.ok(c.font.name == FONT_NAME and c.font.sz == FONT_SIZE, f"{where}: font")
                if isinstance(v, str):
                    ck.ok("\u2014" not in v and "\u2013" not in v, f"{where}: a dash")
                    if c.data_type == "f":
                        formulas += 1
                        ck.ok(not function.search(v), f"{where}: a function not shared by the three suites")
                    else:
                        ck.ok(len(v) <= 260, f"{where}: {len(v)} characters in a cell")
                elif ws.title == TAB_DASH:
                    ck.ok(False, f"{where}: a typed value on the opening tab, {v!r}")
    ck.ok(formulas > 400, f"{tag}: {formulas} formulas")
    ws = wb[TAB_INPUTS]
    ck.ok([c.value for c in ws[1]][:4] == ["Group", "Input", "Value", "Unit"], f"{tag}: Inputs header")
    ck.ok(ws.freeze_panes == "C2" and ws.auto_filter.ref, f"{tag}: Inputs frozen and filtered")
    for r in range(2, book["inp_last"] + 1):
        status, source, value = ws.cell(r, 12).value, ws.cell(r, 11).value, ws.cell(r, 3).value
        if value is not None and ws.cell(r, 1).value != "Exit values":
            ck.ok(status in STATUSES, f"{tag}: Inputs row {r} status {status!r}")
            ck.ok(bool(source), f"{tag}: Inputs row {r} has no source")
    for name in (TAB_VAL, TAB_CAP, TAB_WF, TAB_TERMS, TAB_CLOSE):
        ck.ok(all(c.font.b for c in wb[name][1] if c.value is not None), f"{tag}: {name} header is bold")
    blocks = book["blocks"]
    for i, (na, r0, c0, r1, c1) in enumerate(blocks):
        for nb, s0, d0, s1, d1 in blocks[i + 1:]:
            ck.ok(r1 < s0 or s1 < r0 or c1 < d0 or d1 < c0, f"{tag}: blocks {na} and {nb} overlap")
    with zipfile.ZipFile(path) as z:
        charts = sorted(n for n in z.namelist() if n.startswith("xl/charts/chart"))
        ck.ok(len(charts) == 2, f"{tag}: two charts, found {len(charts)}")
        xml = "".join(z.read(n).decode("utf8") for n in charts)
        ck.ok("barChart" in xml and "lineChart" in xml and xml.count("<ser>") == 2 * len(CLASSES),
              f"{tag}: a stacked column chart and a line chart of {len(CLASSES)} series each")
        styles = z.read("xl/styles.xml").decode("utf8")
        ck.ok('val="Arial"' in styles.split("<fonts", 1)[1].split("</font>", 1)[0], f"{tag}: default font")
        ck.ok(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist()), f"{tag}: archive dates fixed")
    return reference(book["inputs"])


def find_office():
    return shutil.which("soffice") or shutil.which("libreoffice")


def recalculate(path, outdir, fmt="xlsx"):
    """Let LibreOffice open, compute and convert the file. Returns the converted path."""
    exe = find_office()
    if not exe:
        raise ModelError("LibreOffice is not installed: soffice or libreoffice is not on the path")
    os.makedirs(outdir, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="lo-profile-")
    try:
        subprocess.run([exe, f"-env:UserInstallation=file://{profile}", "--headless", "--calc",
                        "--convert-to", fmt, "--outdir", outdir, path],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    out = os.path.join(outdir, os.path.splitext(os.path.basename(path))[0] + "." + fmt)
    if not os.path.exists(out):
        raise ModelError(f"LibreOffice did not write {out}")
    return out


def check_values(path, book, ck, tag, work, ref):
    """Recalculate with LibreOffice and compare with the round computed in Python."""
    inp, cap, wf, dash, val = book["inputs"], book["cap"], book["wf"], book["dash"], book["val"]
    wb = load_workbook(recalculate(path, os.path.join(work, "calc-" + tag)), data_only=True)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    ck.ok(not any(c.value.startswith(e) for e in ERRORS),
                          f"{tag}/{ws.title}!{c.coordinate}: {c.value}")
    cs, ws_, ds, vs = wb[TAB_CAP], wb[TAB_WF], wb[TAB_DASH], wb[TAB_VAL]
    ra = cap["ra"]

    # The three cases: price, shares, post-money, dilution.
    for case in CASES:
        x, want = cap["case_col"][case], ref["cases"][case]
        for key, name in (("price", "price"), ("new", "new"), ("pool", "pool"), ("fd_after", "fd_after"),
                          ("post", "post"), ("new_pct", "new_pct"), ("founders_pct", "founders_pct")):
            ck.close(cs[f"{x}{ra[key]}"].value, want[name], f"{tag} {case} {key}")
        ck.close(cs[f"{x}{ra['conv']}"].value, sum(want["conv_shares"]), f"{tag} {case} conversion shares")
        ck.ok(cs[f"{x}{ra['check']}"].value == "ok", f"{tag} {case}: price check")
        for j in range(len(inp["convs"])):
            r = cap["cv0"] + j
            ck.close(cs[f"{cap['price_col'][case]}{r}"].value, want["conv_prices"][j],
                     f"{tag} {case} conversion price {j + 1}")
            ck.close(cs[f"{cap['share_col'][case]}{r}"].value, want["conv_shares"][j],
                     f"{tag} {case} conversion shares {j + 1}")
        for key in ("price", "post", "new", "conv", "pool", "new_pct", "founders_pct"):
            ck.close(ds[dash[key][case]].value, cs[f"{x}{ra[key]}"].value, f"{tag} opening tab {key} {case}")
        ck.close(vs.cell(2 + [m["key"] for m in inp["methods"]].index("vc_method"), 2 + CASES.index(case)).value,
                 ref["vc"][case], f"{tag} venture capital method {case}")
        if ref["blend"]:
            ck.close(vs.cell(val["blend"], 2 + CASES.index(case)).value, ref["blend"][case],
                     f"{tag} blended {case}")
            ck.close(ds[dash["blend"][case]].value, ref["blend"][case], f"{tag} opening tab blended {case}")

    # The Base cap table, line by line.
    lines = ref["lines"]
    line_rows = ([cap["h0"] + i for i in range(len(inp["holders"]))]
                 + [cap["c0"] + j for j in range(len(inp["convs"]))] + [cap["new"], cap["pool"]])
    for i, (want, r) in enumerate(zip(lines, line_rows)):
        slot_used = want["shares"] > 0 or want["before"] > 0
        ck.close(cs.cell(r, 3).value or 0, want["before"], f"{tag} cap row {r} shares before")
        ck.close(cs.cell(r, 8).value, want["shares"], f"{tag} cap row {r} shares after")
        ck.close(cs.cell(r, 4).value, ref["pct_before"][i], f"{tag} cap row {r} % before")
        ck.close(cs.cell(r, 9).value, ref["pct_after"][i], f"{tag} cap row {r} % after")
        if slot_used:
            ck.ok(cs.cell(r, 2).value == want["cls"], f"{tag} cap row {r} class {cs.cell(r, 2).value!r}")
    for r in sorted(set(range(cap["first"], cap["last"] + 1)) - set(line_rows)):
        ck.close(cs.cell(r, 8).value, 0, f"{tag} empty row {r}")
    ck.close(cs.cell(cap["tot"], 8).value, ref["cases"]["Base"]["fd_after"], f"{tag} fully diluted after")
    ck.close(cs.cell(cap["tot"], 9).value, 1.0, f"{tag} % after adds to one")
    ck.close(cs.cell(cap["tot"], 4).value, 1.0, f"{tag} % before adds to one")

    # The waterfall: every line at every exit value, then the classes.
    ck.close(ws_.cell(wf["tot"], 5).value, ref["total_pref"], f"{tag} total preference")
    shapes = set()
    for j, x in enumerate(wf["xcols"]):
        exit_value = inp["exits"][j]
        ck.close(ws_[f"{x}1"].value, exit_value, f"{tag} exit value {j + 1}")
        ck.close(ws_[f"{x}{wf['tot']}"].value, exit_value, f"{tag} exit {j + 1} paid out in full")
        ck.ok(ws_[f"{x}{wf['check']}"].value == "ok", f"{tag} exit {j + 1} check")
        for want, r in zip(ref["payouts"][j], line_rows):
            ck.close(ws_[f"{x}{r}"].value or 0, want, f"{tag} exit {j + 1} row {r}", tol=2e-6)
        for i, cls in enumerate(CLASSES):
            ck.close(ws_[f"{x}{wf['cls0'] + i}"].value, ref["by_class"][j][cls], f"{tag} exit {j + 1} {cls}",
                     tol=2e-6)
            ck.close(ds.cell(dash["proceeds"][0] + i, 2 + j).value, ref["by_class"][j][cls],
                     f"{tag} opening tab proceeds {j + 1} {cls}", tol=2e-6)
        new_row = lines[-2]
        if exit_value < ref["total_pref"]:
            shapes.add("below")
        elif new_row["shares"] and ref["payouts"][j][-2] > new_row["pref"] * (1 + 1e-9) and not new_row["part"]:
            shapes.add("converted")
        else:
            shapes.add("between")

    # The opening tab reads the same numbers.
    for i, cls in enumerate(CLASSES):
        r = dash["own"][0] + i
        ck.close(ds.cell(r, 2).value, sum(p for p, x in zip(ref["pct_before"], lines) if x["cls"] == cls),
                 f"{tag} opening tab {cls} before")
        ck.close(ds.cell(r, 3).value, sum(p for p, x in zip(ref["pct_after"], lines) if x["cls"] == cls),
                 f"{tag} opening tab {cls} after")
    base = ref["cases"]["Base"]
    for j, c in enumerate(inp["convs"]):
        r = dash["conv_rows"][0] + j
        ck.close(ds.cell(r, 4).value, base["conv_shares"][j], f"{tag} opening tab conversion {j + 1}")
        ck.ok(ds.cell(r, 5).value == base["decided"][j],
              f"{tag} opening tab conversion {j + 1} decided by {ds.cell(r, 5).value!r}, "
              f"expected {base['decided'][j]!r}")
    unallocated = sum(h["shares"] for h in inp["holders"] if h["cls"] == "Pool unallocated")
    ck.close(ds.cell(dash["pool_rows"][0] + 1, 3).value, unallocated + base["pool"], f"{tag} pool after")
    if inp["values"]["pool_target"] > 0 and base["pool"] > 0:
        ck.close(ds.cell(dash["pool_rows"][0] + 2, 3).value, inp["values"]["pool_target"],
                 f"{tag} pool reaches its target", tol=1e-5)

    # Terms and closing lists on the opening tab.
    reds = [t for t in inp["terms"] if t["cls"] == "RED"] + [t for t in inp["terms"] if t["cls"] == "YELLOW"]
    for k in range(dash["open"][1] - dash["open"][0] + 1):
        got = ds.cell(dash["open"][0] + k, 9).value
        want = reds[k]["label"] if k < len(reds) else ("No term classed RED or YELLOW" if k == 0 else None)
        ck.ok((got or None) == want, f"{tag} open point {k + 1}: {got!r}, expected {want!r}")
    live = [(c["due"] or dt.date.max, i, c) for i, c in enumerate(inp["closing"])
            if c["status"] not in ("done", "not applicable")]
    for k, (_, _, c) in enumerate(sorted(live, key=lambda t: t[:2])[:dash["next"][1] - dash["next"][0] + 1]):
        got = ds.cell(dash["next"][0] + k, 9).value
        ck.ok(got == c["step"], f"{tag} next date {k + 1}: {got!r}, expected {c['step']!r}")
    state = ds["A1"].value or ""
    assumed = sum(1 for s in inp["specs"] + inp["holders"] + inp["convs"] if s["status"] == "assumed")
    ck.ok(f": {assumed} of " in state, f"{tag} state line counts {assumed} assumed inputs: {state!r}")
    return dict(shapes=shapes, wb=wb)


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="round-model-selftest-")
    os.makedirs(work, exist_ok=True)
    date = dt.date(2027, 1, 4)
    report, shapes = [], set()
    if with_recalc and not find_office():
        print("LibreOffice is not installed: the recalculation is skipped, structure checks only.")
        with_recalc = False
    try:
        for tag, data in sample_variants():
            path = os.path.join(work, f"funding-round-{tag}.xlsx")
            book = make(path, name=f"Test {tag}", data=json.loads(json.dumps(data)) if data else None,
                        date=date, force=True)
            ref = check_structure(path, book, ck, tag)
            base = ref["cases"]["Base"]
            line = (f"{tag}: Base price {base['price']:.4f}, post-money {base['post']:,.0f}, new shares "
                    f"{base['new']:,}, conversion shares {sum(base['conv_shares']):,} "
                    f"({', '.join(base['decided']) or 'none'}), pool {base['pool']:,}, founders after "
                    f"{base['founders_pct']:.2%} (Python)")
            if data is None:
                statuses = [s["status"] for s in book["inputs"]["specs"]]
                ck.ok(set(statuses) == {"assumed"}, f"{tag}: every placeholder is assumed")
            if with_recalc:
                got = check_values(path, book, ck, tag, work, ref)
                shapes |= got["shapes"]
                cell = book["cap"]["case_col"]["Base"] + str(book["cap"]["ra"]["price"])
                seen = ", ".join(sorted(got["shapes"]))
                line += f"; LibreOffice price {got['wb'][TAB_CAP][cell].value:.4f}, waterfall cases seen: {seen}"
            report.append(line)
        if with_recalc:
            ck.ok({"below", "between", "converted"} <= shapes,
                  f"the waterfall was not checked below, between and above the preference: {sorted(shapes)}")

        # The sample's Base uses the cap for the first loan and the discount for the second; Low does not
        # reach the cap.
        ref = reference(resolve_inputs("CHF", sample_inputs()))
        ck.ok(ref["cases"]["Base"]["decided"] == ["cap", "discount"], "sample Base: cap, then discount")
        ck.ok(ref["cases"]["Low"]["decided"] == ["discount", "discount"], "sample Low: both at the discount")

        # Same arguments, same bytes. An existing file is not replaced without --force.
        a, b = os.path.join(work, "same-a.xlsx"), os.path.join(work, "same-b.xlsx")
        make(a, date=date, data=sample_inputs(), force=True)
        make(b, date=date, data=sample_inputs(), force=True)
        digest = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (a, b)]
        ck.ok(digest[0] == digest[1], "two builds with the same arguments differ")
        try:
            make(a, date=date)
            ck.ok(False, "an existing file was replaced without --force")
        except ModelError:
            ck.ok(True, "")
        bad_inputs = (
            {"new_money": {"value": -1}}, {"nope": {"value": 1}}, {"pool_target": {"value": 2}},
            {"new_money": {"value": 5, "status": "confirmed"}}, {"new_money": {"value": True}},
            {"pre_low": {"value": 5000000}, "pre_base": {"value": 5000000}, "pre_high": {"value": 5000000}},
            {"exit_values": [3, 2, 1, 4, 5, 6]}, {"holders": [{"name": "A", "class": "Nobody", "shares": 1}]},
            {"valuation": {"dcf": {"low": 5, "base": 5, "high": 5}}},
            {"terms": {"board": {"class": "RED"}}},
            {"convertibles": [{"name": "Loan", "principal": 9000000, "discount": 0.5}]},
            {"participating": {"value": "yes"}, "participation_cap": {"value": 0.5}},
        )
        for bad in bad_inputs:
            try:
                resolve_inputs("CHF", bad)
                ck.ok(False, f"bad inputs accepted: {bad}")
            except ModelError:
                ck.ok(True, "")
        filled = template("CHF")
        filled["valuation"] = {"vc_method": {"weight": 1}}
        try:
            resolve_inputs("CHF", filled)
            ck.ok(True, "")
        except ModelError as exc:
            ck.ok(False, f"the template does not load once its empty methods are removed: {exc}")
        source = open(os.path.abspath(__file__), encoding="utf8").read()
        ck.ok("\u2014" not in source and "\u2013" not in source, "a dash in the script")
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)

    for line in report:
        print(line)
    mode = "structure and LibreOffice values" if with_recalc else "structure"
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
        prog="build_round_model.py",
        description="Build the workbook of one financing round: Round at a glance, Inputs, Valuation, "
                    "Cap table after, Waterfall, Terms, Closing, Notes. Every figure is typed once on "
                    "Inputs with its source and status; everything else is a formula.",
        epilog="With no --inputs the values are placeholders marked assumed. The same arguments and "
               "the same --date give the same file.")
    p.add_argument("--out", metavar="PATH.xlsx", help="the workbook to write, funding-round-<name>.xlsx")
    p.add_argument("--name", default="Round A", help='the round\'s name (default "Round A")')
    p.add_argument("--currency", default="CHF", help="currency code of every amount (default CHF)")
    p.add_argument("--inputs", metavar="FILE.json", help="JSON of the inputs; see --template")
    p.add_argument("--date", metavar="YYYY-MM-DD", help="model date written in the workbook (default today)")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--template", action="store_true",
                   help="print the JSON of inputs, to fill and pass back with --inputs")
    p.add_argument("--selftest", action="store_true",
                   help="build placeholder and sample rounds in a temporary folder and check the structure")
    p.add_argument("--recalc", action="store_true",
                   help="with --selftest: also recalculate with LibreOffice and compare every figure with "
                        "an independent calculation")
    p.add_argument("--keep", metavar="DIR", help="with --selftest: keep the built files in DIR")
    p.add_argument("--version", action="version", version=f"build_round_model.py {VERSION}")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.selftest:
            return selftest(with_recalc=args.recalc, keep=args.keep)
        if args.template:
            json.dump(template(args.currency.upper()), sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 0
        if not args.out:
            p.error("--out is required")
        data = None
        if args.inputs:
            try:
                with open(args.inputs, encoding="utf8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError) as exc:
                raise ModelError(f"cannot read --inputs {args.inputs}: {exc}")
            if not isinstance(data, dict):
                raise ModelError("--inputs: a JSON object is needed")
        date = _check_date(args.date, "--date") if args.date else None
        book = make(args.out, name=args.name, currency=args.currency, data=data, date=date, force=args.force)
        inp = book["inputs"]
        rows = inp["specs"] + inp["holders"] + inp["convs"]
        assumed = sum(1 for s in rows if s["status"] == "assumed")
        base = reference_round(inp, "Base")
        print(f"wrote {args.out}: round {book['cfg']['name']} ({book['cfg']['currency']}), "
              f"{assumed} of {len(rows)} inputs still assumed, Base price per share {base['price']:.4f}")
        return 0
    except ModelError as exc:
        sys.stderr.write(f"build_round_model.py: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
