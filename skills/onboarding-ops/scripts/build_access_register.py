#!/usr/bin/env python3
"""Build the team and access register of one company.

    python3 build_access_register.py --out team-access-register.xlsx --company "Company A"
    python3 build_access_register.py --out team-access-register.xlsx --data rows.json
    python3 build_access_register.py --template            # the JSON of rows to fill, on stdout
    python3 build_access_register.py --update team-access-register.xlsx --data rows.json          # the plan
    python3 build_access_register.py --update team-access-register.xlsx --data rows.json --write
    python3 build_access_register.py --out demo.xlsx --sample --as-of 2027-01-15
    python3 build_access_register.py --scan page.html plan.md   # secrets, invitation links, phone numbers
    python3 build_access_register.py --selftest            # structure checks, no office suite needed
    python3 build_access_register.py --selftest --recalc   # plus a LibreOffice recalculation

Tabs, in this order: Team and access at a glance, People, Systems, Matrix, Access, Steps, Training,
Devices, Exceptions, Notes.

The script builds the register once. After that rows are written in place with --update, in the typed
columns only, and the file is never rebuilt: people may have edited it. An update finds a row by its
key (Person; System; Role and System; System and Account; Person and Step; Person and Item; Device;
Exception), changes the fields given (an empty string clears one), adds any other row in the first
empty row, and shows the plan before it writes. Each list tab is one table with its header in row 1
and formulas ready on --rows rows. The opening tab and every Status, Check, Timing, State and count
column are formulas: no count is typed anywhere.

"As of" on Notes is TODAY() unless --as-of fixes it. The review period, the lead days, the days after
which an account reads unused and the targets are values on Notes, house defaults the company
replaces. The script changes nothing in any directory: it writes a workbook.

A cell that looks like a secret, an invitation link or a phone number is refused: the register says
where to get it and from whom, by role. --scan looks for the same patterns in a page or a plan before
it is handed over: it prints the line and the kind, never the value, and exits 1 on a hit.

--data is a JSON object: "company", "last_review", "content" (the policies and trainings: item,
version, where) and one list of rows per tab (see --template). Dates are YYYY-MM-DD.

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
    sys.stderr.write("build_access_register.py needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.0.1"

DASH, PEOPLE, SYS, MATRIX, ACCESS, STEPS, TRAIN, DEV, EXC, NOTES = (
    "Team and access at a glance", "People", "Systems", "Matrix", "Access", "Steps", "Training",
    "Devices", "Exceptions", "Notes")
TABS = (DASH, PEOPLE, SYS, MATRIX, ACCESS, STEPS, TRAIN, DEV, EXC, NOTES)
LISTS = TABS[1:-1]
DATA_KEY = {PEOPLE: "people", SYS: "systems", MATRIX: "matrix", ACCESS: "access", STEPS: "steps",
            TRAIN: "training", DEV: "devices", EXC: "exceptions"}
# The fields that find a row, and the field that says a row is in use.
KEYS = {PEOPLE: ("person",), SYS: ("system",), MATRIX: ("role", "system"),
        ACCESS: ("system", "account"), STEPS: ("person", "step"), TRAIN: ("person", "item"),
        DEV: ("device",), EXC: ("exception",)}
LIVE = {PEOPLE: "person", SYS: "system", MATRIX: "role", ACCESS: "account", STEPS: "step",
        TRAIN: "person", DEV: "device", EXC: "exception"}

PERSON_TYPES = ("employee", "contractor", "intern", "advisor", "other")
PEOPLE_STATUS = ("joining", "active", "leaving", "left")
SYSTEM_KINDS = ("directory", "single sign-on", "mail and files", "chat", "code", "finance",
                "people records", "password manager", "device management", "customer data", "AI tool",
                "other")
SIGN_IN = ("single sign-on", "own sign-in", "shared account")
SYSTEM_MFA = ("enforced", "optional", "not available", "not known")
TIERS = ("public", "confidential", "restricted")
LICENCE = ("per seat", "flat", "free")
MATRIX_LEVELS = ("none", "user", "admin")
ACCOUNT_TYPES = ("person", "shared", "service", "guest")
ACCESS_LEVELS = ("user", "admin")
ACCOUNT_MFA = ("on", "off", "not known", "n/a")
FLOWS = ("onboard", "move", "offboard", "review")
PHASES = ("before day one", "day one", "first week", "first ninety days", "role change",
          "before last day", "last day", "after last day", "review")
STEP_STATUS = ("to do", "asked", "done", "confirmed", "not needed", "blocked")
CONTENT_KINDS = ("training", "policy")
DEVICE_KINDS = ("laptop", "phone", "security key", "other")
YES_NO = ("yes", "no", "not known")

# House defaults on Notes. The company replaces them; none is a rule of law.
REVIEW_DAYS, LEAD_DAYS, STEP_LEAD, INACTIVE_DAYS = 90, 30, 7, 90
READY_DAYS, DEVICE_DAYS = 2, 14
TARGET_FULL, TARGET_REMOVE, TARGET_TRAINING = 1, 0, 1
CONTENT_ROWS = 24
ROWS_DEFAULT = 300
LIST_ROWS = 6
CHART_ROWS = 13

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND = "000000", "E3E8EF", "F7F9FB"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
C_GREY, C_ACCENT = "9AA5B1", "1F2933"
FMT_DATE, FMT_INT, FMT_ONE, FMT_PCT = "yyyy-mm-dd", "0", "0.0", "0%"
FORBIDDEN = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY", "LAMBDA",
             "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY")
ERRORS = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "#NULL!", "Err:")
WORD_TONE = {
    "active": "green", "joining": "amber", "leaving": "amber", "no date": "amber",
    "still has access": "red", "confirm removal": "amber", "steps late": "red", "ok": "green",
    "no person": "red", "leaver": "red", "beyond matrix": "red", "exception": "amber",
    "shared": "amber", "guest": "amber", "unused": "amber", "no sign-in": "amber", "used": "green",
    "on": "green", "off": "red", "not known": "amber",
    "enforced": "green", "optional": "amber", "not available": "red",
    "not read": "amber", "stale": "amber",
    "asked": "amber", "done": "green", "confirmed": "green", "blocked": "red",
    "late": "red", "due": "amber", "confirm": "amber", "old version": "red",
    "to return": "red", "return due": "amber", "to wipe": "amber", "returned": "green",
    "yes": "green", "no": "red",
    "expired": "red", "no end date": "red", "ending": "amber", "live": "green",
    "on target": "green", "off target": "red", "no data": "amber",
}
COMPUTED_WORDS = ("active", "joining", "leaving", "no date", "still has access", "confirm removal",
                  "steps late", "ok", "no person", "leaver", "beyond matrix", "exception", "shared",
                  "guest", "unused", "no sign-in", "used", "not read", "stale", "late", "due",
                  "confirm", "done", "old version", "to return", "return due", "to wipe", "returned",
                  "expired", "no end date", "ending", "live")

# What never goes into a cell (the skill's rule 1). The message says what to write instead.
SECRETS = (
    (re.compile(r"https?://\S*(invit|/join/|token=|[?&](key|code|secret|sig|signature)=)", re.I),
     "an invitation or sign-in link"),
    (re.compile(r"\b(password|passphrase|pwd|secret|token|api[ _-]?key|recovery code)\s*[:=]\s*\S+", re.I),
     "a secret"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
    (re.compile(r"(?<![\w.])\+\d[\d\s().\-/]{7,}\d|(?<![\w-])\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?![\w-])"),
     "a phone number"),
)
NOT_SCANNED = ("device", "serial", "account", "email")


class RegisterError(Exception):
    """A problem with the arguments or the data file, reported without a traceback."""


def q(sheet):
    return f"'{sheet}'" if " " in sheet else sheet


# --------------------------------------------------------------------------------------------------
# The list tabs: key, header, width, kind. A kind is text, date, int, a tuple of allowed words, or a
# function (r, me, rg, own) that returns a formula: me(key) is this row's cell, rg(tab, key) a whole
# column of a tab, own the letter of the column itself.
# --------------------------------------------------------------------------------------------------

def _running(cond):
    """A running number on the rows that meet cond, so the opening tab can list them by INDEX."""
    return lambda r, me, rg, own: f'=IF({cond(me)},MAX(${own}$1:${own}{r - 1})+1,"")'


def _of_person(me, rg, key):
    return f'INDEX({rg(PEOPLE, key)},MATCH({me("person")},{rg(PEOPLE, "person")},0))'


def _rank(cell):
    return f'(({cell}="user")+2*({cell}="admin"))'


def _people_status(r, me, rg, own):
    return (f'=IF({me("person")}="","",IF({me("last_day")}<>"",IF({me("last_day")}<AsOf,"left","leaving"),'
            f'IF({me("start")}="","no date",IF({me("start")}>AsOf,"joining","active"))))')


def _people_check(r, me, rg, own):
    return (f'=IF({me("person")}="","",IF({me("status")}="left",IF({me("live")}>0,"still has access",'
            f'IF({me("removed")}="","confirm removal","ok")),IF({me("late_steps")}>0,"steps late","ok")))')


def _days_remove(r, me, rg, own):
    return (f'=IF(OR({me("person")}="",{me("last_day")}=""),"",IF({me("removed")}<>"",'
            f'MAX(0,{me("removed")}-{me("last_day")}),IF({me("last_day")}<AsOf,AsOf-{me("last_day")},"")))')


def _access_expected(r, me, rg, own):
    role = f'IFERROR({_of_person(me, rg, "role")},"")'
    return (f'=IF({me("account")}="","",IFERROR(INDEX({rg(MATRIX, "level")},MATCH({role}&"|"&'
            f'{me("system")},{rg(MATRIX, "key")},0)),"none"))')


def _access_check(r, me, rg, own):
    live_exc = "+".join(f'COUNTIFS({rg(EXC, "person")},{me("person")},{rg(EXC, "system")},'
                        f'{me("system")},{rg(EXC, "state")},"{w}")' for w in ("live", "ending"))
    return (f'=IF({me("account")}="","",IF({me("removed")}<>"","removed",'
            f'IF(OR({me("person")}="",COUNTIF({rg(PEOPLE, "person")},{me("person")})=0),"no person",'
            f'IF({_of_person(me, rg, "status")}="left","leaver",IF({me("type")}="guest","guest",'
            f'IF(OR({me("type")}="shared",{me("type")}="service"),"shared",'
            f'IF({_rank(me("level"))}>{_rank(me("expected"))},IF({live_exc}>0,"exception","beyond matrix"),'
            f'"ok")))))))')


def _access_use(r, me, rg, own):
    return (f'=IF(OR({me("account")}="",{me("removed")}<>""),"",IF({me("last_sign_in")}="","no sign-in",'
            f'IF(AsOf-{me("last_sign_in")}>InactiveDays,"unused","used")))')


def _step_timing(r, me, rg, own):
    return (f'=IF({me("step")}="","",IF(OR({me("status")}="confirmed",{me("status")}="not needed"),"",'
            f'IF({me("status")}="done","confirm",IF({me("due")}="","no date",IF({me("due")}<AsOf,"late",'
            f'IF({me("due")}<=AsOf+StepLead,"due","ok"))))))')


def _train_next(r, me, rg, own):
    return (f'=IF({me("person")}="","",IF({me("completed")}="",IF({me("due")}="","",{me("due")}),'
            f'IF({me("renew")}="","",EDATE({me("completed")},{me("renew")}))))')


def _train_state(r, me, rg, own):
    return (f'=IF({me("person")}="","",IF({me("completed")}="",IF({me("due")}="","no date",'
            f'IF({me("due")}<AsOf,"late",IF({me("due")}<=AsOf+LeadDays,"due","ok"))),'
            f'IF(AND({me("current")}<>"",{me("version")}&""<>{me("current")}),"old version",'
            f'IF({me("next_due")}="","done",IF({me("next_due")}<AsOf,"late",'
            f'IF({me("next_due")}<=AsOf+LeadDays,"due","done"))))))')


def _device_state(r, me, rg, own):
    status = f'IFERROR({_of_person(me, rg, "status")},"")'
    return (f'=IF({me("device")}="","",IF({me("returned")}<>"",IF({me("wiped")}="","to wipe","returned"),'
            f'IF({me("person")}="","in stock",IF({status}="left","to return",'
            f'IF({status}="leaving","return due","in use")))))')


def _exception_state(r, me, rg, own):
    return (f'=IF({me("exception")}="","",IF({me("closed")}<>"","closed",IF({me("end")}="","no end date",'
            f'IF({me("end")}<AsOf,"expired",IF({me("end")}<=AsOf+LeadDays,"ending","live")))))')


COLS = {
    PEOPLE: [
        ("person", "Person", 24, "text"), ("email", "Email", 28, "text"),
        ("type", "Type", 12, PERSON_TYPES), ("role", "Role", 20, "text"),
        ("manager", "Manager", 20, "text"), ("start", "Start", 12, "date"),
        ("last_day", "Last day", 12, "date"), ("full_access", "Full access", 12, "date"),
        ("removed", "Removed", 12, "date"), ("note", "Note", 34, "text"),
        ("status", "Status", 10, _people_status),
        ("open_steps", "Open steps", 11, lambda r, me, rg, own:
         f'=IF({me("person")}="","",SUMPRODUCT(({rg(STEPS, "person")}={me("person")})'
         f'*({rg(STEPS, "timing")}<>"")))'),
        ("late_steps", "Late steps", 11, lambda r, me, rg, own:
         f'=IF({me("person")}="","",COUNTIFS({rg(STEPS, "person")},{me("person")},'
         f'{rg(STEPS, "timing")},"late"))'),
        ("live", "Live access", 11, lambda r, me, rg, own:
         f'=IF({me("person")}="","",SUMPRODUCT(({rg(ACCESS, "person")}={me("person")})'
         f'*({rg(ACCESS, "account")}<>"")*({rg(ACCESS, "removed")}="")))'),
        ("days_full", "Days to full", 12, lambda r, me, rg, own:
         f'=IF(OR({me("start")}="",{me("full_access")}=""),"",{me("full_access")}-{me("start")})'),
        ("days_remove", "Days to remove", 14, _days_remove),
        ("check", "Check", 16, _people_check),
        ("prog_no", "In progress no", 14, _running(lambda me:
         f'AND({me("person")}<>"",OR({me("status")}="joining",{me("status")}="leaving",'
         f'{me("open_steps")}>0))')),
        ("left_no", "Left no", 9, _running(lambda me: f'{me("check")}="still has access"')),
    ],
    SYS: [
        ("system", "System", 22, "text"), ("what_for", "What for", 32, "text"),
        ("kind", "Kind", 16, SYSTEM_KINDS), ("admin", "Admin", 20, "text"),
        ("backup", "Backup admin", 20, "text"), ("sign_in", "Sign-in", 14, SIGN_IN),
        ("mfa", "Multi-factor", 13, SYSTEM_MFA), ("data", "Data", 12, TIERS),
        ("licence", "Licence", 10, LICENCE), ("source", "Read from", 24, "text"),
        ("last_read", "Last read", 12, "date"), ("note", "Note", 30, "text"),
        ("accounts", "Accounts", 10, lambda r, me, rg, own:
         f'=IF({me("system")}="","",SUMPRODUCT(({rg(ACCESS, "system")}={me("system")})'
         f'*({rg(ACCESS, "account")}<>"")*({rg(ACCESS, "removed")}="")))'),
        ("admins", "Admins", 9, lambda r, me, rg, own:
         f'=IF({me("system")}="","",SUMPRODUCT(({rg(ACCESS, "system")}={me("system")})'
         f'*({rg(ACCESS, "level")}="admin")*({rg(ACCESS, "removed")}="")))'),
        ("read", "Read", 10, lambda r, me, rg, own:
         f'=IF({me("system")}="","",IF({me("last_read")}="","not read",'
         f'IF(AsOf-{me("last_read")}>ReviewDays,"stale","ok")))'),
    ],
    MATRIX: [
        ("role", "Role", 22, "text"), ("system", "System", 22, "text"),
        ("level", "Level", 10, MATRIX_LEVELS), ("groups", "Groups", 34, "text"),
        ("note", "Note", 34, "text"),
        ("key", "Role | system", 30, lambda r, me, rg, own:
         f'=IF({me("role")}="","",{me("role")}&"|"&{me("system")})'),
    ],
    ACCESS: [
        ("person", "Person", 22, "text"), ("system", "System", 20, "text"),
        ("account", "Account", 28, "text"), ("type", "Type", 10, ACCOUNT_TYPES),
        ("level", "Level", 9, ACCESS_LEVELS), ("groups", "Groups", 26, "text"),
        ("mfa", "Multi-factor", 12, ACCOUNT_MFA), ("last_sign_in", "Last sign-in", 12, "date"),
        ("granted", "Granted", 12, "date"), ("removed", "Removed", 12, "date"),
        ("last_read", "Last read", 12, "date"), ("note", "Note", 28, "text"),
        ("expected", "Matrix", 9, _access_expected), ("check", "Check", 14, _access_check),
        ("use", "Use", 11, _access_use),
    ],
    STEPS: [
        ("person", "Person", 20, "text"), ("flow", "Flow", 10, FLOWS), ("phase", "Phase", 16, PHASES),
        ("step", "Step", 36, "text"), ("system", "System", 18, "text"),
        ("change", "Change", 36, "text"), ("owner", "Owner", 18, "text"), ("due", "Due", 12, "date"),
        ("status", "Status", 11, STEP_STATUS), ("done_on", "Done on", 12, "date"),
        ("evidence", "Evidence", 28, "text"), ("order", "Order", 7, "int"), ("note", "Note", 24, "text"),
        ("timing", "Timing", 9, _step_timing),
        ("days_late", "Days late", 10, lambda r, me, rg, own:
         f'=IF({me("timing")}="late",AsOf-{me("due")},"")'),
        ("late_no", "Late no", 8, _running(lambda me: f'{me("timing")}="late"')),
    ],
    TRAIN: [
        ("person", "Person", 22, "text"), ("item", "Item", 30, "text"),
        ("kind", "Kind", 10, CONTENT_KINDS), ("version", "Version", 10, "text"),
        ("due", "Due", 12, "date"), ("completed", "Completed", 12, "date"),
        ("evidence", "Evidence", 30, "text"), ("renew", "Renew months", 13, "int"),
        ("note", "Note", 26, "text"),
        ("current", "Current", 10, None),          # set in write_list: it reads the Notes block
        ("next_due", "Next due", 12, _train_next), ("state", "State", 12, _train_state),
    ],
    DEV: [
        ("device", "Device", 20, "text"), ("kind", "Kind", 12, DEVICE_KINDS),
        ("serial", "Serial", 18, "text"), ("person", "Person", 22, "text"),
        ("given", "Given", 12, "date"), ("encrypted", "Encrypted", 11, YES_NO),
        ("managed", "Managed", 11, YES_NO), ("returned", "Returned", 12, "date"),
        ("wiped", "Wiped", 12, "date"), ("note", "Note", 30, "text"),
        ("state", "State", 12, _device_state),
    ],
    EXC: [
        ("exception", "Exception", 30, "text"), ("person", "Person", 22, "text"),
        ("system", "System", 20, "text"), ("access", "Access", 26, "text"),
        ("reason", "Reason", 34, "text"), ("owner", "Owner", 20, "text"),
        ("granted", "Granted", 12, "date"), ("end", "End", 12, "date"),
        ("closed", "Closed", 12, "date"), ("note", "Note", 26, "text"),
        ("state", "State", 12, _exception_state),
    ],
}
LET = {tab: {key: L(i) for i, (key, _, _, _) in enumerate(cols, 1)} for tab, cols in COLS.items()}
DATES_OUT = {"next_due"}
ONES = set()


def computed(kind, key):
    return callable(kind) or key == "current"


def typed_keys(tab):
    return [key for key, _, _, kind in COLS[tab] if not computed(kind, key)]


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
                operator="equal", formula=[f'"{word}"'], fill=_fill(bg), font=Font(color=fg)))


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


def parse_date(text, what):
    try:
        return dt.datetime.strptime(str(text), "%Y-%m-%d").date()
    except ValueError:
        raise RegisterError(f"{what}: '{text}' is not a date written YYYY-MM-DD")


def no_secret(value, what):
    for pattern, kind in SECRETS:
        if pattern.search(value):
            raise RegisterError(f"{what}: this looks like {kind}. It is never written here: "
                                "say where to get it and from whom, by role.")
    return value


def convert(value, kind, what, key=""):
    """A value from the data file as the cell holds it, or a RegisterError that names the cell."""
    if value is None or value == "":
        return None
    if kind == "date":
        return parse_date(value, what)
    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 999:
            raise RegisterError(f"{what}: {value!r} is not a whole number from 1 to 999")
        return value
    if isinstance(kind, tuple):
        if value not in kind:
            raise RegisterError(f"{what}: '{value}' is not one of: {', '.join(kind)}")
        return value
    if not isinstance(value, str):
        raise RegisterError(f"{what}: {value!r} is not text")
    return value if key in NOT_SCANNED else no_secret(value, what)


def as_text(cell):
    """Text read from a document stays text: a leading = never becomes a formula."""
    if isinstance(cell.value, str):
        cell.data_type = "s"
    return cell


def check_row(tab, k, row):
    if not isinstance(row, dict):
        raise RegisterError(f"{tab}, row {k + 1}: not an object")
    unknown = set(row) - set(typed_keys(tab))
    if unknown:
        raise RegisterError(f"{tab}, row {k + 1}: unknown or computed field {sorted(unknown)}")
    missing = [key for key in dict.fromkeys(KEYS[tab] + (LIVE[tab],))
               if not row.get(key) and not (tab == STEPS and key == "person")]
    if missing:
        raise RegisterError(f"{tab}, row {k + 1}: '{missing[0]}' is needed to find the row")


def row_key(tab, row):
    return tuple(str(row.get(key) or "") for key in KEYS[tab])


def write_list(ws, tab, n, rows, content):
    cols, let = COLS[tab], LET[tab]
    if len(rows) > n:
        raise RegisterError(f"{tab}: {len(rows)} rows, room for {n}. Raise --rows.")
    seen = set()
    for k, row in enumerate(rows):
        check_row(tab, k, row)
        if row_key(tab, row) in seen:
            raise RegisterError(f"{tab}, row {k + 1}: {' and '.join(KEYS[tab])} repeat an earlier row")
        seen.add(row_key(tab, row))
    rg = lambda t, key: f"{q(t)}!${LET[t][key]}$2:${LET[t][key]}${n + 1}"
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
            dv = DataValidation(type="whole", operator="between", formula1="1", formula2="999",
                                allow_blank=True)
            dv.error, dv.errorTitle = "A whole number from 1 to 999.", head
            ws.add_data_validation(dv)
            dv.add(rng)
        elif computed(kind, key):
            chips(ws, rng, COMPUTED_WORDS)
    live = let[LIVE[tab]]
    ws.conditional_formatting.add(f"A2:{L(len(cols))}{n + 1}", FormulaRule(
        formula=[f'AND(${live}2<>"",MOD(ROW(),2)=1)'], fill=_fill(C_BAND)))
    for k in range(n):
        r = k + 2
        row = rows[k] if k < len(rows) else {}
        me = lambda key, r=r: f"${let[key]}{r}"
        for i, (key, head, _, kind) in enumerate(cols, 1):
            if key == "current":
                put(ws, r, i, (f'=IF({me("person")}="","",IFERROR(INDEX({content("C")},MATCH({me("item")},'
                               f'{content("B")},0))&"",""))'), wrap=False)
            elif callable(kind):
                put(ws, r, i, kind(r, me, rg, let[key]), wrap=False,
                    fmt=FMT_DATE if key in DATES_OUT else FMT_INT, left=key in DATES_OUT)
            else:
                value = convert(row.get(key), kind, f"{tab}, row {k + 1}, {head}", key)
                if kind == "date":
                    put(ws, r, i, value, fmt=FMT_DATE, wrap=False, left=True)
                elif kind == "int":
                    put(ws, r, i, value, fmt=FMT_INT)
                else:
                    as_text(put(ws, r, i, value))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{L(len(cols))}{n + 1}"
    ws.print_title_rows = "1:1"
    page(ws)


# --------------------------------------------------------------------------------------------------
# Notes: parameters, targets, the policies and trainings, words, tabs
# --------------------------------------------------------------------------------------------------

def check_content(data):
    content = data.get("content") or []
    if len(content) > CONTENT_ROWS:
        raise RegisterError(f"content: {len(content)} items, room for {CONTENT_ROWS}")
    for k, item in enumerate(content):
        if not isinstance(item, dict) or not item.get("item") or set(item) - {"item", "version", "where"}:
            raise RegisterError(f"content, row {k + 1}: needs 'item', and only 'version' and 'where' beside it")
        for key in ("item", "version", "where"):
            convert(item.get(key), "text", f"content, row {k + 1}, {key}")
    return content


def write_notes(ws, wb, cfg):
    header(ws, 1, 1, ["Group", "Item", "Value", "Meaning"])
    rows, names = [], {}

    def add(group, item, value, meaning, name=None, fmt=None):
        rows.append((group, item, value, meaning, fmt))
        if name:
            names[name] = len(rows) + 1

    add("Parameter", "Company", cfg["company"], "The company this register covers.", "Company")
    add("Parameter", "As of", cfg["as_of"] or "=TODAY()", "Today, by formula. Every Status, Timing and "
        "State is counted from it. A fixed date here freezes the register on that day.", "AsOf", FMT_DATE)
    add("Parameter", "Last access review", cfg["last_review"], "The date of the latest access review, "
        "written by the skill when the review note is delivered.", "LastReview", FMT_DATE)
    add("Parameter", "Review every (days)", REVIEW_DAYS, "The period between two access reviews. A "
        "system not read within it reads stale. House default.", "ReviewDays", FMT_INT)
    add("Parameter", "Next access review", '=IF(LastReview="","",LastReview+ReviewDays)',
        "By formula: the last review plus the period.", "NextReview", FMT_DATE)
    add("Parameter", "Lead days", LEAD_DAYS, "A training, an acknowledgement or the end of an exception "
        "this close reads due or ending. House default.", "LeadDays", FMT_INT)
    add("Parameter", "Step lead days", STEP_LEAD, "A step this close to its date reads due. House "
        "default.", "StepLead", FMT_INT)
    add("Parameter", "Unused after (days)", INACTIVE_DAYS, "An account with no sign-in for longer reads "
        "unused. House default.", "InactiveDays", FMT_INT)
    add("Parameter", "Accounts ready (days before)", READY_DAYS, "Accounts, groups and licences exist "
        "this many days before day one: the due date of those steps. House default.", "ReadyDays", FMT_INT)
    add("Parameter", "Device ordered (days before)", DEVICE_DAYS, "A device is ordered this many days "
        "before day one. House default.", "DeviceDays", FMT_INT)
    add("Target", "Full access within (days)", TARGET_FULL, "Days from the start date to full access. "
        "House default.", "TargetFull", FMT_INT)
    add("Target", "Access removed within (days)", TARGET_REMOVE, "Days from the last working day to "
        "all access removed. The target is zero.", "TargetRemove", FMT_INT)
    add("Target", "Training complete", TARGET_TRAINING, "Share of trainings and acknowledgements that "
        "are done and current.", "TargetTraining", FMT_PCT)
    words = [
        (PEOPLE, "joining", "The start date is ahead."), (PEOPLE, "leaving", "A last day is set and not passed."),
        (PEOPLE, "left", "The last day has passed."),
        (PEOPLE, "still has access", "Left, with at least one account on Access not removed."),
        (PEOPLE, "confirm removal", "Left, no live account on Access, the Removed date not written."),
        (ACCESS, "no person", "An account with no person, or a person who is not on People."),
        (ACCESS, "leaver", "The account of a person who left, not removed."),
        (ACCESS, "beyond matrix", "More than the Matrix gives the role, with no live exception."),
        (ACCESS, "exception", "More than the Matrix gives, covered by a live exception."),
        (ACCESS, "shared", "A shared or service account. Person is its owner."),
        (ACCESS, "guest", "An outside collaborator. Person is the sponsor inside the company."),
        (ACCESS, "unused", "No sign-in for longer than the days set above."),
        (STEPS, "asked", "Handed to the administrator, with the exact change."),
        (STEPS, "done", "The administrator says it is done. Timing reads confirm."),
        (STEPS, "confirmed", "Read again in the system and seen. Evidence says where."),
        ("Timing", "late", "The date has passed."), ("Timing", "due", "The date is inside the lead days."),
        ("Timing", "confirm", "Done, not yet read again."),
        (TRAIN, "old version", "Completed or acknowledged on a version that is no longer the current one."),
        (DEV, "to return", "The holder left and the device is not back."),
        (DEV, "to wipe", "Back, not yet wiped or reset."),
        (EXC, "expired", "The end date has passed and the exception is not closed."),
        (EXC, "no end date", "An exception with no end date is not an exception yet."),
        (SYS, "stale", "The accounts of this system were last read longer ago than the review period."),
    ]
    for group, item, meaning in words:
        add("Word", item, group, meaning)
    tabs = [
        (DASH, "The state in one page. Every value is a formula on the other tabs."),
        (PEOPLE, "One row per person who works with the company, employee or not. Business data only."),
        (SYS, "One row per system: what it is for, who administers it, how its accounts are read."),
        (MATRIX, "What each role gets in each system: none, user or admin, and the groups."),
        (ACCESS, "What each person actually has, as last read. One row per account."),
        (STEPS, "Every step of an onboarding, a move, an offboarding or a review fix."),
        (TRAIN, "Who completed which training and acknowledged which policy version."),
        (DEV, "Devices and security keys: who holds each, returned, wiped."),
        (EXC, "Access outside the Matrix, each with an owner and an end date."),
    ]
    for name, meaning in tabs:
        add("Tab", name, "", meaning)
    add("Built with", f"build_access_register.py {VERSION}", "",
        "Rows are written in place after the first build. The file is never rebuilt.")
    first = len(rows) + 2
    for k in range(CONTENT_ROWS):
        item = cfg["content"][k] if k < len(cfg["content"]) else {}
        add("Content", item.get("item"), item.get("version"),
            item.get("where") or ("" if item else None))
    names["_content"] = (first, len(rows) + 1)
    for k, (group, item, value, meaning, fmt) in enumerate(rows):
        r = k + 2
        fill = C_BAND if k % 2 else None
        put(ws, r, 1, group, fill=fill)
        put(ws, r, 2, item, fill=fill).alignment = Alignment(vertical="top", horizontal="left")
        cell = put(ws, r, 3, value, fill=fill, fmt=fmt)
        cell.alignment = Alignment(vertical="top", wrap_text=True, horizontal="left")
        put(ws, r, 4, meaning, fill=fill)
        if group == "Content" or item == "Company":
            for col in (2, 3, 4):
                as_text(ws.cell(row=r, column=col))
    for name, r in names.items():
        if not name.startswith("_"):
            wb.defined_names[name] = DefinedName(name, attr_text=f"{NOTES}!$C${r}")
    for i, w in enumerate((12, 36, 30, 96), 1):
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


def write_dashboard(ws, n):
    last = n + 1

    def rng(tab, key):
        return f"{q(tab)}!${LET[tab][key]}$2:${LET[tab][key]}${last}"

    def count(tab, key, *words):
        return "+".join(f'COUNTIF({rng(tab, key)},"{w}")' for w in words)

    def pick(tab, key, helper, k, empty='""'):
        cell = f"INDEX({rng(tab, key)},MATCH({k},{rng(tab, helper)},0))"
        return f'=IFERROR(IF({cell}="","",{cell}),{empty})'

    iso = 'YEAR({0})&"-"&RIGHT("0"&MONTH({0}),2)&"-"&RIGHT("0"&DAY({0}),2)'
    no_mfa = (f'SUMPRODUCT(({rng(ACCESS, "mfa")}="off")*({rng(ACCESS, "account")}<>"")'
              f'*({rng(ACCESS, "removed")}=""))')
    late_steps = count(STEPS, "timing", "late")
    train_all = f'SUMPRODUCT(({rng(TRAIN, "person")}<>"")*1)'
    train_ok = count(TRAIN, "state", "done", "due")

    put(ws, 1, 1, (
        f'="Team and access of "&Company&" as of "&{iso.format("AsOf")}&": "'
        f'&({count(PEOPLE, "status", "active")})&" active, "&({count(PEOPLE, "status", "joining")})'
        f'&" joining, "&({count(PEOPLE, "status", "leaving")})&" leaving, "'
        f'&({count(PEOPLE, "check", "still has access")})&" left and still with access, "&{no_mfa}'
        f'&" accounts without multi-factor sign-in."'), bold=True, wrap=False)
    put(ws, 2, 1, (
        f'="Next access review: "&IF(LastReview="","none recorded",{iso.format("NextReview")}'
        f'&IF(NextReview<AsOf," (late)",""))&". Steps overdue: "&({late_steps})&". Exceptions expired: "'
        f'&({count(EXC, "state", "expired")})&". Trainings and acknowledgements overdue: "'
        f'&({count(TRAIN, "state", "late", "old version")})&"."'), wrap=False)

    # Left, top: Needs you.
    top = 4
    header(ws, top, 1, ["Needs you", "Count", "Tab"], right=(1,))
    needs = [
        ("Left, still with access", f'={count(PEOPLE, "check", "still has access")}', PEOPLE),
        ("Left, removal not confirmed", f'={count(PEOPLE, "check", "confirm removal")}', PEOPLE),
        ("Accounts with no person", f'={count(ACCESS, "check", "no person")}', ACCESS),
        ("Access beyond the matrix", f'={count(ACCESS, "check", "beyond matrix")}', ACCESS),
        ("Accounts without multi-factor sign-in", f"={no_mfa}", ACCESS),
        ("Accounts not used for the period", f'={count(ACCESS, "use", "unused")}', ACCESS),
        ("Exceptions expired or with no end date",
         f'={count(EXC, "state", "expired", "no end date")}', EXC),
        ("Steps overdue", f"={late_steps}", STEPS),
        ("Steps done, to confirm by a read", f'={count(STEPS, "timing", "confirm")}', STEPS),
        ("Trainings and acknowledgements overdue",
         f'={count(TRAIN, "state", "late", "old version")}', TRAIN),
        ("Devices to return or to wipe", f'={count(DEV, "state", "to return", "to wipe")}', DEV),
        ("Systems not read in the review period", f'={count(SYS, "read", "not read", "stale")}', SYS),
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

    # Left, below: three lists read by running number.
    def listing(first, heads, fields, tab, helper, empty, right=(), dates=(), chip=None):
        header(ws, first, 1, heads, right=right)
        for k in range(1, LIST_ROWS + 1):
            r, fill = first + k, C_BAND if (k - 1) % 2 else None
            for j, key in enumerate(fields):
                formula = (key(k) if callable(key) else
                           pick(tab, key, helper, k, f'"{empty}"' if j == 0 and k == 1 else '""'))
                put(ws, r, 1 + j, formula, fill=fill, wrap=False, right=j in right, left=j in dates,
                    fmt=FMT_DATE if j in dates else FMT_INT if j in right else None)
        if chip:
            chips(ws, f"{L(chip[0])}{first + 1}:{L(chip[0])}{first + LIST_ROWS}", chip[1])
        return first + 1

    def progress_date(k):
        hit = f'MATCH({k},{rng(PEOPLE, "prog_no")},0)'
        return (f'=IFERROR(IF(INDEX({rng(PEOPLE, "last_day")},{hit})<>"",INDEX({rng(PEOPLE, "last_day")},{hit}),'
                f'IF(INDEX({rng(PEOPLE, "start")},{hit})="","",INDEX({rng(PEOPLE, "start")},{hit}))),"")')

    r2 = top + len(needs) + 2
    progress = listing(r2, ["In progress: joiners, movers, leavers", "Status", "Date", "Open", "Late"],
                       ["person", "status", progress_date, "open_steps", "late_steps"], PEOPLE, "prog_no",
                       "None in progress", right=(3, 4), dates=(2,), chip=(2, PEOPLE_STATUS))
    r3 = r2 + LIST_ROWS + 2
    left = listing(r3, ["Left, still with access", "Role", "Last day", "Accounts", "Days"],
                   ["person", "role", "last_day", "live", "days_remove"], PEOPLE, "left_no",
                   "None", right=(3, 4), dates=(2,))
    r4 = r3 + LIST_ROWS + 2
    overdue = listing(r4, ["Steps overdue", "Person", "Due", "Days late", "Owner"],
                      ["step", "person", "due", "days_late", "owner"], STEPS, "late_no",
                      "None overdue", right=(3,), dates=(2,))

    # Right, top: people by status and type.
    kinds = PERSON_TYPES[:4]
    header(ws, top, 7, ["People by status", "Employees", "Contractors", "Interns", "Advisors", "All"],
           right=(1, 2, 3, 4, 5))
    for k, status in enumerate(PEOPLE_STATUS + ("All",)):
        r, fill, total = top + 1 + k, C_BAND if k % 2 else None, status == "All"
        put(ws, r, 7, status, fill=fill, bold=total, wrap=False)
        for j, kind in enumerate(kinds):
            formula = (f"=SUM({L(8 + j)}{top + 1}:{L(8 + j)}{r - 1})" if total else
                       f'=COUNTIFS({rng(PEOPLE, "status")},$G{r},{rng(PEOPLE, "type")},"{kind}")')
            put(ws, r, 8 + j, formula, fill=fill, fmt=FMT_INT, right=True, bold=total)
        put(ws, r, 12, f"=SUM(L{top + 1}:L{r - 1})" if total else f'=COUNTIF({rng(PEOPLE, "status")},$G{r})',
            fill=fill, fmt=FMT_INT, right=True, bold=total)
    chips(ws, f"G{top + 1}:G{top + 4}", PEOPLE_STATUS)
    status_first = top + 1

    # Right, second block: what is measured over time, each against its target.
    rm = top + len(PEOPLE_STATUS) + 3
    header(ws, rm, 7, ["Measured over time", "Value", "Target", "Reading", "", ""], right=(1, 2))
    below = lambda r: f'=IF(ISNUMBER(H{r}),IF(H{r}<=I{r},"on target","off target"),"no data")'
    measures = [
        ("Start to full access, average days",
         f'=IFERROR(ROUND(AVERAGE({rng(PEOPLE, "days_full")}),1),"no data")', "=TargetFull", below,
         FMT_ONE, FMT_INT),
        ("Steps overdue", f"={late_steps}", "=0", below, FMT_INT, FMT_INT),
        ("Last day to access removed, worst days",
         f'=IF(COUNT({rng(PEOPLE, "days_remove")})=0,"no data",MAX({rng(PEOPLE, "days_remove")}))',
         "=TargetRemove", below, FMT_INT, FMT_INT),
        ("Accounts without multi-factor sign-in", f"={no_mfa}", "=0", below, FMT_INT, FMT_INT),
        ("Next access review", '=IF(LastReview="","none recorded",NextReview)',
         '=ReviewDays&" days"',
         lambda r: '=IF(LastReview="","no data",IF(NextReview<AsOf,"off target","on target"))',
         FMT_DATE, None),
        ("Trainings and acknowledgements complete",
         f'=IF({train_all}=0,"no data",({train_ok})/{train_all})', "=TargetTraining",
         lambda r: f'=IF(ISNUMBER(H{r}),IF(H{r}>=I{r},"on target","off target"),"no data")',
         FMT_PCT, FMT_PCT),
    ]
    for k, (label, value, target, reading, fmt, target_fmt) in enumerate(measures):
        r, fill = rm + 1 + k, C_BAND if k % 2 else None
        put(ws, r, 7, label, fill=fill, wrap=False)
        put(ws, r, 8, value, fill=fill, fmt=fmt, right=True, wrap=False)
        put(ws, r, 9, target, fill=fill, fmt=target_fmt, right=True, wrap=False)
        put(ws, r, 10, reading(r), fill=fill, wrap=False)
        for col in (11, 12):
            put(ws, r, col, None, fill=fill)
    chips(ws, f"J{rm + 1}:J{rm + len(measures)}", ("on target", "off target", "no data"))

    # Right, third block: open steps by phase, the chart's numbers.
    rp = rm + len(measures) + 2
    header(ws, rp, 7, ["Open steps by phase", "Open", "Late", "On time", "To confirm", ""],
           right=(1, 2, 3, 4))
    for k, phase in enumerate(PHASES):
        r, fill = rp + 1 + k, C_BAND if k % 2 else None
        put(ws, r, 7, phase, fill=fill, wrap=False)
        put(ws, r, 8, f'=SUMPRODUCT(({rng(STEPS, "phase")}=$G{r})*({rng(STEPS, "timing")}<>""))',
            fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 9, f'=COUNTIFS({rng(STEPS, "phase")},$G{r},{rng(STEPS, "timing")},"late")',
            fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 10, f"=H{r}-I{r}", fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 11, f'=COUNTIFS({rng(STEPS, "phase")},$G{r},{rng(STEPS, "timing")},"confirm")',
            fill=fill, fmt=FMT_INT, right=True)
        put(ws, r, 12, None, fill=fill)
    p0, p1 = rp + 1, rp + len(PHASES)

    # Right, bottom: the finding in a cell, then the chart.
    rf = p1 + 2
    put(ws, rf, 7, (
        f'=IF(SUM(H{p0}:H{p1})=0,"No step is open.",SUM(H{p0}:H{p1})&" steps open, "&SUM(I{p0}:I{p1})'
        f'&" late. Most are in: "&INDEX(G{p0}:G{p1},MATCH(MAX(H{p0}:H{p1}),H{p0}:H{p1},0))&".")'),
        bold=True, wrap=False)
    end = max(r4 + LIST_ROWS, rf + CHART_ROWS)
    for i, w in enumerate((42, 20, 12, 11, 14, 2, 36, 12, 15, 12, 12, 10), 1):
        ws.column_dimensions[L(i)].width = w
    for r in range(1, end + 1):
        ws.row_dimensions[r].height = 15

    chart = BarChart()
    chart.type, chart.grouping, chart.overlap = "bar", "stacked", 100
    for col, colour in ((10, C_GREY), (9, C_ACCENT)):
        series = Series(Reference(ws, min_col=col, min_row=p0, max_row=p1), title_from_data=False,
                        title=ws.cell(row=rp, column=col).value)
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
        chart.series.append(series)
    chart.set_categories(Reference(ws, min_col=7, min_row=p0, max_row=p1))
    chart.anchor = TwoCellAnchor(editAs="twoCell")
    chart.anchor._from = AnchorMarker(col=6, row=rf)
    chart.anchor.to = AnchorMarker(col=12, row=end)
    run = RegularTextRun(rPr=chart_text(1000, True), t="Open steps by phase, on time and late")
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
    return {"needs": (top + 1, len(needs)), "status": status_first, "measures": rm + 1,
            "phases": p0, "finding": rf, "progress": progress, "left": left, "overdue": overdue,
            "end": end}


def scan(path):
    """Lines of a page or a plan that hold what rule 1 forbids: (line number, kind). Never the value."""
    with open(path, encoding="utf8", errors="replace") as fh:
        text = fh.read()
    if path.lower().endswith((".html", ".htm", ".svg")):   # drawings and styles are numbers, not phones
        text = re.sub(r"(?is)<(style|script|svg)\b.*?</\1>", lambda m: "\n" * m.group(0).count("\n"), text)
    return [(n, kind) for n, line in enumerate(text.split("\n"), 1)
            for pattern, kind in SECRETS if pattern.search(line)]


# --------------------------------------------------------------------------------------------------
# Build, save, update
# --------------------------------------------------------------------------------------------------

def build(cfg, data):
    wb = Workbook()
    wb.properties.creator = wb.properties.lastModifiedBy = ""
    sheets = {DASH: wb.active}
    wb.active.title = DASH
    for tab in TABS[1:]:
        sheets[tab] = wb.create_sheet(tab)
    names = write_notes(sheets[NOTES], wb, cfg)
    c0, c1 = names["_content"]
    content = lambda col: f"{NOTES}!${col}${c0}:${col}${c1}"
    for tab in LISTS:
        write_list(sheets[tab], tab, cfg["rows"], data.get(DATA_KEY[tab]) or [], content)
    book = write_dashboard(sheets[DASH], cfg["rows"])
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


def check_keys(data):
    if not isinstance(data, dict):
        raise RegisterError("the data is not a JSON object")
    unknown = set(data) - set(DATA_KEY.values()) - {"company", "last_review", "content"}
    if unknown:
        raise RegisterError(f"unknown keys in the data: {sorted(unknown)}")


def stamp_of(date):
    return dt.datetime.combine(parse_date(date, "--date") if date else dt.date.today(), dt.time())


def make(out, company="the company", data=None, rows=ROWS_DEFAULT, as_of=None, date=None, force=False):
    data = dict(data or {})
    if not out.lower().endswith(".xlsx"):
        raise RegisterError("--out must end in .xlsx")
    if os.path.exists(out) and not force:
        raise RegisterError(f"{out} exists. Rows are added in place, the register is not rebuilt. "
                            "Use --force only to replace it.")
    check_keys(data)
    cfg = {"company": no_secret(str(data.get("company") or company), "company"), "rows": rows,
           "content": check_content(data),
           "as_of": parse_date(as_of, "--as-of") if as_of else None,
           "last_review": parse_date(data["last_review"], "last_review") if data.get("last_review") else None}
    wb, book = build(cfg, data)
    save(wb, out, stamp_of(date))
    return book


def _plain(value):
    return value.date() if isinstance(value, dt.datetime) else value


def update(path, data, write=False, date=None):
    """Write rows into an existing register, in place. A row whose key matches is changed in the fields
    given, any other row is added in the first empty row. Returns the plan; saves only on write."""
    if not os.path.exists(path):
        raise RegisterError(f"{path} does not exist: build it first with --out")
    check_keys(data)
    wb = load_workbook(path)
    if tuple(wb.sheetnames) != TABS:
        raise RegisterError(f"{path} is not a register built by this script: tabs {wb.sheetnames}")
    plan = []
    for tab in LISTS:
        ws, cols = wb[tab], COLS[tab]
        n = ws.max_row - 1
        if [c.value for c in ws[1]][:len(cols)] != [h for _, h, _, _ in cols]:
            raise RegisterError(f"{tab}: the header row was changed, the rows cannot be placed")
        at = {key: i for i, (key, _, _, _) in enumerate(cols, 1)}
        index, free = {}, []
        for r in range(2, n + 2):
            key = tuple(str(_plain(ws.cell(row=r, column=at[k]).value) or "") for k in KEYS[tab])
            if any(key) or ws.cell(row=r, column=at[LIVE[tab]]).value not in (None, ""):
                index[key] = r
            else:
                free.append(r)
        for k, row in enumerate(data.get(DATA_KEY[tab]) or []):
            check_row(tab, k, row)
            key, name = row_key(tab, row), " · ".join(x for x in row_key(tab, row) if x)
            new = key not in index
            if new:
                if not free:
                    raise RegisterError(f"{tab}: no empty row left of {n}")
                index[key] = free.pop(0)
                plan.append((tab, name, "new row", None, name))
            for field, head, _, kind in cols:
                if field not in row or computed(kind, field):
                    continue
                value = convert(row[field], kind, f"{tab}, {name}, {head}", field)
                cell = ws.cell(row=index[key], column=at[field])
                if _plain(cell.value) != value:
                    if not (new and field in KEYS[tab]):
                        plan.append((tab, name, head, _plain(cell.value), value))
                    cell.value = value
                    if kind == "text" or isinstance(kind, tuple):
                        as_text(cell)
    notes = wb[NOTES]
    block = [r for r in range(2, notes.max_row + 1) if notes.cell(row=r, column=1).value == "Content"]
    for item in check_content(data):
        hit = [r for r in block if notes.cell(row=r, column=2).value == item["item"]]
        spare = [r for r in block if notes.cell(row=r, column=2).value in (None, "")]
        if not hit and not spare:
            raise RegisterError("Notes: no spare row left for a new policy or training")
        r = (hit or spare)[0]
        for col, key in ((2, "item"), (3, "version"), (4, "where")):
            if key in item and notes.cell(row=r, column=col).value != (item[key] or None):
                plan.append((NOTES, item["item"], ("Item", "Version", "Where")[col - 2],
                             notes.cell(row=r, column=col).value, item[key] or None))
                as_text(notes.cell(row=r, column=col, value=item[key] or None))
    for key, name, kind in (("last_review", "LastReview", "date"), ("company", "Company", "text")):
        if data.get(key):
            cell = notes[wb.defined_names[name].attr_text.split("!")[1].replace("$", "")]
            value = convert(data[key], kind, key)
            if _plain(cell.value) != value:
                plan.append((NOTES, name, "value", _plain(cell.value), value))
                cell.value = value
                as_text(cell)
    if write and plan:
        save(wb, path, stamp_of(date))
    return plan


def merged(data, patch):
    """The rows after an update, for the self-test's reference figures."""
    out = json.loads(json.dumps(data))
    for key in ("company", "last_review"):
        if patch.get(key):
            out[key] = patch[key]
    for item in patch.get("content") or []:
        rows = out.setdefault("content", [])
        hit = [c for c in rows if c["item"] == item["item"]]
        (hit[0] if hit else rows.append({}) or rows[-1]).update(item)
    for tab in LISTS:
        rows = out.setdefault(DATA_KEY[tab], [])
        for row in patch.get(DATA_KEY[tab]) or []:
            hit = [r for r in rows if row_key(tab, r) == row_key(tab, row)]
            target = hit[0] if hit else rows.append({}) or rows[-1]
            target.update(row)
            for k in [k for k, v in target.items() if v == ""]:
                del target[k]
    return out


