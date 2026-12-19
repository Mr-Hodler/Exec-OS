#!/usr/bin/env python3
"""Build the compliance register workbook of one company.

    python3 build_compliance_register.py --out compliance-register.xlsx --company "Company A"
    python3 build_compliance_register.py --out compliance-register.xlsx --data rows.json
    python3 build_compliance_register.py --template            # the JSON of rows to fill, on stdout
    python3 build_compliance_register.py --update compliance-register.xlsx --data rows.json          # the plan
    python3 build_compliance_register.py --update compliance-register.xlsx --data rows.json --write
    python3 build_compliance_register.py --out demo.xlsx --sample --as-of 2027-01-15
    python3 build_compliance_register.py --selftest            # structure checks, no office suite needed
    python3 build_compliance_register.py --selftest --recalc   # plus a LibreOffice recalculation

Tabs, in this order: Compliance at a glance, Obligations, Evidence, Requests, Incidents, Risks,
Sources watch, Notes.

The script builds the register once. After that rows are written in place with --update, in the typed
columns only, and the file is never rebuilt: people may have edited it. An update finds a row by its
first cell, changes the fields given (an empty string clears one), adds any other row in the first
empty row, and shows the plan before it writes. Each list tab is one table with its
header in row 1 and formulas ready on --rows rows. The opening tab and every Timing, State, Score,
Level and Must know column are formulas: no count is typed anywhere.

"As of" on Notes is TODAY() unless --as-of fixes it. Lead days, the score where each risk level
starts and who must know at each level are values on Notes, with house defaults the legal profile
may replace. The script holds no rule of law: Rule, Article and Due are typed by the skill from the
official source read at run time.

--data is a JSON object: "company", "last_run", "facts" (the company facts on Notes: fact, value,
source) and one list of rows per tab (see --template).
Dates are YYYY-MM-DD; a date with a time is YYYY-MM-DD HH:MM.

Standard library plus openpyxl. The same arguments and the same --date give the same file, byte for
byte. Formulas use functions that Excel, Google Sheets and LibreOffice all have. The script refuses
to overwrite an existing file unless --force.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.chart import BarChart, Reference, Series
    from openpyxl.chart.text import RichText, Text
    from openpyxl.chart.title import Title
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
    from openpyxl.drawing.text import (CharacterProperties, Font as DrawingFont, Paragraph,
                                       ParagraphProperties, RegularTextRun)
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as L
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.properties import PageSetupProperties
except ImportError:  # pragma: no cover
    sys.stderr.write("build_compliance_register.py needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.0.0"

DASH, OBL, EVI, REQ, INC, RISK, SRC, NOTES = ("Compliance at a glance", "Obligations", "Evidence",
                                              "Requests", "Incidents", "Risks", "Sources watch", "Notes")
TABS = (DASH, OBL, EVI, REQ, INC, RISK, SRC, NOTES)
DATA_KEY = {OBL: "obligations", EVI: "evidence", REQ: "requests", INC: "incidents", RISK: "risks",
            SRC: "sources"}

AREAS = ("Company", "Data protection", "Sector and licences", "Money laundering and sanctions",
         "Employment", "Consumer and marketing", "AI", "Security frameworks", "Other")
OBL_STATUS = ("met", "partly", "not met", "not assessed", "not applicable")
REQ_TYPES = ("data subject: access", "data subject: erasure", "data subject: correction",
             "data subject: other", "questionnaire", "NDA request", "preservation notice", "authority",
             "other")
IDENTITY = ("confirmed", "asked", "not needed")
REQ_STATUS = ("open", "waiting on them", "with counsel", "answered", "refused")
INC_TYPES = ("personal data breach", "security incident", "other")
PEOPLE_RISK = ("not assessed", "unlikely", "risk", "high risk")
DECISION = ("to decide", "yes", "no")
INC_STATUS = ("open", "contained", "closed")
RISK_SOURCES = ("contract", "dispute", "threatened dispute", "formal notice", "regulator",
                "gap in the map", "incident", "other")
RISK_STATUS = ("open", "mitigating", "accepted", "closed")
CHANGES = ("none", "changed", "coming", "not verified")
LEVELS = ("Low", "Medium", "High", "Critical")
SEVERITY = (("Negligible", "Handled in normal work. No money, time or name at stake."),
            ("Minor", "A small cost or delay. No outsider notices."),
            ("Moderate", "A cost, a delay or a complaint that management must handle."),
            ("Major", "A large cost, a stopped activity, a regulator or the press involved."),
            ("Severe", "The company, a licence or a director personally at stake."))
LIKELIHOOD = (("Remote", "Would need exceptional circumstances."),
              ("Unlikely", "Could happen, not expected."),
              ("Possible", "Foreseeable. It has happened to companies like this one."),
              ("Likely", "Expected unless something changes."),
              ("Certain", "Already happening or announced."))
# House defaults, the same bands as the strategic risk register so a row passes without rescoring.
LEVEL_FROM = {"Medium": 6, "High": 12, "Critical": 20}
MUST_KNOW = {"Low": "the owner", "Medium": "the owner and the business lead",
             "High": "the approver and counsel",
             "Critical": "the board, counsel and the insurer"}
# The company facts that switch obligations on. Each is answered on Notes with its source and date.
FACTS = (("Entities and seats", "Each company, its legal form and where it is registered."),
         ("Countries of customers and users", "Where the people and companies it serves are."),
         ("Sector and activities", "What it does, in the words a regulator would use."),
         ("Licences and registrations held", "Each one, the authority and the expiry."),
         ("Size", "People, turnover and balance sheet total, for the thresholds read at run time."),
         ("Customers", "Businesses, consumers, public bodies."),
         ("How it sells", "Online, subscription, at a distance, through agents or partners."),
         ("Personal data held", "Whose, which kinds, special kinds, children, roughly how many people."),
         ("Where data sits and who processes it", "Systems, processors and their countries."),
         ("People", "Employees by country, contractors, people working from abroad."),
         ("Money it moves", "Client money held, payments for others, crypto assets, cash."),
         ("Counterparties and goods abroad", "Countries dealt with, goods or software under control."),
         ("AI", "Systems built, bought or embedded, and what each decides or produces."),
         ("Marketing channels", "Mail, calls, cookies and trackers, promotions, endorsements."),
         ("Security commitments", "Frameworks customers ask for and promises made in contracts."),
         ("Public money and listed securities", "Grants, public contracts, listed instruments."))
FACT_SPARE = 8
LEAD_DAYS = 30
ROWS_DEFAULT = 300
LIST_ROWS = 6
CHART_ROWS = 16

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND = "000000", "E3E8EF", "F7F9FB"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
C_GREY, C_ACCENT = "9AA5B1", "1F2933"
FMT_DATE, FMT_TIME, FMT_INT = "yyyy-mm-dd", "yyyy-mm-dd hh:mm", "0"
FORBIDDEN = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY", "LAMBDA",
             "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY")
ERRORS = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "#NULL!", "Err:")
WORD_TONE = {"met": "green", "partly": "amber", "not met": "red", "not assessed": "amber",
             "late": "red", "due": "amber", "ok": "green", "decide": "amber", "no date": "amber",
             "current": "green", "expiring": "amber", "expired": "red", "missing": "red",
             "changed": "red", "coming": "amber", "not verified": "amber", "none": "green",
             "Low": "green", "Medium": "amber", "High": "red", "Critical": "red"}


class RegisterError(Exception):
    """A problem with the arguments or the data file, reported without a traceback."""


def q(sheet):
    return f"'{sheet}'" if " " in sheet else sheet


# --------------------------------------------------------------------------------------------------
# The list tabs: key, header, width, kind. A kind is text, date, time, int, a tuple of allowed words,
# or a function of the row number that returns a formula (c is the dict key -> "$Letter").
# --------------------------------------------------------------------------------------------------

def _timing(due, live):
    """late, due or ok against As of and the lead days, for the rows that are still live."""
    return (f'IF({due}="","no date",IF({due}<AsOf,"late",IF({due}<=AsOf+LeadDays,"due","ok")))'
            if live is None else
            f'IF({live},IF({due}="","no date",IF({due}<AsOf,"late",IF({due}<=AsOf+LeadDays,"due","ok"))),"")')


def _running(cond, col):
    """A running number on the rows that meet `cond`, so the opening tab can list them by INDEX."""
    return lambda r, c: f'=IF({cond(r, c)},MAX({col(c)}$1:{col(c)}{r - 1})+1,"")'


def columns(tab, n):
    last = n + 1
    if tab == OBL:
        return [
            ("obligation", "Obligation", 34, "text"), ("area", "Area", 22, AREAS),
            ("entity", "Entity", 16, "text"), ("rule", "Rule", 30, "text"),
            ("read_on", "Read on", 11, "date"), ("requires", "Requires", 44, "text"),
            ("owner", "Owner", 16, "text"), ("status", "Status", 13, OBL_STATUS),
            ("evidence", "Evidence", 9, lambda r, c: (
                f'=IF({c["obligation"]}{r}="","",COUNTIFS({EVI}!$B$2:$B${last},{c["obligation"]}{r},'
                f'{EVI}!$H$2:$H${last},"current"))')),
            ("last_check", "Last check", 11, "date"), ("next_check", "Next check", 11, "date"),
            ("timing", "Timing", 9, lambda r, c: "=" + _timing(
                f'{c["next_check"]}{r}',
                f'AND({c["obligation"]}{r}<>"",{c["status"]}{r}<>"not applicable")')),
            ("framework", "Framework", 18, "text"), ("note", "Note", 30, "text"),
            ("due_no", "Due no.", 8, _running(
                lambda r, c: f'OR({c["timing"]}{r}="late",{c["timing"]}{r}="due")',
                lambda c: c["due_no"])),
        ]
    if tab == EVI:
        return [
            ("evidence", "Evidence", 34, "text"), ("obligation", "Obligation", 34, "text"),
            ("proves", "Proves", 40, "text"), ("where", "Where", 30, "text"),
            ("owner", "Owner", 16, "text"), ("dated", "Dated", 11, "date"),
            ("valid_until", "Valid until", 11, "date"),
            ("state", "State", 10, lambda r, c: (
                f'=IF({c["evidence"]}{r}="","",IF({c["where"]}{r}="","missing",'
                f'IF({c["valid_until"]}{r}="","current",IF({c["valid_until"]}{r}<AsOf,"expired",'
                f'IF({c["valid_until"]}{r}<=AsOf+LeadDays,"expiring","current")))))')),
            ("note", "Note", 30, "text"),
        ]
    if tab == REQ:
        live = lambda r, c: (f'AND({c["request"]}{r}<>"",{c["status"]}{r}<>"answered",'
                             f'{c["status"]}{r}<>"refused")')
        due = lambda r, c: f'IF({c["extended_to"]}{r}<>"",{c["extended_to"]}{r},{c["due"]}{r})'
        return [
            ("request", "Request", 30, "text"), ("type", "Type", 22, REQ_TYPES),
            ("from", "From", 18, "text"), ("received", "Received", 11, "date"),
            ("identity", "Identity", 11, IDENTITY), ("rule", "Rule", 30, "text"),
            ("due", "Due", 11, "date"), ("extended_to", "Extended to", 11, "date"),
            ("owner", "Owner", 16, "text"), ("status", "Status", 15, REQ_STATUS),
            ("answered_on", "Answered on", 11, "date"),
            ("days_left", "Days left", 9, lambda r, c: (
                f'=IF({live(r, c)},IF({due(r, c)}="","",{due(r, c)}-AsOf),"")')),
            ("timing", "Timing", 9, lambda r, c: (
                f'=IF({live(r, c)},IF({c["days_left"]}{r}="","no date",IF({c["days_left"]}{r}<0,"late",'
                f'IF({c["days_left"]}{r}<=LeadDays,"due","ok"))),"")')),
            ("note", "Note", 30, "text"),
            ("open_no", "Open no.", 8, _running(lambda r, c: live(r, c), lambda c: c["open_no"])),
        ]
    if tab == INC:
        return [
            ("incident", "Incident", 30, "text"), ("type", "Type", 20, INC_TYPES),
            ("aware_on", "Aware on", 16, "time"), ("what", "What happened", 40, "text"),
            ("data_people", "Data affected", 30, "text"),
            ("people_risk", "Risk to people", 13, PEOPLE_RISK), ("rule", "Rule", 30, "text"),
            ("authority", "Authority", 10, DECISION), ("authority_due", "Authority due", 16, "time"),
            ("authority_told", "Authority told", 16, "time"), ("people", "People", 10, DECISION),
            ("people_told", "People told", 16, "time"), ("others", "Others to tell", 26, "text"),
            ("counsel_told", "Counsel told", 16, "time"), ("status", "Status", 10, INC_STATUS),
            ("timing", "Timing", 9, lambda r, c: (
                f'=IF({c["incident"]}{r}="","",IF({c["status"]}{r}="closed","",'
                f'IF(OR({c["authority"]}{r}="",{c["authority"]}{r}="to decide",{c["people"]}{r}="",'
                f'{c["people"]}{r}="to decide"),"decide",'
                f'IF(AND({c["authority"]}{r}="yes",{c["authority_told"]}{r}=""),'
                f'IF({c["authority_due"]}{r}="","no date",IF({c["authority_due"]}{r}<AsOf,"late","due")),'
                f'IF(AND({c["people"]}{r}="yes",{c["people_told"]}{r}=""),"due","ok")))))')),
            ("next", "Next", 30, "text"),
        ]
    if tab == RISK:
        score = lambda r, c: f'{c["severity"]}{r}*{c["likelihood"]}{r}'
        date = lambda r, c: f'IF({c["deadline"]}{r}<>"",{c["deadline"]}{r},{c["next_review"]}{r})'
        return [
            ("risk", "Risk", 36, "text"), ("source", "Source", 16, RISK_SOURCES),
            ("linked_to", "Linked to", 24, "text"), ("severity", "Severity", 9, "int"),
            ("likelihood", "Likelihood", 11, "int"),
            ("score", "Score", 7, lambda r, c: (
                f'=IF(OR({c["severity"]}{r}="",{c["likelihood"]}{r}=""),"",{score(r, c)})')),
            ("level", "Level", 9, lambda r, c: (
                f'=IF({c["score"]}{r}="","",IF({c["score"]}{r}>=CriticalFrom,"Critical",'
                f'IF({c["score"]}{r}>=HighFrom,"High",IF({c["score"]}{r}>=MediumFrom,"Medium","Low"))))')),
            ("owner", "Owner", 16, "text"), ("mitigation", "Mitigation", 36, "text"),
            ("trigger", "Trigger", 28, "text"),
            ("must_know", "Must know", 30, lambda r, c: (
                f'=IF({c["level"]}{r}="","",IF({c["level"]}{r}="Critical",KnowCritical,'
                f'IF({c["level"]}{r}="High",KnowHigh,IF({c["level"]}{r}="Medium",KnowMedium,KnowLow))))')),
            ("deadline", "Deadline", 11, "date"), ("counsel_told", "Counsel told", 13, "date"),
            ("status", "Status", 11, RISK_STATUS), ("next_review", "Next review", 12, "date"),
            ("timing", "Timing", 9, lambda r, c: "=" + _timing(
                date(r, c), f'AND({c["risk"]}{r}<>"",{c["status"]}{r}<>"closed")')),
            ("note", "Note", 30, "text"),
        ]
    if tab == SRC:
        return [
            ("rule", "Rule", 34, "text"), ("jurisdiction", "Jurisdiction", 14, "text"),
            ("source", "Source", 24, "text"), ("article", "Article", 14, "text"),
            ("status_as_of", "Status as of", 11, "date"), ("read_on", "Read on", 11, "date"),
            ("next_check", "Next check", 11, "date"), ("change", "Change", 12, CHANGES),
            ("what_changed", "What changed", 40, "text"), ("effective", "Effective", 11, "date"),
            ("touches", "Touches", 30, "text"), ("who_looks", "Who looks", 16, "text"),
            ("found_on", "Found on", 11, "date"), ("handled_on", "Handled on", 11, "date"),
            ("timing", "Timing", 11, lambda r, c: (
                f'=IF({c["rule"]}{r}="","",IF({c["change"]}{r}="not verified","not verified",'
                f'{_timing(c["next_check"] + str(r), None)}))')),
            ("open_no", "Open no.", 8, _running(
                lambda r, c: (f'AND(OR({c["change"]}{r}="changed",{c["change"]}{r}="coming"),'
                              f'{c["handled_on"]}{r}="")'),
                lambda c: c["open_no"])),
        ]
    raise KeyError(tab)


def letters(cols):
    return {key: "$" + L(i) for i, (key, _, _, _) in enumerate(cols, 1)}


# --------------------------------------------------------------------------------------------------
# Cells in the house look
# --------------------------------------------------------------------------------------------------

def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, col, value=None, *, bold=False, fill=None, fmt=None, wrap=True, right=False,
        left=False):
    c = ws.cell(row=row, column=col)
    if value is not None:
        c.value = value
    c.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=bold, color=C_TEXT)
    if fill:
        c.fill = _fill(fill)
    c.alignment = Alignment(vertical="top", wrap_text=wrap, indent=1 if right else 0,
                            horizontal="right" if right else "left" if left else None)
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, col, labels, right=()):
    for i, label in enumerate(labels):
        put(ws, row, col + i, label, bold=True, fill=C_HEADER, right=i in right)


def chips(ws, rng, words):
    for word in words:
        if word in WORD_TONE:
            bg, fg = CHIPS[WORD_TONE[word]]
            ws.conditional_formatting.add(rng, CellIsRule(
                operator="equal", formula=[f'"{word}"'], fill=_fill(bg),
                font=Font(color=fg, bold=word == "Critical")))


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


def parse_date(text, kind, what):
    fmt = "%Y-%m-%d %H:%M" if kind == "time" and len(str(text)) > 10 else "%Y-%m-%d"
    try:
        value = dt.datetime.strptime(str(text), fmt)
    except ValueError:
        raise RegisterError(f"{what}: '{text}' is not a date written YYYY-MM-DD"
                            + (" or YYYY-MM-DD HH:MM" if kind == "time" else ""))
    return value if kind == "time" else value.date()


def convert(value, kind, what):
    """A value from the data file as the cell holds it, or a RegisterError that names the cell."""
    if value is None or value == "":
        return None
    if kind in ("date", "time"):
        return parse_date(value, kind, what)
    if kind == "int":
        if value not in (1, 2, 3, 4, 5) or isinstance(value, bool):
            raise RegisterError(f"{what}: {value!r} is not a whole number from 1 to 5")
        return value
    if isinstance(kind, tuple) and value not in kind:
        raise RegisterError(f"{what}: '{value}' is not one of: {', '.join(kind)}")
    if not isinstance(value, str):
        raise RegisterError(f"{what}: {value!r} is not text")
    return value


def as_text(cell):
    """Text read from a document stays text: a leading = never becomes a formula."""
    if isinstance(cell.value, str):
        cell.data_type = "s"
    return cell


def write_list(ws, tab, n, rows):
    cols = columns(tab, n)
    c = letters(cols)
    typed = {key for key, _, _, kind in cols if not callable(kind)}
    if len(rows) > n:
        raise RegisterError(f"{tab}: {len(rows)} rows, room for {n}. Raise --rows.")
    header(ws, 1, 1, [h for _, h, _, _ in cols],
           right=[i for i, (_, _, _, k) in enumerate(cols) if k == "int"])
    for i, (key, head, width, kind) in enumerate(cols, 1):
        ws.column_dimensions[L(i)].width = width
        rng = f"{L(i)}2:{L(i)}{n + 1}"
        if isinstance(kind, tuple):
            dv = DataValidation(type="list", formula1='"' + ",".join(kind) + '"', allow_blank=True)
            dv.error, dv.errorTitle = "Use one of the words of the list.", head
            ws.add_data_validation(dv)
            dv.add(rng)
            chips(ws, rng, kind)
        elif kind == "int":
            dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5",
                                allow_blank=True)
            dv.error, dv.errorTitle = "A whole number from 1 to 5.", head
            ws.add_data_validation(dv)
            dv.add(rng)
        elif callable(kind):
            chips(ws, rng, ("late", "due", "ok", "decide", "no date", "not verified", "current",
                            "expiring", "expired", "missing") + LEVELS)
    ws.conditional_formatting.add(f"A2:{L(len(cols))}{n + 1}", FormulaRule(
        formula=['AND($A2<>"",MOD(ROW(),2)=1)'], fill=_fill(C_BAND)))
    for k in range(n):
        r = k + 2
        row = rows[k] if k < len(rows) else {}
        unknown = set(row) - typed
        if unknown:
            raise RegisterError(f"{tab}, row {k + 1}: unknown or computed field {sorted(unknown)}")
        for i, (key, head, _, kind) in enumerate(cols, 1):
            if callable(kind):
                put(ws, r, i, kind(r, c), wrap=False,
                    fmt=FMT_INT if key in ("evidence", "days_left", "score") or key.endswith("_no")
                    else None)
                continue
            value = convert(row.get(key), kind, f"{tab}, row {k + 1}, {head}")
            if kind in ("date", "time"):
                put(ws, r, i, value, fmt=FMT_TIME if kind == "time" else FMT_DATE, wrap=False, left=True)
            elif kind == "int":
                put(ws, r, i, value, fmt=FMT_INT)
            else:
                as_text(put(ws, r, i, value))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{L(len(cols))}{n + 1}"
    ws.print_title_rows = "1:1"
    page(ws)
    return c


# --------------------------------------------------------------------------------------------------
# Notes: parameters, scale, words, tabs
# --------------------------------------------------------------------------------------------------

def write_notes(ws, wb, cfg):
    header(ws, 1, 1, ["Group", "Item", "Value", "Meaning"])
    rows, names = [], {}

    def add(group, item, value, meaning, name=None, fmt=None):
        rows.append((group, item, value, meaning, fmt))
        if name:
            names[name] = len(rows) + 1

    as_of = cfg["as_of"] if cfg["as_of"] else "=TODAY()"
    add("Parameter", "Company", cfg["company"], "The company or group this register covers.", "Company")
    add("Parameter", "As of", as_of, "Today, by formula. Every Timing and Days left is counted from "
        "it. A fixed date here freezes the register on that day.", "AsOf", FMT_DATE)
    add("Parameter", "Last run", cfg["last_run"], "The date of the latest run of the skill, written "
        "by it at the end of the run. The opening tab counts the law changes found from this date.",
        "LastRun", FMT_DATE)
    add("Parameter", "Lead days", LEAD_DAYS, "A date this close reads due. House default, replaced "
        "by the legal profile.", "LeadDays", FMT_INT)
    for level in LEVELS[1:]:
        add("Level", f"{level} from", LEVEL_FROM[level], f"A score from this value up reads {level}. "
            "House default, the same bands as the strategic risk register.", f"{level}From", FMT_INT)
    for level in LEVELS:
        add("Escalation", f"{level}: must know", MUST_KNOW[level], "Who is told when a risk reaches "
            "this level. A role by default, the names come from the legal profile.", f"Know{level}")
    for i, (label, meaning) in enumerate(SEVERITY, 1):
        add("Severity", i, label, meaning, f"Severity{i}")
    for i, (label, meaning) in enumerate(LIKELIHOOD, 1):
        add("Likelihood", i, label, meaning, f"Likelihood{i}")
    words = [
        (OBL, "met", "Done, with current evidence on Evidence."),
        (OBL, "partly", "Some of it done, or done without evidence."),
        (OBL, "not met", "Required and not done."),
        (OBL, "not assessed", "Applies or may apply, not yet checked."),
        (OBL, "not applicable", "Read and found not to apply. The reason is in Note."),
        ("Timing", "late", "The date has passed."),
        ("Timing", "due", "The date is inside the lead days."),
        ("Timing", "ok", "The date is further away."),
        ("Timing", "decide", "A decision or a date is missing."),
        (EVI, "current", "Filed and valid."), (EVI, "expiring", "Valid until a date inside the lead days."),
        (EVI, "expired", "Valid until a date that has passed."), (EVI, "missing", "No place recorded."),
        (SRC, "none", "Read again, nothing changed."), (SRC, "changed", "The text in force changed."),
        (SRC, "coming", "A change is adopted and takes effect later."),
        (SRC, "not verified", "The source could not be read. Counsel is asked."),
    ]
    for group, item, meaning in words:
        add("Word", item, group, meaning)
    tabs = [
        (DASH, "The state in one page. Every value is a formula on the other tabs."),
        (OBL, "One row per obligation: the rule, what it requires, owner, status, next check."),
        (EVI, "One row per piece of evidence, tied to its obligation by name."),
        (REQ, "Every request that needs an answer by a date."),
        (INC, "Personal data breaches and other incidents, with who must be told and by when."),
        (RISK, "Legal risks, disputes and formal notices, scored and routed."),
        (SRC, "One row per rule the company relies on: the law watch."),
    ]
    for name, meaning in tabs:
        add("Tab", name, "", meaning)
    add("Built with", f"build_compliance_register.py {VERSION}", "",
        "Rows are written in place after the first build. The file is never rebuilt.")
    given = {f["fact"]: f for f in cfg["facts"]}
    extra = [name for name in given if name not in dict(FACTS)]
    if len(extra) > FACT_SPARE:
        raise RegisterError(f"facts: {len(extra)} facts beyond the standard list, room for {FACT_SPARE}")
    fact_first = len(rows) + 2
    for name, hint in FACTS + tuple((name, "") for name in extra) + (("", ""),) * (FACT_SPARE - len(extra)):
        fact = given.get(name, {})
        add("Fact", name, fact.get("value") or None, fact.get("source") or hint)
    names["_facts"] = (fact_first, len(rows) + 1)
    for k, (group, item, value, meaning, fmt) in enumerate(rows):
        r = k + 2
        fill = C_BAND if k % 2 else None
        put(ws, r, 1, group, fill=fill)
        put(ws, r, 2, item, fill=fill).alignment = Alignment(vertical="top", horizontal="left")
        cell = put(ws, r, 3, value, fill=fill, fmt=fmt)
        cell.alignment = Alignment(vertical="top", wrap_text=True, horizontal="left")
        if group == "Fact" or item == "Company":
            as_text(cell)
            as_text(ws.cell(row=r, column=2))
            as_text(ws.cell(row=r, column=4))
        put(ws, r, 4, meaning, fill=fill)
    for name, r in names.items():
        if not name.startswith("_"):
            wb.defined_names[name] = DefinedName(name, attr_text=f"{NOTES}!$C${r}")
    for i, w in enumerate((14, 34, 44, 90), 1):
        ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:D{len(rows) + 1}"
    page(ws)
    return names


# --------------------------------------------------------------------------------------------------
# The opening tab
# --------------------------------------------------------------------------------------------------

def chart_text(size=900, bold=False):
    return CharacterProperties(latin=DrawingFont(typeface=FONT_NAME), sz=size, b=bold, solidFill=C_TEXT)


def write_dashboard(ws, n, cols, facts):
    last = n + 1
    fact = lambda col: f"{NOTES}!${col}${facts[0]}:${col}${facts[1]}"

    def rng(tab, key):
        return f"{q(tab)}!{cols[tab][key]}$2:{cols[tab][key]}${last}"

    def count(tab, key, *words):
        return "+".join(f'COUNTIF({rng(tab, key)},"{w}")' for w in words)

    def pick(tab, key, helper, k, empty='""'):
        cell = f"INDEX({rng(tab, key)},MATCH({k},{rng(tab, helper)},0))"
        return f'=IFERROR(IF({cell}="","",{cell}),{empty})'

    iso = 'YEAR({0})&"-"&RIGHT("0"&MONTH({0}),2)&"-"&RIGHT("0"&DAY({0}),2)'
    live_risk = f'({rng(RISK, "risk")}<>"")*({rng(RISK, "status")}<>"closed")'
    high = f'(({rng(RISK, "level")}="High")+({rng(RISK, "level")}="Critical"))'
    open_change = (f'(({rng(SRC, "change")}="changed")+({rng(SRC, "change")}="coming"))'
                   f'*({rng(SRC, "handled_on")}="")')

    put(ws, 1, 1, (
        f'="Compliance of "&Company&" as of "&{iso.format("AsOf")}&": "&COUNTA({rng(OBL, "obligation")})'
        f'&" obligations, "&({count(OBL, "status", "not met")})&" not met, "'
        f'&({count(OBL, "timing", "late")})&" checks late, "&COUNT({rng(REQ, "open_no")})'
        f'&" requests open, "&SUMPRODUCT({live_risk}*{high})&" risks High or Critical."'),
        bold=True, wrap=False)
    put(ws, 2, 1, (
        f'="Law changes found since the last run ("&IF(LastRun="","no run recorded",{iso.format("LastRun")})'
        f'&"): "&IF(LastRun="",0,COUNTIF({rng(SRC, "found_on")},">="&LastRun))'
        f'&". Still to handle: "&SUMPRODUCT({open_change})&". Company facts not answered: "'
        f'&SUMPRODUCT(({fact("B")}<>"")*({fact("C")}=""))&"."'), wrap=False)

    # Left, top: Needs you.
    top = 4
    header(ws, top, 1, ["Needs you", "Count", "Tab"], right=(1,))
    needs = [
        ("Obligations not met", f'={count(OBL, "status", "not met")}', OBL),
        ("Met with no current evidence",
         f'=SUMPRODUCT(({rng(OBL, "status")}="met")*({rng(OBL, "evidence")}=0))', OBL),
        ("Checks late or due", f'={count(OBL, "timing", "late", "due")}', OBL),
        ("Evidence expired, expiring or missing",
         f'={count(EVI, "state", "expired", "expiring", "missing")}', EVI),
        ("Requests late or due", f'={count(REQ, "timing", "late", "due", "no date")}', REQ),
        ("Incident notices late, due or to decide",
         f'={count(INC, "timing", "late", "due", "decide", "no date")}', INC),
        ("Risks High or Critical", f"=SUMPRODUCT({live_risk}*{high})", RISK),
        ("High or Critical not yet with counsel",
         f'=SUMPRODUCT({live_risk}*{high}*({rng(RISK, "counsel_told")}=""))', RISK),
        ("Risk deadlines and reviews late or due", f'={count(RISK, "timing", "late", "due")}', RISK),
        ("Law changes to handle, sources to re-read",
         f'=SUMPRODUCT({open_change})+{count(SRC, "timing", "late", "not verified")}', SRC),
    ]
    for k, (label, formula, tab) in enumerate(needs):
        r, fill = top + 1 + k, C_BAND if k % 2 else None
        put(ws, r, 1, label, fill=fill, wrap=False)
        put(ws, r, 2, formula, fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 3, tab, fill=fill, wrap=False)
    need_rng = f"B{top + 1}:B{top + len(needs)}"
    for op, tone in (("greaterThan", "red"), ("equal", "green")):
        bg, fg = CHIPS[tone]
        ws.conditional_formatting.add(need_rng, CellIsRule(operator=op, formula=["0"], fill=_fill(bg),
                                                           font=Font(color=fg)))
    band1_end = top + len(needs)

    # Right, top: obligations by area and status.
    header(ws, top, 7, ["Obligations by area", "Met", "Partly", "Not met", "Not assessed", "Open"],
           right=(1, 2, 3, 4, 5))
    for k, area in enumerate(AREAS + ("All",)):
        r, fill, total = top + 1 + k, C_BAND if k % 2 else None, area == "All"
        put(ws, r, 7, area, fill=fill, bold=total, wrap=False)
        for j, status in enumerate(OBL_STATUS[:4]):
            formula = (f"=SUM({L(8 + j)}{top + 1}:{L(8 + j)}{r - 1})" if total else
                       f'=COUNTIFS({rng(OBL, "area")},$G{r},{rng(OBL, "status")},"{status}")')
            put(ws, r, 8 + j, formula, fill=fill, fmt=FMT_INT, right=True, bold=total)
        put(ws, r, 12, f"=SUM(I{r}:K{r})", fill=fill, fmt=FMT_INT, right=True, bold=total)
    area_first, area_last = top + 1, top + len(AREAS)

    # Left, second block: requests open.
    r2 = band1_end + 2
    header(ws, r2, 1, ["Requests open", "Type", "Due", "Days left", "Timing"], right=(3,))
    for k in range(1, LIST_ROWS + 1):
        r, fill = r2 + k, C_BAND if (k - 1) % 2 else None
        put(ws, r, 1, pick(REQ, "request", "open_no", k, '"None open"' if k == 1 else '""'), fill=fill,
            wrap=False)
        put(ws, r, 2, pick(REQ, "type", "open_no", k), fill=fill, wrap=False)
        put(ws, r, 3, (f'=IFERROR(IF(INDEX({rng(REQ, "extended_to")},MATCH({k},{rng(REQ, "open_no")},0))'
                       f'<>"",INDEX({rng(REQ, "extended_to")},MATCH({k},{rng(REQ, "open_no")},0)),'
                       f'IF(INDEX({rng(REQ, "due")},MATCH({k},{rng(REQ, "open_no")},0))="","",'
                       f'INDEX({rng(REQ, "due")},MATCH({k},{rng(REQ, "open_no")},0)))),"")'),
            fill=fill, fmt=FMT_DATE, wrap=False, left=True)
        put(ws, r, 4, pick(REQ, "days_left", "open_no", k), fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 5, pick(REQ, "timing", "open_no", k), fill=fill, wrap=False)
    chips(ws, f"E{r2 + 1}:E{r2 + LIST_ROWS}", ("late", "due", "ok", "no date"))

    # Left, third block: checks late or due.
    r3 = r2 + LIST_ROWS + 2
    header(ws, r3, 1, ["Checks late or due", "Owner", "Next check", "Status", "Timing"])
    for k in range(1, LIST_ROWS + 1):
        r, fill = r3 + k, C_BAND if (k - 1) % 2 else None
        put(ws, r, 1, pick(OBL, "obligation", "due_no", k, '"None due"' if k == 1 else '""'), fill=fill,
            wrap=False)
        put(ws, r, 2, pick(OBL, "owner", "due_no", k), fill=fill, wrap=False)
        put(ws, r, 3, pick(OBL, "next_check", "due_no", k), fill=fill, fmt=FMT_DATE, wrap=False, left=True)
        put(ws, r, 4, pick(OBL, "status", "due_no", k), fill=fill, wrap=False)
        put(ws, r, 5, pick(OBL, "timing", "due_no", k), fill=fill, wrap=False)
    chips(ws, f"D{r3 + 1}:D{r3 + LIST_ROWS}", OBL_STATUS)
    chips(ws, f"E{r3 + 1}:E{r3 + LIST_ROWS}", ("late", "due", "ok", "no date"))

    # Left, fourth block: law changes still to handle.
    r4 = r3 + LIST_ROWS + 2
    header(ws, r4, 1, ["Law changes to handle", "Rule", "From", "Who looks"])
    put(ws, r4, 5, None, fill=C_HEADER)
    for k in range(1, LIST_ROWS + 1):
        r, fill = r4 + k, C_BAND if (k - 1) % 2 else None
        put(ws, r, 1, pick(SRC, "what_changed", "open_no", k, '"None to handle"' if k == 1 else '""'),
            fill=fill, wrap=False)
        put(ws, r, 2, pick(SRC, "rule", "open_no", k), fill=fill, wrap=False)
        put(ws, r, 3, pick(SRC, "effective", "open_no", k), fill=fill, fmt=FMT_DATE, wrap=False, left=True)
        put(ws, r, 4, pick(SRC, "who_looks", "open_no", k), fill=fill, wrap=False)
        put(ws, r, 5, None, fill=fill)

    # Right, bottom: risks by level, with the score where each level starts and who must know.
    rg = r2 + CHART_ROWS + 1
    rl = rg + 7
    end = max(r4 + LIST_ROWS, rl + len(LEVELS))
    header(ws, rl, 7, ["Risks by level", "From score", "Open", "Must know", "", ""], right=(1, 2))
    for k, level in enumerate(LEVELS):
        r, fill = rl + 1 + k, C_BAND if k % 2 else None
        put(ws, r, 7, level, fill=fill, wrap=False)
        put(ws, r, 8, "=1" if level == "Low" else f"={level}From", fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 9, f'=SUMPRODUCT({live_risk}*({rng(RISK, "level")}="{level}"))', fill=fill,
            fmt=FMT_INT, right=True)
        put(ws, r, 10, f"=Know{level}", fill=fill, wrap=False)
        for col in (11, 12):
            put(ws, r, col, None, fill=fill)
    chips(ws, f"G{rl + 1}:G{rl + 4}", LEVELS)

    # Right, above it: the risk grid. Rows are severity 5 to 1, columns likelihood 1 to 5.
    header(ws, rg, 7, ["Severity by likelihood"] + [f'={i}&" "&Likelihood{i}' for i in range(1, 6)],
           right=(1, 2, 3, 4, 5))
    for k, sev in enumerate(range(5, 0, -1)):
        r = rg + 1 + k
        put(ws, r, 7, f'={sev}&" "&Severity{sev}', bold=True, fill=C_HEADER, wrap=False)
        for lik in range(1, 6):
            hit = (f'COUNTIFS({rng(RISK, "severity")},{sev},{rng(RISK, "likelihood")},{lik},'
                   f'{rng(RISK, "status")},"<>closed")')
            put(ws, r, 7 + lik, f'=IF({hit}=0,"",{hit})', fmt=FMT_INT, right=True)
    score = f"VALUE(LEFT($G{rg + 1},1))*VALUE(LEFT(H${rg},1))"
    for level, tone, floor in (("Critical", "red", f"$H${rl + 4}"), ("High", "red", f"$H${rl + 3}"),
                               ("Medium", "amber", f"$H${rl + 2}"), ("Low", "green", "1")):
        bg, fg = CHIPS[tone]
        ws.conditional_formatting.add(f"H{rg + 1}:L{rg + 5}", FormulaRule(
            formula=[f"{score}>={floor}"], fill=_fill(bg), font=Font(color=fg, bold=level == "Critical"),
            stopIfTrue=True))

    for i, w in enumerate((42, 20, 12, 10, 9, 2, 30, 12, 12, 12, 14, 12), 1):
        ws.column_dimensions[L(i)].width = w
    for r in range(1, end + 1):
        ws.row_dimensions[r].height = 15

    # Right, middle: met against open, by area.
    chart = BarChart()
    chart.type, chart.grouping, chart.overlap = "bar", "stacked", 100
    for col, colour in ((8, C_GREY), (12, C_ACCENT)):
        series = Series(Reference(ws, min_col=col, min_row=area_first, max_row=area_last),
                        title_from_data=False, title=ws.cell(row=top, column=col).value)
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
        chart.series.append(series)
    chart.set_categories(Reference(ws, min_col=7, min_row=area_first, max_row=area_last))
    chart.anchor = TwoCellAnchor(editAs="twoCell")
    chart.anchor._from = AnchorMarker(col=6, row=r2 - 1)
    chart.anchor.to = AnchorMarker(col=12, row=rg - 2)
    run = RegularTextRun(rPr=chart_text(1000, True), t="Obligations met and open, by area")
    chart.title = Title(tx=Text(rich=RichText(p=[Paragraph(
        pPr=ParagraphProperties(defRPr=chart_text(1000, True)), r=[run])])), overlay=False)
    body = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text(800)), r=[],
                                 endParaRPr=chart_text(800))])
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False
        axis.txPr = body
    chart.x_axis.scaling.orientation = "maxMin"
    chart.x_axis.tickLblSkip = 1
    chart.y_axis.number_format = "0"
    chart.y_axis.majorUnit = 1
    chart.y_axis.majorGridlines = None
    chart.legend.position = "b"
    chart.legend.txPr = body
    ws.add_chart(chart)

    ws.sheet_view.showGridLines = False
    ws.print_options.gridLines = False
    page(ws, one_page=True)
    return {"needs": (top + 1, len(needs)), "areas": (area_first, area_last + 1), "requests": r2 + 1,
            "checks": r3 + 1, "changes": r4 + 1, "grid": rg + 1, "levels": rl + 1, "end": end}


# --------------------------------------------------------------------------------------------------
# Build, save, sample
# --------------------------------------------------------------------------------------------------

def build(cfg, data):
    wb = Workbook()
    wb.properties.creator = wb.properties.lastModifiedBy = ""
    sheets = {DASH: wb.active}
    wb.active.title = DASH
    for tab in TABS[1:]:
        sheets[tab] = wb.create_sheet(tab)
    names = write_notes(sheets[NOTES], wb, cfg)
    cols = {tab: write_list(sheets[tab], tab, cfg["rows"], data.get(DATA_KEY[tab]) or [])
            for tab in TABS[1:-1]}
    book = write_dashboard(sheets[DASH], cfg["rows"], cols, names["_facts"])
    wb.active = 0
    return wb, book


def save(wb, path, stamp):
    """Write the workbook, then rewrite the archive with fixed dates: same build, same bytes."""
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


def check_facts(data):
    facts = data.get("facts") or []
    for k, f in enumerate(facts):
        if not isinstance(f, dict) or not f.get("fact") or set(f) - {"fact", "value", "source"}:
            raise RegisterError(f"facts, row {k + 1}: needs 'fact', and only 'value' and 'source' beside it")
        for key in ("fact", "value", "source"):
            convert(f.get(key), "text", f"facts, row {k + 1}, {key}")
    return facts


def make(out, company="the company", data=None, rows=ROWS_DEFAULT, as_of=None, date=None, force=False):
    data = dict(data or {})
    if os.path.exists(out) and not force:
        raise RegisterError(f"{out} exists. Rows are added in place, the register is not rebuilt. "
                            "Use --force only to replace it.")
    unknown = set(data) - set(DATA_KEY.values()) - {"company", "last_run", "facts"}
    if unknown:
        raise RegisterError(f"unknown keys in the data: {sorted(unknown)}")
    cfg = {"company": data.get("company") or company, "rows": rows, "facts": check_facts(data),
           "as_of": parse_date(as_of, "date", "--as-of") if as_of else None,
           "last_run": parse_date(data["last_run"], "date", "last_run") if data.get("last_run") else None}
    stamp = dt.datetime.combine(parse_date(date, "date", "--date") if date else dt.date.today(),
                                dt.time())
    wb, book = build(cfg, data)
    save(wb, out, stamp)
    return book


def update(path, data, write=False, date=None):
    """Write rows into an existing register, in place. A row whose first cell matches is changed in the
    fields given, any other row is added in the first empty row. Returns the plan; saves only on write."""
    if not os.path.exists(path):
        raise RegisterError(f"{path} does not exist: build it first with --out")
    unknown = set(data) - set(DATA_KEY.values()) - {"company", "last_run", "facts"}
    if unknown:
        raise RegisterError(f"unknown keys in the data: {sorted(unknown)}")
    wb = load_workbook(path)
    if tuple(wb.sheetnames) != TABS:
        raise RegisterError(f"{path} is not a register built by this script: tabs {wb.sheetnames}")
    plan = []
    for tab in TABS[1:-1]:
        ws = wb[tab]
        n = ws.max_row - 1
        cols = columns(tab, n)
        if [c.value for c in ws[1]][:len(cols)] != [h for _, h, _, _ in cols]:
            raise RegisterError(f"{tab}: the header row was changed, the rows cannot be placed")
        index, free = {}, []
        for r in range(2, n + 2):
            name = ws.cell(row=r, column=1).value
            if name in (None, ""):
                free.append(r)
            else:
                index[name] = r
        typed = {key for key, _, _, kind in cols if not callable(kind)}
        for k, row in enumerate(data.get(DATA_KEY[tab]) or []):
            name = row.get(cols[0][0])
            if not name:
                raise RegisterError(f"{tab}, row {k + 1}: '{cols[0][0]}' is needed to find the row")
            if set(row) - typed:
                raise RegisterError(f"{tab}, row {k + 1}: unknown or computed field {sorted(set(row) - typed)}")
            new = name not in index
            if new:
                if not free:
                    raise RegisterError(f"{tab}: no empty row left of {n}")
                index[name] = free.pop(0)
                plan.append((tab, name, "new row", None, name))
            for i, (key, head, _, kind) in enumerate(cols, 1):
                if key not in row or callable(kind):
                    continue
                value = convert(row[key], kind, f"{tab}, {name}, {head}")
                cell = ws.cell(row=index[name], column=i)
                old = cell.value.date() if isinstance(cell.value, dt.datetime) and kind == "date" else cell.value
                if old != value:
                    if not (new and i == 1):
                        plan.append((tab, name, head, old, value))
                    cell.value = value
                    if kind == "text" or isinstance(kind, tuple):
                        as_text(cell)
    notes = wb[NOTES] if NOTES in wb.sheetnames else None
    fact_rows = [r for r in range(2, notes.max_row + 1) if notes.cell(row=r, column=1).value == "Fact"]
    for f in check_facts(data):
        hit = [r for r in fact_rows if notes.cell(row=r, column=2).value == f["fact"]]
        spare = [r for r in fact_rows if notes.cell(row=r, column=2).value in (None, "")]
        if not hit and not spare:
            raise RegisterError("Notes: no spare row left for a new fact")
        r = (hit or spare)[0]
        for col, key in ((2, "fact"), (3, "value"), (4, "source")):
            if key in f and notes.cell(row=r, column=col).value != (f[key] or None):
                plan.append((NOTES, f["fact"], ("Fact", "Value", "Source")[col - 2],
                             notes.cell(row=r, column=col).value, f[key] or None))
                as_text(notes.cell(row=r, column=col, value=f[key] or None))
    for key, name, kind in (("last_run", "LastRun", "date"), ("company", "Company", "text")):
        if data.get(key):
            cell = wb[NOTES][wb.defined_names[name].attr_text.split("!")[1].replace("$", "")]
            value = convert(data[key], kind, key)
            old = cell.value.date() if isinstance(cell.value, dt.datetime) else cell.value
            if old != value:
                plan.append((NOTES, name, "value", old, value))
                cell.value = value
                as_text(cell)
    if write and plan:
        stamp = dt.datetime.combine(parse_date(date, "date", "--date") if date else dt.date.today(),
                                    dt.time())
        save(wb, path, stamp)
    return plan


def merged(data, patch):
    """The rows after an update, for the self-test's reference figures."""
    out = json.loads(json.dumps(data))
    for key in ("company", "last_run"):
        if patch.get(key):
            out[key] = patch[key]
    for f in patch.get("facts") or []:
        out["facts"] = [g for g in out.get("facts", []) if g["fact"] != f["fact"]] + [f]
    for tab in TABS[1:-1]:
        first = columns(tab, 1)[0][0]
        rows = out.setdefault(DATA_KEY[tab], [])
        for row in patch.get(DATA_KEY[tab]) or []:
            hit = [r for r in rows if r[first] == row[first]]
            target = hit[0] if hit else rows.append({}) or rows[-1]
            target.update(row)
            for k in [k for k, v in target.items() if v == ""]:
                del target[k]
    return out