def template():
    out = {"company": "", "last_review": "YYYY-MM-DD",
           "content": [{"item": "", "version": "", "where": ""}]}
    for tab in LISTS:
        out[DATA_KEY[tab]] = [{key: ("|".join(kind) if isinstance(kind, tuple) else
                                     {"date": "YYYY-MM-DD", "int": "1 to 999"}.get(kind, ""))
                               for key, _, _, kind in COLS[tab] if not computed(kind, key)}]
    return out


def sample():
    """Invented rows for the self-test and for a first look, as of 2027-01-15."""
    p = lambda *v: dict(zip(("person", "email", "type", "role", "manager", "start", "last_day",
                             "full_access", "removed"), v))
    a = lambda *v: dict(zip(("person", "system", "account", "type", "level", "mfa", "last_sign_in",
                             "granted", "removed", "last_read"), v))
    s = lambda *v: dict(zip(("person", "flow", "phase", "step", "system", "change", "owner", "due",
                             "status", "done_on", "evidence", "order"), v))
    t = lambda *v: dict(zip(("person", "item", "kind", "version", "due", "completed", "renew"), v))
    clean = lambda rows: [{k: v for k, v in row.items() if v not in ("", None)} for row in rows]
    mail = lambda x: f"{x}@company-a.example"
    read = "2027-01-10"
    return {
        "company": "Company A", "last_review": "2026-10-20",
        "content": [
            {"item": "Security basics", "version": "2", "where": "Handbook, Security"},
            {"item": "Data protection", "version": "1", "where": "Handbook, Data protection"},
            {"item": "AI use policy", "version": "1", "where": "Handbook, Policies"},
            {"item": "Acceptable use policy", "version": "2026", "where": "Handbook, Policies"}],
        "people": clean([
            p("Person A", mail("a"), "employee", "Engineer", "Operations lead", "2025-03-01", "", "2025-03-01"),
            p("Person B", mail("b"), "employee", "Finance lead", "Operations lead", "2024-06-01", "", "2024-06-03"),
            p("Person C", mail("c"), "employee", "Engineer", "Operations lead", "2027-01-25"),
            p("Person D", mail("d"), "contractor", "Designer", "Operations lead", "2026-05-01", "2027-01-31",
              "2026-05-01"),
            p("Person E", mail("e"), "employee", "Sales", "Operations lead", "2025-01-10", "2026-12-31",
              "2025-01-10"),
            p("Person F", mail("f"), "advisor", "Advisor", "Operations lead", "2026-02-01", "2026-11-30",
              "2026-02-02", "2026-12-02"),
            p("Person G", mail("g"), "intern", "Intern", "Person A", "2027-01-11", "", "2027-01-13"),
            p("Person H", mail("h"), "employee", "Operations lead", "Board", "2023-01-01")]),
        "systems": [
            {"system": "Directory", "what_for": "Sign-in and groups", "kind": "directory",
             "admin": "Operations lead", "backup": "Finance lead", "sign_in": "own sign-in",
             "mfa": "enforced", "data": "restricted", "licence": "per seat",
             "source": "export by the administrator", "last_read": read},
            {"system": "Mail and files", "what_for": "Mail, calendar, documents", "kind": "mail and files",
             "admin": "Operations lead", "sign_in": "single sign-on", "mfa": "enforced",
             "data": "confidential", "licence": "per seat", "source": "connector, read only",
             "last_read": read},
            {"system": "Chat", "what_for": "Internal messages", "kind": "chat", "admin": "Operations lead",
             "sign_in": "single sign-on", "mfa": "enforced", "data": "confidential", "licence": "per seat",
             "source": "export by the administrator", "last_read": read},
            {"system": "Code hosting", "what_for": "Source code and releases", "kind": "code",
             "admin": "Engineer", "sign_in": "own sign-in", "mfa": "optional", "data": "restricted",
             "licence": "per seat", "source": "export by the administrator", "last_read": "2026-09-01"},
            {"system": "Finance tool", "what_for": "Invoices and payments", "kind": "finance",
             "admin": "Finance lead", "sign_in": "own sign-in", "mfa": "optional", "data": "restricted",
             "licence": "flat", "source": "the administrator reads the user list aloud"},
            {"system": "Password manager", "what_for": "Shared and personal secrets",
             "kind": "password manager", "admin": "Operations lead", "sign_in": "own sign-in",
             "mfa": "enforced", "data": "restricted", "licence": "per seat",
             "source": "export by the administrator", "last_read": read},
            {"system": "Customer records", "what_for": "Customers and deals", "kind": "customer data",
             "admin": "Operations lead", "sign_in": "single sign-on", "mfa": "enforced",
             "data": "confidential", "licence": "per seat", "source": "connector, read only",
             "last_read": read}],
        "matrix": [dict(zip(("role", "system", "level", "groups"), row)) for row in (
            ("Engineer", "Directory", "user", "staff, engineering"),
            ("Engineer", "Chat", "user", "all"), ("Engineer", "Code hosting", "user", "developers"),
            ("Engineer", "Password manager", "user", "engineering vault"),
            ("Finance lead", "Directory", "user", "staff, finance"), ("Finance lead", "Chat", "user", "all"),
            ("Finance lead", "Finance tool", "admin", ""),
            ("Designer", "Directory", "user", "contractors"), ("Designer", "Chat", "user", "all"),
            ("Designer", "Customer records", "none", ""),
            ("Sales", "Directory", "user", "staff, sales"), ("Sales", "Customer records", "user", "sales"),
            ("Sales", "Chat", "user", "all"), ("Advisor", "Directory", "user", "advisors"),
            ("Intern", "Directory", "user", "interns"), ("Intern", "Chat", "user", "all"),
            ("Operations lead", "Directory", "admin", "staff, administrators"),
            ("Operations lead", "Password manager", "admin", ""),
            ("Operations lead", "Finance tool", "user", ""),
            ("Operations lead", "Mail and files", "admin", ""))],
        "access": clean([
            a("Person A", "Directory", mail("a"), "person", "user", "on", "2027-01-14", "2025-03-01", "", read),
            a("Person A", "Code hosting", "person-a", "person", "admin", "on", "2027-01-13", "2025-03-01", "",
              "2026-09-01"),
            a("Person A", "Chat", mail("a"), "person", "user", "on", "2027-01-14", "2025-03-01", "", read),
            a("Person B", "Directory", mail("b"), "person", "user", "on", "2027-01-14", "2024-06-01", "", read),
            a("Person B", "Finance tool", mail("b"), "person", "admin", "off", "2027-01-12", "2024-06-03"),
            a("Person B", "Chat", mail("b"), "person", "admin", "on", "2027-01-14", "2024-06-01", "", read),
            a("Person D", "Directory", mail("d"), "person", "user", "on", "2027-01-13", "2026-05-01", "", read),
            a("Person D", "Customer records", mail("d"), "person", "user", "on", "2027-01-08", "2026-11-01", "",
              read),
            a("Person E", "Directory", mail("e"), "person", "user", "on", "2026-12-30", "2025-01-10", "", read),
            a("Person E", "Customer records", mail("e"), "person", "user", "on", "2026-12-30", "2025-01-10",
              "", read),
            a("Person E", "Chat", mail("e"), "person", "user", "on", "2026-12-30", "2025-01-10", "2026-12-31",
              read),
            a("Person F", "Directory", mail("f"), "person", "user", "on", "2026-11-28", "2026-02-02",
              "2026-12-02", read),
            a("Person G", "Directory", mail("g"), "person", "user", "off", "2027-01-14", "2027-01-11", "", read),
            a("Person G", "Chat", mail("g"), "person", "user", "on", "2027-01-14", "2027-01-13", "", read),
            a("Person H", "Directory", mail("h"), "person", "admin", "on", "2027-01-14", "2023-01-01", "", read),
            a("Person H", "Password manager", mail("h"), "person", "admin", "on", "2027-01-14", "2023-01-01",
              "", read),
            a("Person H", "Finance tool", mail("h"), "person", "user", "on", "2026-06-01", "2023-01-01"),
            a("", "Code hosting", "build-bot", "service", "admin", "n/a", "", "2025-06-01", "", "2026-09-01"),
            a("Person H", "Mail and files", mail("info"), "shared", "user", "on", "2027-01-14", "2023-01-01",
              "", read),
            a("Person A", "Mail and files", "designer@studio-b.example", "guest", "user", "not known",
              "2026-08-01", "2026-07-01", "", read)]),
        "steps": clean([
            s("Person C", "onboard", "before day one", "Contract signed with its protections", "", "",
              "Operations lead", "2027-01-18", "confirmed", "2027-01-08", "contract register, row Person C", 1),
            s("Person C", "onboard", "before day one", "Order the laptop", "", "", "Operations lead",
              "2027-01-12", "asked", "", "", 2),
            s("Person C", "onboard", "before day one", "Create the directory account", "Directory",
              "Create c@company-a.example, groups: staff, engineering", "Operations lead", "2027-01-20",
              "to do", "", "", 3),
            s("Person C", "onboard", "day one", "Multi-factor sign-in set up", "Directory",
              "Person C enrols a second factor", "Operations lead", "2027-01-25", "to do", "", "", 4),
            s("Person G", "onboard", "day one", "Multi-factor sign-in set up", "Directory",
              "Person G enrols a second factor", "Operations lead", "2027-01-11", "asked", "", "", 1),
            s("Person G", "onboard", "first week", "Security basics completed", "", "", "Person A",
              "2027-01-14", "to do", "", "", 2),
            s("Person G", "onboard", "first week", "Acceptable use policy acknowledged in writing", "", "",
              "Person A", "2027-01-18", "to do", "", "", 3),
            s("Person D", "offboard", "before last day", "Transfer ownership of the design files",
              "Mail and files", "Move ownership from d@company-a.example to the Operations lead",
              "Operations lead", "2027-01-29", "to do", "", "", 1),
            s("Person D", "offboard", "last day", "Disable sign-in", "Directory",
              "Disable d@company-a.example", "Operations lead", "2027-01-31", "to do", "", "", 4),
            s("Person E", "offboard", "last day", "Disable sign-in", "Directory",
              "Disable e@company-a.example", "Operations lead", "2026-12-31", "asked", "", "", 4),
            s("Person E", "offboard", "before last day", "Transfer ownership of the customer files",
              "Mail and files", "Move ownership from e@company-a.example to the Operations lead",
              "Operations lead", "2026-12-28", "done", "2026-12-29", "", 1),
            s("Person F", "offboard", "last day", "Disable sign-in", "Directory",
              "Disable f@company-a.example", "Operations lead", "2026-11-30", "confirmed", "2026-12-02",
              "directory export read 2026-12-02", 4),
            s("Person B", "move", "role change", "Remove admin on Chat", "Chat",
              "b@company-a.example from admin to user", "Operations lead", "2027-01-20", "to do", "", "", 1),
            s("", "review", "review", "Name an owner for build-bot or remove it", "Code hosting",
              "build-bot: owner or removal", "Engineer", "2027-01-22", "to do", "", "", 1)]),
        "training": clean([
            t("Person A", "Security basics", "training", "2", "2025-03-08", "2026-02-01", 12),
            t("Person A", "Acceptable use policy", "policy", "2025", "2025-03-08", "2025-03-05", ""),
            t("Person B", "Security basics", "training", "2", "2024-06-08", "2025-12-01", 12),
            t("Person G", "Security basics", "training", "2", "2027-01-14", "", 12),
            t("Person G", "Data protection", "training", "1", "2027-01-18", "", ""),
            t("Person C", "Security basics", "training", "2", "2027-03-01", "", 12),
            t("Person H", "AI use policy", "policy", "1", "2026-10-15", "2026-10-01", ""),
            t("Person H", "Security basics", "training", "2", "2026-03-01", "2026-03-01", 24)]),
        "devices": clean([dict(zip(("device", "kind", "serial", "person", "given", "encrypted", "managed",
                                    "returned", "wiped"), row)) for row in (
            ("Laptop 01", "laptop", "SN-0001", "Person A", "2025-03-01", "yes", "yes", "", ""),
            ("Laptop 02", "laptop", "SN-0002", "Person E", "2025-01-10", "yes", "yes", "", ""),
            ("Laptop 03", "laptop", "SN-0003", "Person F", "2026-02-02", "yes", "no", "2026-11-30", ""),
            ("Laptop 04", "laptop", "SN-0004", "Person D", "2026-05-01", "not known", "no", "", ""),
            ("Laptop 05", "laptop", "SN-0005", "Person G", "2027-01-11", "no", "yes", "", ""),
            ("Key 01", "security key", "SN-0101", "", "", "", "", "", ""))]),
        "exceptions": clean([dict(zip(("exception", "person", "system", "access", "reason", "owner",
                                       "granted", "end", "closed"), row)) for row in (
            ("Customer records for the rebrand", "Person D", "Customer records", "user",
             "Needs customer logos for the rebrand", "Operations lead", "2026-11-01", "2027-01-31", ""),
            ("Chat admin during the migration", "Person B", "Chat", "admin", "Ran the chat migration",
             "Operations lead", "2026-09-01", "2026-12-01", ""),
            ("Code hosting admin", "Person A", "Code hosting", "admin", "Release manager", "Person H",
             "2025-03-01", "", "2026-01-10"),
            ("Guest from the design studio", "Person A", "Mail and files", "guest on one folder",
             "Shared design folder", "Person A", "2026-07-01", "", ""))]),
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
    for tab in LISTS:
        ws, cols = wb[tab], COLS[tab]
        ck.ok([c.value for c in ws[1]] == [h for _, h, _, _ in cols], f"{tab}: header in row 1")
        ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref, f"{tab}: frozen and filtered")
        ck.ok(max(len(h) for _, h, _, _ in cols) <= 14, f"{tab}: short headers")
        ck.ok(ws.max_row == n + 1, f"{tab}: formulas ready on {n} rows, found {ws.max_row - 1}")
    need = {"Company", "AsOf", "LastReview", "ReviewDays", "NextReview", "LeadDays", "StepLead",
            "InactiveDays", "ReadyDays", "DeviceDays", "TargetFull", "TargetRemove", "TargetTraining"}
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
                    if v.startswith("=") and c.data_type == "f":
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


def reference(data, as_of):
    """The figures of the opening tab, computed here from the rows, independently of the formulas."""
    d = lambda v: dt.date.fromisoformat(v) if v else None
    rows = lambda tab: data.get(DATA_KEY[tab]) or []
    people, status, role = rows(PEOPLE), {}, {}
    for p in people:
        last, start = d(p.get("last_day")), d(p.get("start"))
        status[p["person"]] = (("left" if last < as_of else "leaving") if last else
                               "no date" if not start else "joining" if start > as_of else "active")
        role[p["person"]] = p.get("role", "")

    def timing(s):
        if s.get("status") in ("confirmed", "not needed"):
            return ""
        if s.get("status") == "done":
            return "confirm"
        due = d(s.get("due"))
        return ("no date" if not due else "late" if due < as_of else
                "due" if due <= as_of + dt.timedelta(days=STEP_LEAD) else "ok")

    steps = [(s, timing(s)) for s in rows(STEPS)]
    exc_state = {}
    for e in rows(EXC):
        end = d(e.get("end"))
        exc_state[e["exception"]] = ("closed" if e.get("closed") else "no end date" if not end else
                                     "expired" if end < as_of else
                                     "ending" if end <= as_of + dt.timedelta(days=LEAD_DAYS) else "live")
    covered = {(e.get("person"), e.get("system")) for e in rows(EXC)
               if exc_state[e["exception"]] in ("live", "ending")}
    matrix = {(m["role"], m["system"]): m.get("level", "") for m in rows(MATRIX)}
    rank = {"user": 1, "admin": 2}
    checks, uses, live = [], [], {}
    for acc in rows(ACCESS):
        person = acc.get("person", "")
        if acc.get("removed"):
            checks.append("removed")
            uses.append("")
            continue
        live[person] = live.get(person, 0) + 1
        seen = d(acc.get("last_sign_in"))
        uses.append("no sign-in" if not seen else "unused" if (as_of - seen).days > INACTIVE_DAYS else "used")
        if person not in status:
            checks.append("no person")
        elif status[person] == "left":
            checks.append("leaver")
        elif acc.get("type") == "guest":
            checks.append("guest")
        elif acc.get("type") in ("shared", "service"):
            checks.append("shared")
        elif rank.get(acc.get("level"), 0) > rank.get(matrix.get((role[person], acc["system"]), "none"), 0):
            checks.append("exception" if (person, acc["system"]) in covered else "beyond matrix")
        else:
            checks.append("ok")
    no_mfa = sum(1 for acc in rows(ACCESS) if acc.get("mfa") == "off" and not acc.get("removed"))
    open_steps = {p["person"]: sum(1 for s, t in steps if s.get("person") == p["person"] and t) for p in people}
    late_steps = {p["person"]: sum(1 for s, t in steps if s.get("person") == p["person"] and t == "late")
                  for p in people}
    pcheck, days_full, days_remove = {}, [], {}
    for p in people:
        name, st = p["person"], status[p["person"]]
        pcheck[name] = (("still has access" if live.get(name, 0) else
                         "confirm removal" if not p.get("removed") else "ok") if st == "left" else
                        "steps late" if late_steps[name] else "ok")
        if p.get("start") and p.get("full_access"):
            days_full.append((d(p["full_access"]) - d(p["start"])).days)
        if p.get("last_day"):
            if p.get("removed"):
                days_remove[name] = max(0, (d(p["removed"]) - d(p["last_day"])).days)
            elif d(p["last_day"]) < as_of:
                days_remove[name] = (as_of - d(p["last_day"])).days
    current = {c["item"]: c.get("version", "") for c in data.get("content") or []}
    states = []
    for t in rows(TRAIN):
        due, done = d(t.get("due")), d(t.get("completed"))
        soon = as_of + dt.timedelta(days=LEAD_DAYS)
        if not done:
            states.append("no date" if not due else "late" if due < as_of else "due" if due <= soon else "ok")
        elif current.get(t["item"]) and t.get("version", "") != current[t["item"]]:
            states.append("old version")
        elif not t.get("renew"):
            states.append("done")
        else:
            months = done.year * 12 + done.month - 1 + t["renew"]
            nxt = dt.date(months // 12, months % 12 + 1, done.day)
            states.append("late" if nxt < as_of else "due" if nxt <= soon else "done")
    dstate = []
    for dev in rows(DEV):
        st = status.get(dev.get("person"), "")
        dstate.append(("to wipe" if not dev.get("wiped") else "returned") if dev.get("returned") else
                      "in stock" if not dev.get("person") else
                      "to return" if st == "left" else "return due" if st == "leaving" else "in use")
    sread = []
    for sy in rows(SYS):
        seen = d(sy.get("last_read"))
        sread.append("not read" if not seen else "stale" if (as_of - seen).days > REVIEW_DAYS else "ok")
    n_late = sum(1 for _, t in steps if t == "late")
    needs = [sum(1 for v in pcheck.values() if v == "still has access"),
             sum(1 for v in pcheck.values() if v == "confirm removal"),
             checks.count("no person"), checks.count("beyond matrix"), no_mfa, uses.count("unused"),
             sum(1 for v in exc_state.values() if v in ("expired", "no end date")),
             n_late, sum(1 for _, t in steps if t == "confirm"),
             states.count("late") + states.count("old version"),
             dstate.count("to return") + dstate.count("to wipe"),
             sread.count("not read") + sread.count("stale")]
    by_status = [[sum(1 for p in people if status[p["person"]] == st and p.get("type") == kind)
                  for kind in PERSON_TYPES[:4]] + [sum(1 for p in people if status[p["person"]] == st)]
                 for st in PEOPLE_STATUS]
    phases = [[sum(1 for s, t in steps if s.get("phase") == ph and t),
               sum(1 for s, t in steps if s.get("phase") == ph and t == "late"),
               sum(1 for s, t in steps if s.get("phase") == ph and t == "confirm")] for ph in PHASES]
    last_review = d(data.get("last_review"))
    return {
        "needs": needs, "status": by_status, "phases": phases,
        "full": round(sum(days_full) / len(days_full), 1) if days_full else "no data",
        "remove": max(days_remove.values()) if days_remove else "no data",
        "training": (states.count("done") + states.count("due")) / len(states) if states else "no data",
        "next_review": last_review + dt.timedelta(days=REVIEW_DAYS) if last_review else None,
        "progress": [p["person"] for p in people
                     if status[p["person"]] in ("joining", "leaving") or open_steps[p["person"]]],
        "left": [p["person"] for p in people if pcheck[p["person"]] == "still has access"],
        "overdue": [s["step"] for s, t in steps if t == "late"],
        "counts": {st: sum(1 for v in status.values() if v == st) for st in PEOPLE_STATUS},
    }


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
    s0 = book["status"]
    got = [[num(s0 + k, 8 + j) for j in range(5)] for k in range(4)]
    ck.ok(got == ref["status"], f"{tag}: people by status {got}, expected {ref['status']}")
    ck.ok([num(s0 + 4, 8 + j) for j in range(5)] == [sum(col) for col in zip(*ref["status"])],
          f"{tag}: the All row")
    p0 = book["phases"]
    got = [[num(p0 + k, 8), num(p0 + k, 9), num(p0 + k, 11)] for k in range(len(PHASES))]
    ck.ok(got == ref["phases"], f"{tag}: open steps by phase {got}, expected {ref['phases']}")
    ck.ok(all(num(p0 + k, 10) == ref["phases"][k][0] - ref["phases"][k][1] for k in range(len(PHASES))),
          f"{tag}: On time is Open less Late")
    m0, val = book["measures"], lambda k: ws.cell(row=book["measures"] + k, column=8).value
    same = lambda a, b: a == b if isinstance(b, str) or isinstance(a, str) else abs(a - b) < 0.051
    ck.ok(same(val(0), ref["full"]), f"{tag}: start to full access {val(0)}, expected {ref['full']}")
    ck.ok(val(1) == ref["needs"][7], f"{tag}: steps overdue {val(1)}")
    ck.ok(same(val(2), ref["remove"]), f"{tag}: last day to removed {val(2)}, expected {ref['remove']}")
    ck.ok(val(3) == ref["needs"][4], f"{tag}: accounts without multi-factor sign-in {val(3)}")
    got = val(4).date() if isinstance(val(4), dt.datetime) else val(4)
    ck.ok(got == (ref["next_review"] or "none recorded"), f"{tag}: next review {got}, expected {ref['next_review']}")
    ck.ok(same(val(5), ref["training"]) if isinstance(ref["training"], str) else
          abs(val(5) - ref["training"]) < 0.001, f"{tag}: training complete {val(5)}, expected {ref['training']}")
    readings = [ws.cell(row=m0 + k, column=10).value for k in range(6)]
    ck.ok(all(r in ("on target", "off target", "no data") for r in readings), f"{tag}: readings {readings}")
    for key, empty in (("progress", "None in progress"), ("left", "None"), ("overdue", "None overdue")):
        got = [ws.cell(row=book[key] + k, column=1).value for k in range(LIST_ROWS)]
        want = (ref[key] or [empty])[:LIST_ROWS]
        ck.ok([g for g in got if g] == want, f"{tag}: list {key} {got}, expected {want}")
    line, c = ws["A1"].value or "", ref["counts"]
    ck.ok(as_of.isoformat() in line and f"{c['active']} active, {c['joining']} joining, {c['leaving']} leaving"
          in line and f"{ref['needs'][0]} left and still with access" in line, f"{tag}: state line: {line}")
    nxt = ref["next_review"].isoformat() if ref["next_review"] else "none recorded"
    ck.ok(nxt in (ws["A2"].value or ""), f"{tag}: review line: {ws['A2'].value}, expected {nxt}")
    total = sum(p[0] for p in ref["phases"])
    finding = ws.cell(row=book["finding"], column=7).value or ""
    ck.ok(finding.startswith(f"{total} steps open" if total else "No step is open"),
          f"{tag}: the chart's finding: {finding}")


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="access-register-")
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
    bad_rows = (
        {"people": [{"person": "x", "type": "friend"}]}, {"steps": [{"step": "x", "due": "soon"}]},
        {"people": [{"person": "x", "status": "left"}]}, {"extra": []}, {"access": [{"person": "x"}]},
        {"matrix": [{"role": "x", "system": "y", "level": "owner"}]},
        {"matrix": [{"role": "x", "system": "y"}, {"role": "x", "system": "y"}]},
        {"training": [{"person": "x", "item": "y", "renew": 0}]},
        {"steps": [{"step": "Join the vault", "note": "https://vault.company-a.example/invitation/ABC"}]},
        {"steps": [{"step": "First sign-in", "note": "password: Winter-2027"}]},
        {"people": [{"person": "x", "note": "call +41 79 555 01 02"}]},
        {"steps": [{"step": "Tell the office manager on (555) 010-0199"}]},
        {"content": [{"item": "Policy", "where": "https://docs.company-a.example/p?token=abc"}]})
    for bad in bad_rows:
        try:
            make(os.path.join(work, "bad.xlsx"), data=bad, rows=n, force=True)
            ck.ok(False, f"bad data accepted: {bad}")
        except RegisterError:
            ck.ok(True, "")
    make(os.path.join(work, "fine.xlsx"), rows=n, force=True, data={
        "content": [{"item": "Policy", "where": "https://handbook.company-a.example/security"}],
        "devices": [{"device": "Laptop 9", "serial": "555-010-0199"}],
        "steps": [{"step": "Ask the Operations lead for the vault invitation, in person", "due": "2027-01-20"}]})
    ck.ok(True, "")
    page_bad, page_ok = os.path.join(work, "page-bad.html"), os.path.join(work, "page-ok.html")
    with open(page_bad, "w", encoding="utf8") as fh:
        fh.write("<h1>Day one</h1>\n<p>Join the vault: https://vault.company-a.example/invitation/ABC</p>\n"
                 "<p>Then message the office on +41 79 555 01 02.</p>\n<p>Password: Winter-2027</p>\n")
    with open(page_ok, "w", encoding="utf8") as fh:
        fh.write("<style>p { margin: 100 200 3000 }</style>\n<h1>Day one</h1>\n<p>The access administrator "
                 "sends the invitation to your work address on 2027-01-25.</p>\n"
                 "<p><a href=\"https://handbook.company-a.example/security\">Security basics</a></p>\n")
    ck.ok(scan(page_bad) == [(2, "an invitation or sign-in link"), (3, "a phone number"), (4, "a secret")],
          f"a page with a link, a number and a password: {scan(page_bad)}")
    ck.ok(scan(page_ok) == [], f"a clean page passes the scan: {scan(page_ok)}")
    check_structure(a, ck, n)
    make(empty, company="Company A", rows=n, as_of=as_of.isoformat(), date="2027-01-15", force=True)
    check_structure(empty, ck, n)
    upd = os.path.join(work, "updated.xlsx")
    shutil.copyfile(a, upd)
    patch = {
        "last_review": "2027-01-15",
        "content": [{"item": "Security basics", "version": "3"},
                    {"item": "Code of conduct", "version": "1", "where": "Handbook, Policies"}],
        "people": [{"person": "Person E", "removed": "2027-01-15"},
                   {"person": "Person I", "type": "employee", "role": "Sales", "start": "2027-02-01"}],
        "access": [{"system": "Directory", "account": "e@company-a.example", "removed": "2027-01-15"},
                   {"system": "Customer records", "account": "e@company-a.example", "removed": "2027-01-15"},
                   {"system": "Code hosting", "account": "build-bot", "person": "Person A"},
                   {"system": "Directory", "account": "g@company-a.example", "mfa": "on"}],
        "steps": [{"person": "Person E", "step": "Disable sign-in", "status": "confirmed",
                   "done_on": "2027-01-15", "evidence": "directory export read 2027-01-15"},
                  {"person": "", "step": "Name an owner for build-bot or remove it", "status": "confirmed"},
                  {"person": "Person I", "flow": "onboard", "phase": "before day one", "step": "=1+1",
                   "due": "2027-01-28", "status": "to do"}],
        "training": [{"person": "Person G", "item": "Security basics", "version": "3",
                      "completed": "2027-01-15"}],
        "devices": [{"device": "Laptop 02", "returned": "2027-01-15"}],
        "exceptions": [{"exception": "Chat admin during the migration", "closed": "2027-01-15"},
                       {"exception": "Guest from the design studio", "end": "2027-06-30"}]}
    plan = update(upd, patch)
    ck.ok(len(plan) == 28 and digest(upd) == digest(a),
          f"a dry run plans {len(plan)} changes and writes nothing")
    update(upd, patch, write=True, date="2027-01-15")
    ck.ok(digest(upd) != digest(a) and update(upd, patch) == [], "an update is written once, then nothing is left")
    check_structure(upd, ck, n)
    wb = load_workbook(upd)
    hit = [c for c in wb[STEPS]["D"] if c.value == "=1+1"]
    ck.ok(len(hit) == 1 and hit[0].data_type == "s", "text that starts with = stays text")
    ck.ok(wb[PEOPLE]["A10"].value == "Person I" and wb[PEOPLE]["K10"].value.startswith("=IF("),
          "a new row lands on the first empty row, beside its formulas")
    for bad in ({"people": [{"person": "x", "check": "ok"}]}, {"access": [{"account": "x"}]},
                {"steps": [{"person": "Person E", "step": "Disable sign-in", "note": "token: abc123"}]}):
        try:
            update(upd, bad)
            ck.ok(False, f"bad update accepted: {bad}")
        except RegisterError:
            ck.ok(True, "")
    if with_recalc:
        check_values(recalculate(a, os.path.join(work, "recalc")), book, ck, sample(), as_of, "sample")
        check_values(recalculate(upd, os.path.join(work, "recalc")), book, ck, merged(sample(), patch),
                     as_of, "updated")
        ws = load_workbook(recalculate(empty, os.path.join(work, "recalc")), data_only=True)[DASH]
        ck.ok(all((ws.cell(row=book["needs"][0] + k, column=2).value or 0) == 0
                  for k in range(book["needs"][1])), "empty register: every Needs you count is 0")
        ck.ok(ws.cell(row=book["progress"], column=1).value == "None in progress", "empty register: no list")
        ck.ok("0 active" in (ws["A1"].value or ""), f"empty register: state line: {ws['A1'].value}")
        ck.ok(ws.cell(row=book["finding"], column=7).value == "No step is open.", "empty register: no step")
        ck.ok([ws.cell(row=book["measures"] + k, column=10).value for k in (0, 2, 4, 5)] == ["no data"] * 4,
              "empty register: a measure with no rows reads no data")
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print(f"selftest: {ck.passed} checks passed, {len(ck.failed)} failed"
          + ("" if with_recalc else " (structure only: add --recalc for the LibreOffice recalculation)"))
    for line in ck.failed[:40]:
        print("  FAILED:", line)
    return not ck.failed


def parser():
    p = argparse.ArgumentParser(description="Build the team and access register.")
    p.add_argument("--out", help="the workbook to write, team-access-register.xlsx")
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
    p.add_argument("--scan", nargs="+", metavar="FILE", help="look in pages and plans for a secret, an "
                   "invitation link or a phone number: exit 1 on a hit")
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
        if args.scan:
            hits = [(path, n, kind) for path in args.scan for n, kind in scan(path)]
            for path, n, kind in hits:
                print(f"{path}, line {n}: {kind}. Say where to get it and from whom, by role.")
            print(f"scan: {len(args.scan)} files, {len(hits)} hits")
            return 1 if hits else 0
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
    except (RegisterError, json.JSONDecodeError, OSError) as err:
        sys.stderr.write(f"error: {err}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