def template():
    out = {"company": "", "last_run": "YYYY-MM-DD",
           "facts": [{"fact": name, "value": "", "source": ""} for name, _ in FACTS]}
    for tab in TABS[1:-1]:
        out[DATA_KEY[tab]] = [{key: ("|".join(kind) if isinstance(kind, tuple) else
                                     {"date": "YYYY-MM-DD", "time": "YYYY-MM-DD HH:MM",
                                      "int": "1 to 5"}.get(kind, ""))
                               for key, _, _, kind in columns(tab, 1) if not callable(kind)}]
    return out


def sample():
    """Invented rows for the self-test and for a first look. No rule of law is stated in them."""
    rule = "example: article and source, read at run time"
    return {
        "company": "Example Company", "last_run": "2027-01-10",
        "facts": [
            {"fact": "Entities and seats", "value": "One company, one seat", "source": "register, 2026-12-01"},
            {"fact": "Customers", "value": "Businesses and consumers", "source": "founder, 2026-12-01"},
            {"fact": "AI", "value": "A chat assistant in the product", "source": "feature map, 2026-12-01"},
            {"fact": "Loyalty scheme", "value": "Points for purchases", "source": "founder, 2027-01-05"},
        ],
        "obligations": [
            {"obligation": "Hold the yearly general meeting", "area": "Company", "rule": rule,
             "read_on": "2026-12-01", "requires": "Meeting held and minuted", "owner": "Chair",
             "status": "met", "next_check": "2027-06-30"},
            {"obligation": "Keep the record of processing", "area": "Data protection", "rule": rule,
             "read_on": "2026-12-01", "requires": "A current list of what personal data is used for",
             "owner": "Privacy lead", "status": "met", "next_check": "2027-01-05"},
            {"obligation": "Agreement with every processor", "area": "Data protection", "rule": rule,
             "read_on": "2026-12-01", "requires": "A signed agreement before data is passed",
             "owner": "Privacy lead", "status": "partly", "next_check": "2027-02-01"},
            {"obligation": "Screen counterparties against sanctions lists",
             "area": "Money laundering and sanctions", "rule": rule, "requires": "Screening logged",
             "owner": "Finance lead", "status": "not met", "next_check": "2027-03-31"},
            {"obligation": "Written employment terms", "area": "Employment", "rule": rule,
             "requires": "Each employee holds the written terms", "owner": "People lead",
             "status": "met", "next_check": "2027-09-30"},
            {"obligation": "Unsubscribe link in marketing mail", "area": "Consumer and marketing",
             "rule": rule, "requires": "Every mail carries a working link", "owner": "Marketing lead",
             "status": "not assessed"},
            {"obligation": "Tell users they talk to an AI", "area": "AI", "rule": rule,
             "requires": "The notice is shown in the product", "owner": "Product lead",
             "status": "not met", "next_check": "2027-01-20"},
            {"obligation": "Access reviewed every quarter", "area": "Security frameworks", "rule": rule,
             "requires": "A dated review of who can reach what", "owner": "Engineering lead",
             "status": "partly", "next_check": "2026-12-31", "framework": "example control"},
            {"obligation": "Sector licence", "area": "Sector and licences", "rule": rule,
             "requires": "Read and found not to apply", "owner": "Founder", "status": "not applicable",
             "note": "Activity outside the licensed scope, confirmed by counsel"},
        ],
        "evidence": [
            {"evidence": "Minutes of the general meeting", "obligation": "Hold the yearly general meeting",
             "proves": "Held and minuted", "where": "corporate folder", "owner": "Chair",
             "dated": "2026-06-15"},
            {"evidence": "Processor agreement A", "obligation": "Agreement with every processor",
             "proves": "Signed", "where": "contract register", "owner": "Privacy lead",
             "dated": "2026-03-01", "valid_until": "2027-02-01"},
            {"evidence": "Processor agreement B", "obligation": "Agreement with every processor",
             "proves": "Signed", "owner": "Privacy lead"},
            {"evidence": "Signed employment terms", "obligation": "Written employment terms",
             "proves": "On file for each employee", "where": "people folder", "owner": "People lead",
             "dated": "2026-09-01", "valid_until": "2026-12-31"},
        ],
        "requests": [
            {"request": "Access request 1", "type": "data subject: access", "from": "a customer",
             "received": "2027-01-04", "identity": "confirmed", "rule": rule, "due": "2027-02-03",
             "owner": "Privacy lead", "status": "open"},
            {"request": "Erasure request 1", "type": "data subject: erasure", "from": "a former user",
             "received": "2026-12-01", "identity": "asked", "rule": rule, "due": "2027-01-02",
             "extended_to": "2027-01-12", "owner": "Privacy lead", "status": "waiting on them"},
            {"request": "Security questionnaire, customer A", "type": "questionnaire",
             "from": "a customer", "received": "2027-01-10", "identity": "not needed",
             "due": "2027-04-30", "owner": "Engineering lead", "status": "open"},
            {"request": "Access request 0", "type": "data subject: access", "from": "a customer",
             "received": "2026-10-01", "identity": "confirmed", "rule": rule, "due": "2026-10-31",
             "owner": "Privacy lead", "status": "answered", "answered_on": "2026-10-20"},
        ],
        "incidents": [
            {"incident": "Mail sent to the wrong list", "type": "personal data breach",
             "aware_on": "2027-01-14 09:30", "what": "A customer list reached 40 other customers",
             "data_people": "names and mail addresses of 40 people", "people_risk": "risk", "rule": rule,
             "authority": "yes", "authority_due": "2027-01-17 09:30", "people": "to decide",
             "status": "contained"},
            {"incident": "Laptop lost, disk encrypted", "type": "security incident",
             "aware_on": "2026-11-02 08:00", "what": "Lost on a train", "people_risk": "unlikely",
             "authority": "no", "people": "no", "status": "closed"},
        ],
        "risks": [
            {"risk": "Customer A claims a breach of the service levels", "source": "threatened dispute",
             "linked_to": "Customer A agreement", "severity": 4, "likelihood": 3, "owner": "Founder",
             "mitigation": "Counsel reviews the letter", "trigger": "A formal notice arrives",
             "deadline": "2027-01-25", "status": "open"},
            {"risk": "No sanctions screening in place", "source": "gap in the map",
             "linked_to": "Screen counterparties against sanctions lists", "severity": 5,
             "likelihood": 4, "owner": "Finance lead", "mitigation": "Screening before each new contract",
             "trigger": "A new counterparty abroad", "counsel_told": "2027-01-08",
             "status": "mitigating", "next_review": "2027-04-01"},
            {"risk": "Uncapped liability in a supplier contract", "source": "contract",
             "linked_to": "Supplier B agreement", "severity": 3, "likelihood": 2, "owner": "Founder",
             "status": "accepted", "next_review": "2027-06-30"},
            {"risk": "Old notice from a former employee", "source": "formal notice", "severity": 2,
             "likelihood": 2, "owner": "People lead", "status": "closed"},
        ],
        "sources": [
            {"rule": "Data protection: record and processors", "jurisdiction": "example",
             "source": "official consolidated text", "article": "example", "status_as_of": "2026-09-01",
             "read_on": "2026-12-01", "next_check": "2027-12-01", "change": "none"},
            {"rule": "AI: notice to users", "jurisdiction": "example", "source": "official journal",
             "article": "example", "read_on": "2027-01-10", "next_check": "2027-08-01",
             "change": "coming", "what_changed": "The notice duty starts to apply",
             "effective": "2027-08-01", "touches": "Tell users they talk to an AI",
             "who_looks": "Product lead", "found_on": "2027-01-10"},
            {"rule": "Marketing mail", "jurisdiction": "example", "source": "official consolidated text",
             "article": "example", "read_on": "2025-12-01", "next_check": "2026-12-01",
             "change": "none"},
            {"rule": "Sanctions list", "jurisdiction": "example", "source": "official list",
             "change": "not verified"},
            {"rule": "Employment terms", "jurisdiction": "example", "source": "official consolidated text",
             "article": "example", "read_on": "2026-06-01", "next_check": "2027-06-01",
             "change": "changed", "what_changed": "A new item in the written terms",
             "effective": "2026-07-01", "touches": "Written employment terms", "who_looks": "People lead",
             "found_on": "2026-06-01", "handled_on": "2026-06-20"},
        ],
    }


# --------------------------------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------------------------------

class Checks:
    def __init__(self):
        self.passed, self.failed = 0, []

    def ok(self, cond, what):
        if cond:
            self.passed += 1
        else:
            self.failed.append(what)


def check_structure(path, ck, n):
    wb = load_workbook(path)
    ck.ok(tuple(wb.sheetnames) == TABS, f"tabs in order: {wb.sheetnames}")
    ck.ok(wb.active.title == DASH, "the file opens on the opening tab")
    for tab in TABS[1:-1]:
        ws, cols = wb[tab], columns(tab, n)
        ck.ok([c.value for c in ws[1]] == [h for _, h, _, _ in cols], f"{tab}: header in row 1")
        ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref, f"{tab}: frozen and filtered")
        ck.ok(max(len(h) for _, h, _, _ in cols) <= 14, f"{tab}: short headers")
    need = {"Company", "AsOf", "LastRun", "LeadDays", "MediumFrom", "HighFrom", "CriticalFrom",
            "KnowLow", "KnowCritical", "Severity5", "Likelihood5"}
    ck.ok(need <= set(wb.defined_names), "named values on Notes")
    fills, typed_numbers = set(), []
    for ws in wb.worksheets:
        ck.ok(not ws.merged_cells.ranges, f"{ws.title}: no merged cell")
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if c.fill.fill_type == "solid":
                    fills.add(c.fill.start_color.rgb[-6:])
                if v is None:
                    continue
                ck.ok(c.font.name == FONT_NAME and c.font.size == FONT_SIZE, f"{ws.title}!{c.coordinate} font")
                if isinstance(v, str):
                    ck.ok("\u2014" not in v and "\u2013" not in v, f"{ws.title}!{c.coordinate} has a dash")
                    if v.startswith("="):
                        used = set(re.findall(r"([A-Z][A-Z0-9.]+)\(", v))
                        ck.ok(not used & set(FORBIDDEN), f"{ws.title}!{c.coordinate} uses {used & set(FORBIDDEN)}")
                elif ws.title == DASH:
                    typed_numbers.append(c.coordinate)
    ck.ok(fills <= {C_HEADER, C_BAND}, f"static fills are the header and the band only: {fills}")
    ck.ok(not typed_numbers, f"opening tab: no typed number: {typed_numbers}")
    with zipfile.ZipFile(path) as z:
        charts = [name for name in z.namelist() if name.startswith("xl/charts/chart")]
        ck.ok(len(charts) == 1, f"one chart, found {len(charts)}")
        if charts:
            xml = z.read(charts[0]).decode("utf8")
            ck.ok("barChart" in xml and xml.count("<ser>") == 2, "a bar chart of two series")
        ck.ok(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist()), "archive dates fixed")


def reference(data, as_of, lead=LEAD_DAYS):
    """The opening tab's figures computed here, from the rows, to compare with the recalculated file."""
    d = lambda s: dt.datetime.strptime(s[:10], "%Y-%m-%d").date() if s else None

    def timing(date):
        if date is None:
            return "no date"
        return "late" if date < as_of else "due" if date <= as_of + dt.timedelta(days=lead) else "ok"

    ev_state = {}
    for e in data["evidence"]:
        until = d(e.get("valid_until"))
        state = ("missing" if not e.get("where") else "current" if until is None else
                 "expired" if until < as_of else
                 "expiring" if until <= as_of + dt.timedelta(days=lead) else "current")
        ev_state.setdefault(e["obligation"], []).append(state)
    obl = data["obligations"]
    obl_t = [timing(d(o.get("next_check"))) if o["status"] != "not applicable" else "" for o in obl]
    reqs = [r for r in data["requests"] if r["status"] not in ("answered", "refused")]
    req_t = [timing(d(r.get("extended_to") or r.get("due"))) for r in reqs]
    inc_t = []
    for i in data["incidents"]:
        if i["status"] == "closed":
            continue
        if "to decide" in (i.get("authority", ""), i.get("people", "")) or not i.get("authority") \
                or not i.get("people"):
            inc_t.append("decide")
        elif i["authority"] == "yes" and not i.get("authority_told"):
            due = d(i.get("authority_due"))
            inc_t.append("no date" if due is None else "late" if due < as_of else "due")
        else:
            inc_t.append("due" if i["people"] == "yes" and not i.get("people_told") else "ok")

    def level(r):
        s = r["severity"] * r["likelihood"]
        return ("Critical" if s >= LEVEL_FROM["Critical"] else "High" if s >= LEVEL_FROM["High"] else
                "Medium" if s >= LEVEL_FROM["Medium"] else "Low")

    risks = [r for r in data["risks"] if r["status"] != "closed"]
    risk_t = [timing(d(r.get("deadline") or r.get("next_review"))) for r in risks]
    high = [r for r in risks if level(r) in ("High", "Critical")]
    src = data["sources"]
    open_changes = [s for s in src if s["change"] in ("changed", "coming") and not s.get("handled_on")]
    src_t = ["not verified" if s["change"] == "not verified" else timing(d(s.get("next_check")))
             for s in src]
    states = [s for v in ev_state.values() for s in v]
    needs = [
        sum(o["status"] == "not met" for o in obl),
        sum(o["status"] == "met" and "current" not in ev_state.get(o["obligation"], []) for o in obl),
        sum(t in ("late", "due") for t in obl_t),
        sum(s in ("expired", "expiring", "missing") for s in states),
        sum(t in ("late", "due", "no date") for t in req_t),
        sum(t in ("late", "due", "decide", "no date") for t in inc_t),
        len(high), sum(not r.get("counsel_told") for r in high),
        sum(t in ("late", "due") for t in risk_t),
        len(open_changes) + sum(t in ("late", "not verified") for t in src_t),
    ]
    areas = [[sum(o["area"] == a and o["status"] == s for o in obl) for s in OBL_STATUS[:4]]
             for a in AREAS]
    grid = {(r["severity"], r["likelihood"]): 0 for r in risks}
    for r in risks:
        grid[(r["severity"], r["likelihood"])] += 1
    last = d(data.get("last_run"))
    found = sum(1 for s in src if last and d(s.get("found_on")) and d(s["found_on"]) >= last)
    answered = {f["fact"] for f in data.get("facts", []) if f.get("value")}
    asked = {name for name, _ in FACTS} | {f["fact"] for f in data.get("facts", [])}
    return {"needs": needs, "areas": areas, "grid": grid, "obligations": len(obl),
            "law": f"since the last run ({last.isoformat() if last else 'no run recorded'}): {found}. "
                   f"Still to handle: {len(open_changes)}. "
                   f"Company facts not answered: {len(asked - answered)}.",
            "levels": [sum(level(r) == lv for r in risks) for lv in LEVELS],
            "requests": [r["request"] for r in reqs],
            "changes": [s["what_changed"] for s in open_changes],
            "checks": [o["obligation"] for o, t in zip(obl, obl_t) if t in ("late", "due")]}


def find_office():
    return shutil.which("soffice") or shutil.which("libreoffice")


def recalculate(path, outdir, fmt="xlsx"):
    exe = find_office()
    if not exe:
        raise RegisterError("LibreOffice is not installed: soffice or libreoffice is not on the path")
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
        raise RegisterError(f"LibreOffice did not write {out}")
    return out


def check_values(path, book, ck, data, as_of, tag):
    wb = load_workbook(path, data_only=True)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    ck.ok(not c.value.startswith(ERRORS), f"{tag}: {ws.title}!{c.coordinate} = {c.value}")
    ws, ref = wb[DASH], reference(data, as_of)
    num = lambda r, c: ws.cell(row=r, column=c).value or 0
    first, count = book["needs"]
    got = [num(first + k, 2) for k in range(count)]
    ck.ok(got == ref["needs"], f"{tag}: Needs you {got}, expected {ref['needs']}")
    a0, a_all = book["areas"]
    got = [[num(a0 + k, 8 + j) for j in range(4)] for k in range(len(AREAS))]
    ck.ok(got == ref["areas"], f"{tag}: obligations by area {got}, expected {ref['areas']}")
    totals = [sum(col) for col in zip(*ref["areas"])]
    ck.ok([num(a_all, 8 + j) for j in range(4)] == totals, f"{tag}: the All row")
    ck.ok(num(a_all, 12) == sum(totals[1:]), f"{tag}: Open is partly, not met and not assessed")
    got = {(sev, lik): num(book["grid"] + 5 - sev, 7 + lik) for sev in range(1, 6) for lik in range(1, 6)}
    ck.ok({k: v for k, v in got.items() if v} == ref["grid"], f"{tag}: risk grid {got}")
    got = [num(book["levels"] + k, 9) for k in range(4)]
    ck.ok(got == ref["levels"], f"{tag}: risks by level {got}, expected {ref['levels']}")
    for key, col, empty in (("requests", 1, "None open"), ("changes", 1, "None to handle"),
                            ("checks", 1, "None due")):
        got = [ws.cell(row=book[key] + k, column=col).value for k in range(LIST_ROWS)]
        want = (ref[key] or [empty])[:LIST_ROWS]
        ck.ok([g for g in got if g] == want, f"{tag}: list of {key} {got}, expected {want}")
    line = ws["A1"].value or ""
    ck.ok(as_of.isoformat() in line and f"{ref['obligations']} obligations" in line,
          f"{tag}: state line: {line}")
    ck.ok(ref["law"] in (ws["A2"].value or ""), f"{tag}: law line: {ws['A2'].value}, expected {ref['law']}")


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="compliance-register-")
    os.makedirs(work, exist_ok=True)
    as_of, n = dt.date(2027, 1, 15), 40
    args = dict(data=sample(), rows=n, as_of=as_of.isoformat(), date="2027-01-15")
    a, b, empty = (os.path.join(work, name) for name in ("sample-a.xlsx", "sample-b.xlsx", "empty.xlsx"))
    book = make(a, force=True, **args)
    make(b, force=True, **args)
    digest = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    ck.ok(digest(a) == digest(b), "the same arguments give the same bytes")
    try:
        make(a, **args)
        ck.ok(False, "an existing file is not overwritten without --force")
    except RegisterError:
        ck.ok(True, "")
    for bad in ({"obligations": [{"obligation": "x", "status": "fine"}]},
                {"risks": [{"risk": "x", "severity": 7}]}, {"requests": [{"request": "x", "due": "soon"}]},
                {"risks": [{"risk": "x", "level": "High"}]}, {"extra": []}):
        try:
            make(os.path.join(work, "bad.xlsx"), data=bad, rows=n, force=True)
            ck.ok(False, f"bad data accepted: {bad}")
        except RegisterError:
            ck.ok(True, "")
    check_structure(a, ck, n)
    make(empty, company="Company A", rows=n, as_of=as_of.isoformat(), date="2027-01-15", force=True)
    check_structure(empty, ck, n)
    upd = os.path.join(work, "updated.xlsx")
    shutil.copyfile(a, upd)
    patch = {"last_run": "2027-01-15",
             "facts": [{"fact": "Size", "value": "12 people", "source": "founder, 2027-01-15"},
                       {"fact": "Grants", "value": "", "source": "to ask"}],
             "obligations": [{"obligation": "Keep the record of processing", "status": "partly"},
                             {"obligation": "=1+1", "area": "Other", "status": "not met",
                              "next_check": "2027-01-20"}],
             "requests": [{"request": "Access request 1", "status": "answered", "answered_on": "2027-01-15"}],
             "risks": [{"risk": "Customer A claims a breach of the service levels", "deadline": "",
                        "counsel_told": "2027-01-15", "likelihood": 5}],
             "sources": [{"rule": "AI: notice to users", "handled_on": "2027-01-15"},
                         {"rule": "Sanctions list", "change": "changed", "what_changed": "A new list",
                          "found_on": "2027-01-15"}]}
    plan = update(upd, patch)
    ck.ok(len(plan) == 19 and digest(upd) == digest(a), f"a dry run plans {len(plan)} changes and writes nothing")
    update(upd, patch, write=True, date="2027-01-15")
    ck.ok(digest(upd) != digest(a) and update(upd, patch) == [], "an update is written once, then nothing is left")
    check_structure(upd, ck, n)
    cell = load_workbook(upd)[OBL]["A11"]
    ck.ok(cell.value == "=1+1" and cell.data_type == "s", "text that starts with = stays text")
    for bad in ({"risks": [{"risk": "x", "score": 9}]}, {"requests": [{"type": "other"}]}):
        try:
            update(upd, bad)
            ck.ok(False, f"bad update accepted: {bad}")
        except RegisterError:
            ck.ok(True, "")
    if with_recalc:
        check_values(recalculate(a, os.path.join(work, "recalc")), book, ck, sample(), as_of, "sample")
        check_values(recalculate(upd, os.path.join(work, "recalc")), book, ck, merged(sample(), patch),
                     as_of, "updated")
        blank = dict({key: [] for key in DATA_KEY.values()}, facts=[])
        wb = load_workbook(recalculate(empty, os.path.join(work, "recalc")), data_only=True)
        ws = wb[DASH]
        ck.ok(all((ws.cell(row=book["needs"][0] + k, column=2).value or 0) == 0
                  for k in range(book["needs"][1])), "empty register: every Needs you count is 0")
        ck.ok(ws.cell(row=book["requests"], column=1).value == "None open", "empty register: None open")
        ck.ok("0 obligations" in (ws["A1"].value or ""), f"empty register: state line: {ws['A1'].value}")
        ck.ok(reference(blank, as_of)["needs"] == [0] * 10, "reference of an empty register")
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print(f"selftest: {ck.passed} checks passed, {len(ck.failed)} failed"
          + ("" if with_recalc else " (structure only: add --recalc for the LibreOffice recalculation)"))
    for line in ck.failed[:40]:
        print("  FAILED:", line)
    return not ck.failed


def parser():
    p = argparse.ArgumentParser(description="Build the compliance register workbook.")
    p.add_argument("--out", help="the workbook to write, compliance-register.xlsx")
    p.add_argument("--company", default="the company", help="the name shown on the opening tab")
    p.add_argument("--data", help="a JSON file of rows (see --template)")
    p.add_argument("--sample", action="store_true", help="fill the register with invented example rows")
    p.add_argument("--rows", type=int, default=ROWS_DEFAULT, help="rows with formulas ready on each tab")
    p.add_argument("--as-of", help="fix the As of date, YYYY-MM-DD (default: TODAY() in the file)")
    p.add_argument("--date", help="the build date written in the file properties (default: today)")
    p.add_argument("--force", action="store_true", help="replace an existing file")
    p.add_argument("--update", metavar="FILE", help="write the rows of --data into this existing "
                   "register, in place: prints the plan, writes only with --write")
    p.add_argument("--write", action="store_true", help="with --update: write the plan")
    p.add_argument("--template", action="store_true", help="print the JSON of rows to fill")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--recalc", action="store_true", help="with --selftest: recalculate in LibreOffice")
    p.add_argument("--keep", help="with --selftest: keep the files in this folder")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.selftest:
            return 0 if selftest(args.recalc, args.keep) else 1
        if args.template:
            print(json.dumps(template(), indent=2))
            return 0
        if args.update:
            if not args.data:
                raise RegisterError("--update needs --data")
            with open(args.data, encoding="utf8") as fh:
                plan = update(args.update, json.load(fh), args.write, args.date)
            for tab, name, field, old, new in plan:
                print(f"{tab} · {name} · {field}: {'' if old is None else old} -> {'' if new is None else new}")
            print(f"{len(plan)} changes " + ("written to" if args.write and plan else "planned for")
                  + f" {args.update}" + ("" if args.write else " · nothing written: add --write"))
            return 0
        if not args.out:
            raise RegisterError("--out is required")
        if not 10 <= args.rows <= 5000:
            raise RegisterError("--rows must be between 10 and 5000")
        data = sample() if args.sample else {}
        if args.data:
            with open(args.data, encoding="utf8") as fh:
                data = json.load(fh)
        make(args.out, args.company, data, args.rows, args.as_of, args.date, args.force)
        print(f"written: {args.out} · tabs: {', '.join(TABS)} · opening tab: {DASH}")
        return 0
    except RegisterError as err:
        sys.stderr.write(f"error: {err}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
