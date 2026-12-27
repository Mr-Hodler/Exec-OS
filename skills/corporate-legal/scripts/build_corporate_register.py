#!/usr/bin/env python3
"""Build the corporate register workbook of a company or a group.

    python3 build_corporate_register.py --out corporate-register.xlsx --company "Group A"
    python3 build_corporate_register.py --out corporate-register.xlsx --data rows.json
    python3 build_corporate_register.py --update corporate-register.xlsx --data rows.json          # the plan
    python3 build_corporate_register.py --update corporate-register.xlsx --data rows.json --write
    python3 build_corporate_register.py --template                    # the JSON of rows to fill, on stdout
    python3 build_corporate_register.py --dump corporate-register.xlsx   # the typed rows of a register, as JSON
    python3 build_corporate_register.py --docx-tables old-calendar.docx  # the tables of a document, as JSON
    python3 build_corporate_register.py --selftest                    # structure checks, no office suite needed
    python3 build_corporate_register.py --selftest --recalc           # plus a LibreOffice recalculation

Tabs, in this order: Company at a glance, Entities, Books, Resolutions, Authority, Intercompany,
Restructuring, Tax map, Insurance, Incentive plans, Awards, Calendar, Notes.

Each register tab is one table: header in row 1, one row per record, room for 300 records. Facts are
typed; every Timing column, every rank column and the whole opening tab are formulas. The opening tab
reads the date in Notes (As of), which is TODAY() unless --as-of fixes it.

Incentive plans holds one row per plan of any instrument. Awards holds one row per award that is not
equity (cash, phantom shares, an asset in kind): an option or share grant stays in the cap table
workbook, where it counts in the fully diluted total. Vested, unvested, the next vesting date and what
is still owed are formulas on the typed schedule. What is owed is counted in the award's own currency or
unit, or at a typed reference value that carries its source and date, and is never added across
currencies or units. Check says in words what is wrong with a plan or an award.

--data is a JSON object: "notes" (company, jurisdiction, reference_standard, last_health_check, profile)
and one list of rows per tab, each row an object of header to value. Dates are "YYYY-MM-DD". Formula
columns are never given. --template prints the headers and the allowed words.

The script builds the register once. After that, rows are written in place with --update, by this
skill and by the other legal skills that add their dates to Calendar: a row that matches an existing one
on its key columns is changed in the fields given, any other row goes to the first empty row. Without
--write it prints the plan and changes nothing. Nothing is ever deleted or blanked. To change the
structure of a register that people have typed in: --dump it, then build again with --data and --force.

Standard library plus openpyxl. The same arguments and the same --date give the same file, byte for
byte. Formulas use functions that Excel, Google Sheets and LibreOffice all have. The script refuses to
overwrite an existing file unless --force. Nothing here is a rule of law: the words and the default of
one year between two checks are housekeeping conventions.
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
from xml.etree import ElementTree

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.text import RichText
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
    from openpyxl.drawing.text import (CharacterProperties, Font as DrawingFont, Paragraph,
                                       ParagraphProperties)
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as L
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.worksheet.hyperlink import Hyperlink
    from openpyxl.worksheet.properties import PageSetupProperties
except ImportError:  # pragma: no cover
    sys.stderr.write("build_corporate_register.py needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.2.0"
NAME = "build_corporate_register.py"

TAB_DASH, TAB_ENT, TAB_RES, TAB_AUTH = "Company at a glance", "Entities", "Resolutions", "Authority"
TAB_IC, TAB_TAX, TAB_INS, TAB_CAL, TAB_NOTES = "Intercompany", "Tax map", "Insurance", "Calendar", "Notes"
TAB_BOOKS, TAB_RST = "Books", "Restructuring"
TAB_PLANS, TAB_AWARDS = "Incentive plans", "Awards"
# Books and Restructuring came in 1.1.0, the incentive tabs in 1.2.0: an older register lacks them until
# it is carried over.
ADDED_TABS = (TAB_BOOKS, TAB_RST, TAB_PLANS, TAB_AWARDS)
TABS = (TAB_DASH, TAB_ENT, TAB_BOOKS, TAB_RES, TAB_AUTH, TAB_IC, TAB_RST, TAB_TAX, TAB_INS, TAB_PLANS,
        TAB_AWARDS, TAB_CAL, TAB_NOTES)
DATA_TABS = TABS[1:-1]

CAP = 300                       # records a tab holds; rows 2 to CAP + 1
FIRST, LAST = 2, CAP + 1
RECHECK_DAYS = 365              # default distance between two checks (standards/legal-desk.md, section 3)
NEXT_DAYS = 90                  # horizon of the Next dates block
CLOSING = "Prepared for review by counsel. Not legal or tax advice."

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND, C_LINK = "000000", "E3E8EF", "F7F9FB", "1155CC"
C_ACCENT, C_GREY = "1F2933", "B8C2CC"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
FMT_DATE, FMT_INT, FMT_NUM, FMT_PCT = "yyyy-mm-dd", "0", "#,##0", "0.0%"
FMT_DEC, FMT_PCT3 = "#,##0.00##", "0.000%"     # an amount or a fraction of a unit; a share of a schedule
FORBIDDEN_FUNCTIONS = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY",
                       "LAMBDA", "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY", "TEXT")

SLOTS = {"needs": 9, "res": 6, "group": 10, "next": 6, "ins": 6, "months": 12, "phases": 4, "units": 4}
STEP_OPEN = ("open", "late", "no due date", "ruling first")   # Timing of a restructuring step still to do
INSTRUMENTS = ("options", "shares with vesting", "phantom shares", "cash plan", "award in kind")
EQUITY = INSTRUMENTS[:2]        # counted in the cap table workbook, never as a commitment here
PURPOSES = ("retain", "reward a result", "share in an exit", "align with owners")
IN_ORDER = "in order"           # what Check reads when nothing is wrong


class RegisterError(Exception):
    """A problem with the arguments or the data file, reported without a traceback."""


# --------------------------------------------------------------------------------------------------
# The tabs: columns, allowed words, formulas
# --------------------------------------------------------------------------------------------------
# In a formula: [Header] is the cell of that column in the same row, [[Header]] the whole column,
# [[^Header]] that column from its first row down to this one, [[Tab|Header]] a column of another tab,
# ASOF the date every Timing reads.

def col(header, width, kind="text", **extra):
    return dict(h=header, w=width, kind=kind, **extra)


def recheck(next_check, last):
    """The date a check falls due: the typed next check, else one year after the last one."""
    return f'IF({next_check}="",{last}+{RECHECK_DAYS},{next_check})'


def checked(first, checks):
    """The Issues and Check formulas of a tab: how many conditions hold, and which, in words."""
    count = "=IF([%s]=\"\",\"\",%s)" % (first, "+".join(f"IF({c},1,0)" for c, _ in checks))
    words = "&".join(f'IF({c},"; {m}","")' for c, m in checks)
    return count, f'=IF([{first}]="","",IF([Issues]=0,"{IN_ORDER}",MID({words},3,600)))'


_EQUITY = "OR(" + ",".join(f'[Instrument]="{w}"' for w in EQUITY) + ")"
_OF_PLAN = "[[Awards|Plan]],[Plan]"
_SAME_UNIT = _OF_PLAN + ",[[Awards|Unit]],[Unit]"
_DROPPED = ',[[Awards|Status]],"dropped"'
# What is wrong with a plan, in the order it is read out.
PLAN_CHECKS = [
    ('[Instrument]=""', "no instrument"),
    ('[Purpose]=""', "purpose not stated"),
    ('AND(OR([Status]="in force",N([Awards])>0),OR([Resolution]="",[Approved on]=""))', "no approval recorded"),
    ('AND(N([Awards])>0,[Status]<>"in force",[Status]<>"closed")', "awards under a plan not in force"),
    (f'AND(NOT({_EQUITY}),OR([Pool]="",[Unit]=""))', "no pool or unit"),
    ('ROUND(N([Unallocated]),6)<0', "awarded above the pool"),
    (f'AND([Unit]<>"",N([Awards])>COUNTIFS({_SAME_UNIT})-COUNTIFS({_SAME_UNIT}{_DROPPED}))',
     "an award is in another unit than the pool"),
    ('[Leavers]<>"all stated"', "leaver cases not all stated"),
    ('[Rules]<>"complete"', "plan rules incomplete or not read"),
    ('AND(OR([Instrument]="phantom shares",[Instrument]="award in kind"),[Valuation]="")', "no valuation rule"),
    ('[Owner]=""', "no owner"),
]
# A reference value counts only with its currency, its source and its date.
_VALUED = 'AND([Reference value]<>"",[Value in]<>"",[Source]<>"",[As of]<>"")'
_STOPPED = 'OR([Ended on]<>"",[Status]="ended")'
_BEFORE_CLIFF = "[Months]<N([Cliff (months)])"
_WHOLE_MONTHS = "((YEAR([To date])-YEAR([Vest start]))*12+MONTH([To date])-MONTH([Vest start]))"
# What is wrong with an award, in the order it is read out.
AWARD_CHECKS = [
    ('[Plan]=""', "no plan recorded"),
    (f'AND([Plan]<>"",ISNA(MATCH([Plan],[[{TAB_PLANS}|Plan]],0)))', f"plan not on {TAB_PLANS}"),
    (_EQUITY, "equity award: its home is the cap table"),
    ('OR([Resolution]="",[Approved on]="")', "no approval recorded"),
    ('OR([Employer]="",[Grantor]="")', "no employer or grantor recorded"),
    ('AND([Employer]<>"",[Grantor]<>"",[Employer]<>[Grantor],OR([Recharge]="",ISNA(MATCH([Recharge],'
     f'[[{TAB_IC}|Agreement]],0))))', "grantor is not the employer and no recharge recorded"),
    ('[Signed]=""', "agreement not signed"),
    ('[Leavers]<>"all stated"', "leaver cases not all stated"),
    ('OR([Units]="",[Unit]="")', "no units or unit"),
    ('[Vest start]=""', "no vesting schedule"),
    ('AND([Sched. %]<>"",ROUND(N([Sched. %]),6)<>1)', "schedule does not sum to 100 percent"),
    (f'AND([Reference value]<>"",NOT({_VALUED}))', "reference value without source, date or currency"),
    ('AND([Vested]<>"",ROUND(N([Settled])-N([Vested]),6)>0)', "settled above vested"),
    ('AND([Status]="ended",[Ended on]="")', "ended with no date"),
    ('[Owner]=""', "no owner"),
]
PLAN_ISSUES, PLAN_CHECK = checked("Plan", PLAN_CHECKS)
AWARD_ISSUES, AWARD_CHECK = checked("Award", AWARD_CHECKS)

SPECS = {
    TAB_ENT: dict(
        what="One row per company of the group: what it is for, who holds it, who signs, where it is "
             "resident, and when the official register was last read.",
        cols=[
            col("Entity", 26), col("Role", 13, "list", words=(
                "holding", "operating", "IP holder", "financing", "services", "dormant", "other")),
            col("Form", 12), col("Seat", 14), col("Jurisdiction", 14), col("Reg. no.", 16),
            col("Held by", 20), col("% held", 9, "pct"), col("Purpose", 32, "long"),
            col("Directors", 22), col("Signs", 18), col("Tax residence", 14), col("Substance", 32, "long"),
            col("Register read", 13, "date"), col("Next check", 12, "date"),
            col("Timing", 11, "formula", f='=IF([Entity]="","",IF([Register read]="","not read",IF('
                + recheck("[Next check]", "[Register read]") + '<ASOF,"check","read")))',
                chips={"read": "green", "check": "amber", "not read": "amber"}),
            col("Register", 10, "link", label="register"), col("URL", 30, "url"),
        ]),
    TAB_RES: dict(
        what="One row per decision of the board or the shareholders: what was decided, whether a consent "
             "was needed and under which clause, who carries it out, by when, and whether it is done.",
        cols=[
            col("Decision", 40, "long"), col("Entity", 18),
            col("Body", 13, "list", words=("board", "shareholders")),
            col("Form", 12, "list", words=("meeting", "circular", "universal")),
            col("Date", 12, "date"), col("Consent needed", 24, "long"), col("Basis", 24, "long"),
            col("Vote", 14), col("Owner", 14), col("Due", 12, "date"),
            col("Status", 10, "list", words=("open", "done", "dropped")), col("Done on", 12, "date"),
            col("Timing", 12, "formula", f='=IF([Decision]="","",IF([Status]="done","done",IF([Status]='
                '"dropped","dropped",IF([Due]="","no due date",IF([Due]<ASOF,"late","open")))))',
                chips={"done": "green", "no due date": "amber", "late": "red"}),
            col("Needs you no.", 9, "formula", fmt=FMT_INT,
                f='=IF([Needs key]="","",COUNTIF([[Needs key]],"<"&[Needs key])'
                  '+COUNTIF([[Calendar|Needs key]],"<"&[Needs key])+1)'),
            col("Open no.", 8, "formula", fmt=FMT_INT,
                f='=IF([Open key]="","",COUNTIF([[Open key]],"<"&[Open key])+1)'),
            col("Needs key", 11, "formula", fmt=FMT_INT,
                f='=IF([Timing]="late",[Due]*1000+500+ROW(),"")'),
            col("Open key", 11, "formula", fmt=FMT_INT,
                f='=IF(OR([Timing]="open",[Timing]="late",[Timing]="no due date"),'
                  'IF([Due]="",99999,[Due])*1000+ROW(),"")'),
            col("Minutes", 10, "link", label="minutes"), col("URL", 30, "url"),
        ]),
    TAB_AUTH: dict(
        what="The signing authority matrix: who may sign what for which entity, alone or jointly, up to "
             "what amount, after which approval, and where that power comes from.",
        cols=[
            col("Act", 32, "long"), col("Entity", 18), col("Up to", 12, "num"), col("Currency", 9),
            col("Who", 20), col("Mode", 10, "list", words=("alone", "jointly")), col("With", 18),
            col("Prior approval", 14, "list", words=("none", "board", "shareholders", "other")),
            col("Basis", 30, "long"), col("Since", 12, "date"), col("Checked", 12, "date"),
            col("Next check", 12, "date"),
            col("Timing", 12, "formula", f='=IF([Act]="","",IF([Basis]="","no basis",IF([Checked]="",'
                '"not checked",IF(' + recheck("[Next check]", "[Checked]") + '<ASOF,"check","checked"))))',
                chips={"checked": "green", "check": "amber", "not checked": "amber", "no basis": "red"}),
        ]),
    TAB_IC: dict(
        what="One row per agreement between two companies of the group: what is supplied, at what "
             "price, what supports that price, and when it was last reviewed.",
        cols=[
            col("Agreement", 28), col("Type", 14, "list", words=(
                "services", "IP licence", "loan", "cash pooling", "cost sharing", "secondment",
                "guarantee", "other")),
            col("Provider", 18), col("Recipient", 18), col("Price", 24, "long"), col("Method", 18),
            col("Support", 30, "long"), col("Signed", 12, "date"), col("Term", 14),
            col("Last review", 12, "date"), col("Next review", 12, "date"), col("Owner", 14),
            col("Status", 10, "list", words=("draft", "signed", "ended")),
            col("Timing", 12, "formula", f='=IF([Agreement]="","",IF([Status]="ended","ended",IF([Signed]'
                '="","not signed",IF([Support]="","no support",IF('
                + recheck("[Next review]", 'IF([Last review]="",[Signed],[Last review])')
                + '<ASOF,"review","reviewed")))))',
                chips={"reviewed": "green", "review": "amber", "no support": "amber", "not signed": "red"}),
            col("File", 10, "link", label="file"), col("URL", 30, "url"),
        ]),
    TAB_TAX: dict(
        what="The corporate tax map, prepared for the tax adviser: which tax arises where and on what, "
             "the question, the rule as read from the official source with the date, and the answer.",
        cols=[
            col("Tax", 24), col("Entity", 18), col("Jurisdiction", 14), col("On what", 26, "long"),
            col("Question", 34, "long"), col("Rule read", 34, "long"), col("Source", 24, "long"),
            col("Read on", 12, "date"),
            col("Status", 16, "list", words=("open question", "read", "not verified", "adviser confirmed")),
            col("Adviser answer", 30, "long"), col("Next check", 12, "date"), col("Owner", 14),
            col("Timing", 16, "formula", f='=IF([Tax]="","",IF(OR([Status]="",[Status]="open question"),'
                '"open question",IF([Status]="not verified","not verified",IF([Read on]="","no date",IF('
                + recheck("[Next check]", "[Read on]") + '<ASOF,"check",[Status])))))',
                chips={"read": "green", "adviser confirmed": "green", "check": "amber",
                       "open question": "amber", "not verified": "amber", "no date": "amber"}),
            col("Link", 10, "link", label="source"), col("URL", 30, "url"),
        ]),
    TAB_INS: dict(
        what="One row per insurance policy: who is insured, what is covered and up to what, what is "
             "excluded, the period, the date to decide the renewal, and what must be notified and when.",
        cols=[
            col("Policy", 26), col("Entity", 18), col("Insurer", 18), col("Broker", 16),
            col("Covers", 30, "long"), col("Limit", 13, "num"), col("Deductible", 12, "num"),
            col("Currency", 9), col("Exclusions", 30, "long"), col("From", 12, "date"),
            col("To", 12, "date"), col("Renew by", 12, "date"), col("Lead (days)", 9, "int"),
            col("Notify", 30, "long"), col("Status", 12, "list", words=("in force", "quote asked", "ended")),
            col("Timing", 12, "formula", f='=IF([Policy]="","",IF([Status]="ended","ended",IF([To]="",'
                '"no end date",IF([To]<ASOF,"expired",IF(IF([Renew by]="",[To],[Renew by])-N([Lead (days)])'
                '<=ASOF,"renew","in force")))))',
                chips={"in force": "green", "renew": "amber", "no end date": "amber", "expired": "red"}),
            col("Renewal no.", 9, "formula", fmt=FMT_INT,
                f='=IF([Renewal key]="","",COUNTIF([[Renewal key]],"<"&[Renewal key])+1)'),
            col("Renewal key", 11, "formula", fmt=FMT_INT,
                f='=IF(OR([Policy]="",[Status]="ended"),"",IF([Renew by]<>"",[Renew by],IF([To]="",99999,'
                  '[To]))*1000+ROW())'),
            col("File", 10, "link", label="policy"), col("URL", 30, "url"),
        ]),
    TAB_CAL: dict(
        what="Every dated obligation of the legal desk, whichever skill wrote it: what, when, how long "
             "before it must be on the table, who owns it, and what has to be done or decided.",
        cols=[
            col("What", 36, "long"), col("Kind", 16, "list", words=(
                "meeting", "filing", "renewal", "notice deadline", "vesting", "insurance", "tax",
                "intercompany review", "gap", "other")),
            col("Entity", 18), col("Date", 12, "date"), col("Lead (days)", 9, "int"), col("Owner", 14),
            col("Action", 34, "long"), col("Basis", 24, "long"), col("From", 18),
            col("Repeats", 10, "list", words=("none", "monthly", "quarterly", "yearly")),
            col("Status", 10, "list", words=("open", "done", "dropped")), col("Done on", 12, "date"),
            col("Timing", 10, "formula", f='=IF([What]="","",IF([Status]="done","done",IF([Status]="dropped",'
                '"dropped",IF([Date]="","no date",IF([Date]<ASOF,"late",IF([Date]-N([Lead (days)])<=ASOF,'
                '"due","later"))))))',
                chips={"done": "green", "due": "amber", "no date": "amber", "late": "red"}),
            col("Needs you no.", 9, "formula", fmt=FMT_INT,
                f='=IF([Needs key]="","",COUNTIF([[Needs key]],"<"&[Needs key])'
                  '+COUNTIF([[Resolutions|Needs key]],"<"&[Needs key])+1)'),
            col("Next no.", 8, "formula", fmt=FMT_INT,
                f='=IF([Next key]="","",COUNTIF([[Next key]],"<"&[Next key])+1)'),
            col("Needs key", 11, "formula", fmt=FMT_INT,
                f='=IF(OR([Timing]="late",[Timing]="due"),[Date]*1000+ROW(),"")'),
            col("Next key", 11, "formula", fmt=FMT_INT,
                f=f'=IF(AND(OR([Timing]="due",[Timing]="later"),[Date]<=ASOF+{NEXT_DAYS}),'
                  '[Date]*1000+ROW(),"")'),
        ]),
    TAB_BOOKS: dict(
        what="One row per book a company keeps itself (share register or register of members, register "
             "of beneficial owners, minutes books, register of resolutions): whether the law asks for it, "
             "who keeps it and where, its last entry, and when it was last reconciled. The official "
             "register is dated on Entities.",
        cols=[
            col("Book", 30), col("Entity", 18), col("Kind", 20, "list", words=(
                "share register", "beneficial owners", "shareholder minutes", "board minutes",
                "resolutions register", "other")),
            col("Required", 12, "list", words=("yes", "no", "not verified")), col("Basis", 28, "long"),
            col("Kept by", 16), col("Where", 26, "long"),
            col("Form", 11, "list", words=("paper", "electronic", "both")),
            col("Last entry", 12, "date"), col("Reconciled", 12, "date"), col("Next check", 12, "date"),
            col("Owner", 14), col("Status", 12, "list", words=("kept", "missing", "not required")),
            col("Timing", 14, "formula", f='=IF([Book]="","",IF([Status]="not required","not required",IF('
                '[Status]="missing","missing",IF([Reconciled]="","not reconciled",IF('
                + recheck("[Next check]", "[Reconciled]") + '<ASOF,"check","reconciled")))))',
                chips={"reconciled": "green", "check": "amber", "not reconciled": "amber", "missing": "red"}),
            col("File", 10, "link", label="book"), col("URL", 30, "url"),
        ]),
    TAB_RST: dict(
        what="One row per step of a restructuring, by phase: what happens, the act and its form, who must "
             "consent, what is filed, which books change, what must move or be told, the tax question and "
             "whether a ruling comes first, what must be true before and after. A phase gate row names the "
             "phase and holds its entry and exit condition.",
        cols=[
            col("Step", 38, "long"), col("Phase", 7, "int"), col("No.", 6, "int"),
            col("Kind", 20, "list", words=(
                "phase gate", "new company", "share contribution", "business contribution",
                "related-party sale", "merger", "split", "conversion", "move of seat", "capital increase",
                "capital reduction", "change of purpose", "change of name", "liquidation", "other")),
            col("Entity", 18), col("Act", 28, "long"), col("Consent", 26, "long"), col("Filing", 26, "long"),
            col("Books", 22, "long"), col("Moves", 26, "long"), col("Tax question", 28, "long"),
            col("Ruling", 12, "list", words=("not needed", "to ask", "asked", "obtained", "not verified")),
            col("Before", 26, "long"), col("After", 26, "long"), col("Depends on", 11),
            col("Irreversible", 12, "list", words=("no", "yes", "not verified")),
            col("Owner", 14), col("Due", 12, "date"), col("Filed on", 12, "date"),
            col("Status", 12, "list", words=("planned", "in progress", "done", "dropped")),
            col("Done on", 12, "date"),
            col("Timing", 12, "formula", f='=IF([Step]="","",IF([Status]="done","done",IF([Status]="dropped",'
                '"dropped",IF(OR([Ruling]="to ask",[Ruling]="asked",[Ruling]="not verified"),"ruling first",'
                'IF([Due]="","no due date",IF([Due]<ASOF,"late","open"))))))',
                chips={"done": "green", "ruling first": "amber", "no due date": "amber", "late": "red"}),
            col("Phase no.", 9, "formula", fmt=FMT_INT, f='=IF([Step]="","",MAX(1,N([Phase])))'),
            col("Open phase", 10, "formula", fmt=FMT_INT,
                f='=IF(OR(' + ",".join(f'[Timing]="{w}"' for w in STEP_OPEN) + '),[Phase no.],"")'),
            col("Gate key", 9, "formula", fmt=FMT_INT, f='=IF([Kind]="phase gate",[Phase no.],"")'),
            col("Filing key", 11, "formula", fmt=FMT_INT,
                f='=IF(AND([Open phase]<>"",[Filing]<>"",[Filed on]=""),IF([Due]="",99999,[Due])*1000+ROW(),"")'),
            col("File", 10, "link", label="file"), col("URL", 30, "url"),
        ]),
    TAB_PLANS: dict(
        what="One row per incentive plan, whatever the instrument: what it is for, its pool or budget "
             "in its own currency or unit, who is eligible, how it vests, whether every leaver case is "
             "stated, how value is measured, the approval, the owner. The pool and the grants of an "
             "option or share plan stay in the cap table workbook.",
        cols=[
            col("Plan", 24), col("Instrument", 18, "list", words=INSTRUMENTS),
            col("Purpose", 16, "list", words=PURPOSES), col("Entity", 18),
            col("Pool", 13, "num", fmt=FMT_DEC), col("Unit", 14), col("Eligible", 24, "long"),
            col("Vesting", 28, "long"),
            col("Leavers", 13, "list", words=("all stated", "some missing", "not read")),
            col("Valuation", 28, "long"), col("Rules", 11, "list", words=("complete", "gaps", "not read")),
            col("Gaps", 28, "long"), col("Resolution", 24, "long"), col("Approved on", 12, "date"),
            col("Owner", 14), col("Next check", 12, "date"),
            col("Status", 10, "list", words=("draft", "in force", "closed")),
            col("Awards", 8, "formula", fmt=FMT_INT,
                f=f'=IF([Plan]="","",COUNTIFS({_OF_PLAN})-COUNTIFS({_OF_PLAN}{_DROPPED}))'),
            col("Awarded", 13, "formula", fmt=FMT_DEC,
                f=f'=IF(OR([Plan]="",[Unit]=""),"",SUMIFS([[Awards|Units]],{_SAME_UNIT})'
                  f'-SUMIFS([[Awards|Units]],{_SAME_UNIT}{_DROPPED}))'),
            col("Unallocated", 13, "formula", fmt=FMT_DEC,
                f='=IF(OR([Pool]="",[Awarded]=""),"",[Pool]-[Awarded])'),
            col("Timing", 11, "formula", f='=IF([Plan]="","",IF([Status]="closed","closed",IF(AND([Status]<>'
                '"in force",N([Awards])=0),"draft",IF([Issues]>0,"fix",IF('
                + recheck("[Next check]", "[Approved on]") + '<ASOF,"check","in force")))))',
                chips={"in force": "green", "check": "amber", "draft": "amber", "fix": "red"}),
            col("Issues", 8, "formula", fmt=FMT_INT, f=PLAN_ISSUES),
            col("Check", 48, "formula", f=PLAN_CHECK, wrap=True, flag=True, chips={IN_ORDER: "green"}),
            col("File", 10, "link", label="plan"), col("URL", 30, "url"),
        ]),
    TAB_AWARDS: dict(
        what="One row per award that is not equity: the plan, the holder by ID, the employer and the "
             "company that grants, the recharge between them, the units in their own currency or unit, "
             "the schedule, the approval, the signed agreement, and a reference value with its source "
             "and date. Vested, unvested, the next vesting date and what is still owed are computed. "
             "An option or share grant is typed in the cap table workbook, not here.",
        cols=[
            col("Award", 20), col("Plan", 22),
            col("Instrument", 16, "formula", f=f'=IF([Plan]="","",IFERROR(INDEX([[{TAB_PLANS}|Instrument]],'
                f'MATCH([Plan],[[{TAB_PLANS}|Plan]],0))&"",""))'),
            col("Holder ID", 10), col("Employer", 18), col("Grantor", 18), col("Recharge", 22),
            col("Units", 13, "num", fmt=FMT_DEC), col("Unit", 14), col("Granted", 12, "date"),
            col("Vest start", 12, "date"), col("Cliff (months)", 8, "int"),
            col("Cliff %", 9, "pct", fmt=FMT_PCT3), col("Step (months)", 8, "int"), col("Steps", 7, "int"),
            col("Step %", 9, "pct", fmt=FMT_PCT3), col("Condition", 24, "long"),
            col("Leavers", 13, "list", words=("all stated", "some missing", "not read")),
            col("Resolution", 24, "long"), col("Approved on", 12, "date"), col("Signed", 12, "date"),
            col("Reference value", 13, "num", fmt=FMT_DEC), col("Value in", 9), col("Source", 26, "long"),
            col("As of", 12, "date"), col("Settled", 13, "num", fmt=FMT_DEC), col("Ended on", 12, "date"),
            col("Owner", 14), col("Status", 10, "list", words=("live", "ended", "settled", "dropped")),
            col("Sched. %", 10, "formula", fmt=FMT_PCT3, f='=IF(OR([Award]="",AND([Cliff %]="",[Step %]="")),'
                '"",N([Cliff %])+N([Steps])*N([Step %]))'),
            col("Vested", 13, "formula", fmt=FMT_DEC,
                f=f'=IF(OR([Months]="",[Units]="",[Status]="dropped"),"",[Units]*IF({_BEFORE_CLIFF},0,'
                  'MIN(1,N([Cliff %])+[Steps done]*N([Step %]))))'),
            col("Unvested", 13, "formula", fmt=FMT_DEC,
                f=f'=IF([Vested]="","",IF({_STOPPED},0,[Units]-[Vested]))'),
            col("Next vesting", 12, "formula", fmt=FMT_DATE,
                f=f'=IF(OR([Vested]="",{_STOPPED},[Status]="settled"),"",IF(AND({_BEFORE_CLIFF},'
                  'N([Cliff %])>0),EDATE([Vest start],N([Cliff (months)])),IF(AND(N([Step (months)])>0,'
                  '[Steps done]<N([Steps])),EDATE([Vest start],N([Cliff (months)])+([Steps done]+1)'
                  '*[Step (months)]),"")))'),
            col("Open units", 13, "formula", fmt=FMT_DEC,
                f='=IF(OR([Award]="",[Units]=""),"",IF(OR([Status]="settled",[Status]="dropped"),0,'
                  f'IF({_STOPPED},MAX(0,N([Vested])-N([Settled])),[Units]-N([Settled]))))'),
            col("Commitment", 14, "formula", fmt=FMT_DEC,
                f=f'=IF(OR([Open units]="",{_EQUITY}),"",[Open units]*IF({_VALUED},[Reference value],1))'),
            col("Commit. in", 14, "formula",
                f=f'=IF(OR([Commitment]="",N([Commitment])=0),"",IF({_VALUED},[Value in],[Unit])&"")'),
            col("Vested open", 13, "formula", fmt=FMT_DEC,
                f='=IF([Commitment]="","",MIN([Open units],MAX(0,N([Vested])-N([Settled])))'
                  f'*IF({_VALUED},[Reference value],1))'),
            col("Timing", 11, "formula", f='=IF([Award]="","",IF([Status]="dropped","dropped",IF([Status]='
                f'"settled","settled",IF([Issues]>0,"fix",IF({_STOPPED},"ended",IF([Next vesting]="",'
                f'"vested",IF([Next vesting]<=ASOF+{NEXT_DAYS},"vests soon","vesting")))))))',
                chips={"settled": "green", "vests soon": "amber", "fix": "red"}),
            col("Issues", 8, "formula", fmt=FMT_INT, f=AWARD_ISSUES),
            col("Check", 52, "formula", f=AWARD_CHECK, wrap=True, flag=True, chips={IN_ORDER: "green"}),
            col("To date", 12, "formula", fmt=FMT_DATE, f='=IF(OR([Award]="",[Vest start]=""),"",'
                'IF([Ended on]="",ASOF,MIN(ASOF,[Ended on])))'),
            col("Months", 8, "formula", fmt=FMT_INT, f='=IF([To date]="","",IF([To date]<[Vest start],-1,'
                f'{_WHOLE_MONTHS}-IF(EDATE([Vest start],{_WHOLE_MONTHS})>[To date],1,0)))'),
            col("Steps done", 10, "formula", fmt=FMT_INT,
                f=f'=IF([Months]="","",IF(OR({_BEFORE_CLIFF},N([Step (months)])=0),0,MIN(N([Steps]),'
                  'INT(([Months]-N([Cliff (months)]))/[Step (months)]))))'),
            col("Unit no.", 8, "formula", fmt=FMT_INT,
                f='=IF([Unit key]="","",COUNTIF([[Unit key]],"<"&[Unit key])+1)'),
            col("Unit key", 9, "formula", fmt=FMT_INT,
                f='=IF([Commit. in]="","",IF(COUNTIF([[^Commit. in]],[Commit. in])=1,ROW(),""))'),
            col("File", 10, "link", label="agreement"), col("URL", 30, "url"),
        ]),
}
assert CAP + 1 < 500, "the rank keys of Calendar and Resolutions would collide"

# What makes two rows the same record, for --update. On Calendar a closed row is never matched, so the
# next occurrence of a yearly date is a new row and the history stays.
KEYS = {TAB_ENT: ("Entity",), TAB_RES: ("Decision", "Entity", "Date"), TAB_AUTH: ("Act", "Entity", "Who"),
        TAB_IC: ("Agreement",), TAB_TAX: ("Tax", "Entity", "On what"), TAB_INS: ("Policy", "Entity"),
        TAB_CAL: ("What", "Entity", "From"), TAB_BOOKS: ("Book", "Entity"), TAB_RST: ("Step", "Phase"),
        TAB_PLANS: ("Plan",), TAB_AWARDS: ("Award",)}

NOTE_KEYS = ("company", "jurisdiction", "reference_standard", "last_health_check", "profile")
NOTE_LABELS = {"company": "Company or group", "jurisdiction": "Main jurisdiction",
               "reference_standard": "Reference standard", "last_health_check": "Last health check",
               "profile": "Legal profile"}
NOTE_DEFAULTS = {"company": "Company A", "jurisdiction": "not set", "reference_standard": "not set",
                 "last_health_check": None, "profile": "none, roles used"}

WORDS = [
    ("in order", "green", "Housekeeping: nothing to act on and nothing to watch in the area. Check: "
                          "nothing wrong was found on the row."),
    ("watch", "amber", "Housekeeping: something is due soon or incomplete."),
    ("act", "red", "Housekeeping: something is late, missing or without a basis."),
    ("no data yet", None, "Housekeeping: the tab has no row."),
    ("late", "red", "The date has passed and the row is still open."),
    ("due", "amber", "Calendar: today is inside the lead time of the date."),
    ("later", None, "Calendar: open, and not yet inside its lead time."),
    ("done", "green", "Closed, with the date it was done."),
    ("dropped", None, "No longer applies. The row stays, nothing is deleted."),
    ("open", None, "Resolutions: decided, to carry out, not yet due."),
    ("no due date", "amber", "Resolutions: decided, with no date to carry it out by."),
    ("no date", "amber", "Calendar and Tax map: the row has no date to compute from."),
    ("read", "green", "Entities and Tax map: read from the official source, inside its check date."),
    ("not read", "amber", "Entities: the official register was never read for this company."),
    ("check", "amber", "The last reading or check is older than its next check date, one year by default."),
    ("no basis", "red", "Authority: nobody recorded where this power to sign comes from."),
    ("not checked", "amber", "Authority: never compared with the official register."),
    ("checked", "green", "Authority: compared with the official register, inside its check date."),
    ("not signed", "red", "Intercompany: the companies act on an agreement nobody signed."),
    ("no support", "amber", "Intercompany: nothing on file supports the price."),
    ("review", "amber", "Intercompany: the yearly review of the agreement and its price is due."),
    ("reviewed", "green", "Intercompany: signed, supported and reviewed inside the year."),
    ("ended", None, "Intercompany and Insurance: no longer in force. The row stays. Awards: vesting "
                    "stopped on Ended on; what vested and is not settled is still owed."),
    ("open question", "amber", "Tax map: a question for the tax adviser with no answer yet."),
    ("not verified", "amber", "Tax map: the rule could not be read from the official source."),
    ("adviser confirmed", "green", "Tax map: answered by the tax adviser, with the date."),
    ("expired", "red", "Insurance: the period has ended and the policy is not marked ended."),
    ("renew", "amber", "Insurance: the date to decide the renewal is inside its lead time."),
    ("in force", "green", "Insurance: inside its period, renewal not yet due. Incentive plans: "
                          "approved, nothing wrong found, inside its check date."),
    ("no end date", "amber", "Insurance: the end of the period was not recorded."),
    ("reconciled", "green", "Books: kept, and reconciled inside its check date."),
    ("not reconciled", "amber", "Books: kept, never compared with the official register and our records."),
    ("missing", "red", "Books: the law or the articles ask for this book and it does not exist."),
    ("not required", None, "Books: not asked for this company, with the basis read."),
    ("ruling first", "amber", "Restructuring: the tax answer or ruling this step waits on is not in hand."),
    ("in progress", "amber", "Restructuring: the phase has a step done or under way."),
    ("not started", None, "Restructuring: no step of the phase is done or under way."),
    ("fix", "red", "Incentive plans and Awards: something is wrong. The Check column says what, in words."),
    ("draft", "amber", "Incentive plans: not yet in force, and no award under it."),
    ("closed", None, "Incentive plans: no new award, nothing left to vest or settle. The row stays."),
    ("vesting", None, "Awards: part is still to vest, the next date more than 90 days away."),
    ("vests soon", "amber", "Awards: the next vesting date is inside 90 days."),
    ("vested", None, "Awards: nothing left to vest, and not yet settled in full."),
    ("settled", "green", "Awards: delivered or paid in full. Nothing is owed."),
]


def letters(tab):
    return {c["h"]: L(i + 1) for i, c in enumerate(SPECS[tab]["cols"])}


def q(sheet):
    """A sheet name as it is written in a formula."""
    return f"'{sheet}'" if " " in sheet else sheet


def rng(tab, header):
    return f"{q(tab)}!${letters(tab)[header]}${FIRST}:${letters(tab)[header]}${LAST}"


def resolve(formula, tab, row, asof):
    """Turn the [Header] notation of SPECS into cell references for one row."""
    own = letters(tab)
    out = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", lambda m: rng(m.group(1), m.group(2)), formula)
    out = re.sub(r"\[\[\^([^\]]+)\]\]", lambda m: f"${own[m.group(1)]}${FIRST}:${own[m.group(1)]}{row}", out)
    out = re.sub(r"\[\[([^\]]+)\]\]", lambda m: f"${own[m.group(1)]}${FIRST}:${own[m.group(1)]}${LAST}", out)
    out = re.sub(r"\[([^\]]+)\]", lambda m: f"${own[m.group(1)]}{row}", out)
    return out.replace("ASOF", asof)


def typed_headers(tab):
    return [c["h"] for c in SPECS[tab]["cols"] if c["kind"] not in ("formula", "link")]


# --------------------------------------------------------------------------------------------------
# Data: reading and checking
# --------------------------------------------------------------------------------------------------

def _date(value, what):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise RegisterError(f"{what} must be a date written YYYY-MM-DD, got {value!r}")


def _clean(tab, spec, value, where):
    kind = spec["kind"]
    if value is None or value == "":
        return None
    if kind == "date":
        return _date(value, where)
    if kind in ("int", "num", "pct"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise RegisterError(f"{where} must be a number, got {value!r}")
        if kind == "pct" and not 0 <= value <= 1:
            raise RegisterError(f"{where} is a fraction between 0 and 1 (0.6 for 60%), got {value!r}")
        if kind == "int" and (value < 0 or int(value) != value):
            raise RegisterError(f"{where} is a whole number, got {value!r}")
        return value
    if kind == "list":
        if value not in spec["words"]:
            raise RegisterError(f"{where} is one of: {', '.join(spec['words'])}; got {value!r}")
        return value
    if kind == "url":
        text = str(value).strip()
        if not re.match(r"^https?://[^\s\"]+$", text):
            raise RegisterError(f"{where} must start with http:// or https://, got {value!r}")
        return text
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        raise RegisterError(f"{where} must be text, got {value!r}")
    text = str(value).strip()
    if "\u2014" in text or "\u2013" in text:
        raise RegisterError(f"{where} holds an em or en dash: write a comma, a colon or two sentences")
    return text or None


def resolve_data(data=None):
    """Return (notes, rows per tab), checked. Unknown keys are refused: nothing is dropped in silence."""
    data = dict(data or {})
    notes = dict(NOTE_DEFAULTS)
    given = data.pop("notes", {}) or {}
    if not isinstance(given, dict):
        raise RegisterError('"notes" is an object')
    for key, value in given.items():
        if key not in NOTE_KEYS:
            raise RegisterError(f'unknown key in "notes": {key!r}. Known: {", ".join(NOTE_KEYS)}')
        if value in (None, ""):
            continue
        notes[key] = _date(value, "notes.last_health_check") if key == "last_health_check" \
            else _clean(None, dict(kind="text"), value, f"notes.{key}")
    rows = {}
    for tab in DATA_TABS:
        given = data.pop(tab, []) or []
        if not isinstance(given, list):
            raise RegisterError(f'"{tab}" is a list of rows')
        if len(given) > CAP:
            raise RegisterError(f"{tab} holds {CAP} rows at most, got {len(given)}")
        specs = {c["h"]: c for c in SPECS[tab]["cols"]}
        first = SPECS[tab]["cols"][0]["h"]
        out = []
        for i, row in enumerate(given, 1):
            if not isinstance(row, dict):
                raise RegisterError(f"{tab}, row {i}: a row is an object of header to value")
            clean = {}
            for header, value in row.items():
                where = f"{tab}, row {i}, {header}"
                if header not in specs:
                    raise RegisterError(f"{where}: unknown column. Known: {', '.join(typed_headers(tab))}")
                if specs[header]["kind"] in ("formula", "link"):
                    raise RegisterError(f"{where}: this column is a formula and is never given")
                value = _clean(tab, specs[header], value, where)
                if value is not None:
                    clean[header] = value
            if not clean.get(first):
                raise RegisterError(f"{tab}, row {i}: {first} cannot be empty")
            out.append(clean)
        rows[tab] = out
    if data:
        raise RegisterError(f"unknown key: {sorted(data)[0]!r}. Known: notes, {', '.join(DATA_TABS)}")
    return notes, rows


def _plain(value):
    return value.date() if isinstance(value, dt.datetime) else "" if value is None else value


def update(path, data, write=False, date=None):
    """Write rows into an existing register, in place. Returns the plan; saves only when `write`."""
    if not os.path.exists(path):
        raise RegisterError(f"{path} does not exist: build it first with --out")
    given_notes = dict((data or {}).get("notes") or {})
    notes, rows = resolve_data(data)
    try:
        wb = load_workbook(path)
    except Exception as exc:
        raise RegisterError(f"cannot read {path}: {exc}")
    missing = [t for t in TABS if t not in wb.sheetnames]
    if any(t not in ADDED_TABS for t in missing):
        raise RegisterError(f"{path} is not a corporate register: no tab {missing[0]}")
    for tab in missing:                 # a register built before these tabs existed still takes its other rows
        if rows[tab]:
            raise RegisterError(f"{path} has no tab {tab}: an older version built it. Carry it over first: "
                                "--dump, then --out with --data and --force.")
    plan = []
    for tab in DATA_TABS:
        if tab in missing:
            continue
        ws, cols = wb[tab], SPECS[tab]["cols"]
        heads = [c["h"] for c in cols]
        if [c.value for c in ws[1]][:len(heads)] != heads:
            raise RegisterError(f"{tab}: the header row was changed, the rows cannot be placed. "
                                "Carry the register over with --dump and --data.")
        at = {h: i + 1 for i, h in enumerate(heads)}
        index, free = {}, []
        for r in range(FIRST, LAST + 1):
            if ws.cell(row=r, column=1).value in (None, ""):
                free.append(r)
                continue
            if tab == TAB_CAL and ws.cell(row=r, column=at["Status"]).value in ("done", "dropped"):
                continue
            index.setdefault(tuple(_plain(ws.cell(row=r, column=at[k]).value) for k in KEYS[tab]), r)
        for row in rows[tab]:
            key = tuple(row.get(k, "") for k in KEYS[tab])
            label = ", ".join(str(k) for k in key if k != "")
            new = key not in index
            if new:
                if not free:
                    raise RegisterError(f"{tab}: no empty row left of {CAP}")
                index[key] = free.pop(0)
                plan.append((tab, label, "new row", None, None))
            for header, value in row.items():
                cell = ws.cell(row=index[key], column=at[header])
                old = _plain(cell.value)
                if old == value:
                    continue
                if not new:
                    plan.append((tab, label, header, old, value))
                cell.value = value
                if isinstance(value, str):
                    cell.data_type = "s"
    for key in NOTE_KEYS:
        if given_notes.get(key) in (None, ""):
            continue
        for a, b in wb[TAB_NOTES].iter_rows(min_col=1, max_col=2):
            if a.value == NOTE_LABELS[key] and _plain(b.value) != notes[key]:
                plan.append((TAB_NOTES, NOTE_LABELS[key], "Value", _plain(b.value), notes[key]))
                b.value = notes[key]
                if isinstance(notes[key], str):
                    b.data_type = "s"
    if write and plan:
        save(wb, path, dt.datetime.combine(date or dt.date.today(), dt.time(0, 0)))
    return plan


def plan_lines(plan):
    out = []
    for tab, label, what, old, value in plan:
        if what == "new row":
            out.append(f"{tab}: new row: {label}")
        else:
            out.append(f"{tab}: {label}: {what} from {old if old != '' else 'empty'} to {value}")
    return out


def merged(data, patch):
    """The rows after an update, for the reference figures of the self-test."""
    out = json.loads(json.dumps(data))
    out.setdefault("notes", {}).update({k: v for k, v in (patch.get("notes") or {}).items() if v})
    for tab in DATA_TABS:
        rows = out.setdefault(tab, [])
        for row in patch.get(tab) or []:
            key = tuple(row.get(k, "") for k in KEYS[tab])
            hit = [r for r in rows if tuple(r.get(k, "") for k in KEYS[tab]) == key
                   and not (tab == TAB_CAL and r.get("Status") in ("done", "dropped"))]
            (hit[0] if hit else rows.append({}) or rows[-1]).update(row)
    return out


def template():
    out = {"notes": {k: "" for k in NOTE_KEYS}}
    for tab in DATA_TABS:
        row = {}
        for c in SPECS[tab]["cols"]:
            if c["kind"] in ("formula", "link"):
                continue
            row[c["h"]] = {"date": "YYYY-MM-DD", "int": 0, "num": 0, "pct": 0.0, "url": "https://",
                           "list": " | ".join(c.get("words", ()))}.get(c["kind"], "")
        out[tab] = [row]
    return out


def dump(path):
    """The typed rows of an existing register, by header, so a rebuild loses nothing."""
    try:
        wb = load_workbook(path)
    except Exception as exc:
        raise RegisterError(f"cannot read {path}: {exc}")
    out, unknown = {"notes": {}}, {}
    if TAB_NOTES in wb.sheetnames:
        labels = {v: k for k, v in NOTE_LABELS.items()}
        for a, b in wb[TAB_NOTES].iter_rows(min_col=1, max_col=2, values_only=True):
            if a in labels and b not in (None, "") and not str(b).startswith("="):
                out["notes"][labels[a]] = b.date().isoformat() if isinstance(b, dt.datetime) else b
    for tab in DATA_TABS:
        if tab not in wb.sheetnames:
            continue
        ws = wb[tab]
        heads = [c.value for c in ws[1]]
        known = set(typed_headers(tab))
        skip = {c["h"] for c in SPECS[tab]["cols"]} - known
        rows = []
        for values in ws.iter_rows(min_row=2, values_only=True):
            row = {}
            for header, value in zip(heads, values):
                if header is None or header in skip or value in (None, ""):
                    continue
                if isinstance(value, str) and value.startswith("="):
                    continue
                if isinstance(value, (dt.datetime, dt.date)):
                    value = (value.date() if isinstance(value, dt.datetime) else value).isoformat()
                if header in known:
                    row[header] = value
                else:
                    unknown.setdefault(tab, {}).setdefault(header, []).append(value)
            if row:
                rows.append(row)
        out[tab] = rows
    for name in wb.sheetnames:
        if name not in TABS:
            unknown.setdefault("_tabs", []).append(name)
    if unknown:
        out["_not_carried"] = unknown
    return out


def docx_tables(path):
    """The tables of a .docx as lists of rows of cell text. Used to carry an old calendar document over."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(path) as z:
            root = ElementTree.fromstring(z.read("word/document.xml"))
    except Exception as exc:
        raise RegisterError(f"cannot read {path}: {exc}")
    tables = []
    for tbl in root.iter(ns + "tbl"):
        rows = []
        for tr in tbl.findall(ns + "tr"):
            cells = []
            for tc in tr.findall(ns + "tc"):
                paras = ["".join(t.text or "" for t in p.iter(ns + "t")) for p in tc.iter(ns + "p")]
                cells.append(" ".join(x.strip() for x in paras if x.strip()))
            rows.append(cells)
        if rows:
            head, body = rows[0], rows[1:]
            tables.append([dict(zip(head, r)) for r in body] if len(set(head)) == len(head) and all(head)
                          else rows)
    return tables


# --------------------------------------------------------------------------------------------------
# Writing: the house look
# --------------------------------------------------------------------------------------------------

def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, column, value=None, *, bold=False, fill=None, fmt=None, wrap=False, link=False,
        right=False, text=False):
    """Write one cell in the house look. A date sits on the left, so it never touches the next column."""
    c = ws.cell(row=row, column=column)
    if value is not None:
        c.value = value
        if text and isinstance(value, str):
            c.data_type = "s"
    c.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=bold, color=C_LINK if link else C_TEXT,
                  underline="single" if link else None)
    if fill:
        c.fill = _fill(fill)
    side = "right" if right else "left" if fmt == FMT_DATE else None
    c.alignment = Alignment(vertical="top", wrap_text=wrap, horizontal=side, indent=1 if right else 0)
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, column, labels, right=()):
    for i, label in enumerate(labels):
        put(ws, row, column + i, label, bold=True, fill=C_HEADER, right=i in right)


def band_rows(ws, first, last, c1, c2):
    """Band the filled rows of a block whose length changes: the fill follows the content."""
    key = L(c1)
    ws.conditional_formatting.add(
        f"{L(c1)}{first}:{L(c2)}{last}",
        FormulaRule(formula=[f'AND(${key}{first}<>"",MOD(ROW()-{first},2)=1)'], fill=_fill(C_BAND)))


def chips(ws, cells, words):
    for word, tone in words.items():
        bg, fg = CHIPS[tone]
        ws.conditional_formatting.add(cells, CellIsRule(operator="equal", formula=[f'"{word}"'],
                                                        fill=_fill(bg), font=Font(color=fg)))


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


FORMATS = {"date": FMT_DATE, "int": FMT_INT, "num": FMT_NUM, "pct": FMT_PCT}


def write_table(ws, tab, rows, asof):
    cols = SPECS[tab]["cols"]
    own = letters(tab)
    numeric = [i for i, c in enumerate(cols)
               if c["kind"] in ("int", "num", "pct") or c.get("fmt") not in (None, FMT_DATE)]
    header(ws, 1, 1, [c["h"] for c in cols], right=numeric)
    for r in range(FIRST, LAST + 1):
        record = rows[r - FIRST] if r - FIRST < len(rows) else {}
        for i, c in enumerate(cols, 1):
            kind = c["kind"]
            if kind == "formula":
                fmt = c.get("fmt")
                put(ws, r, i, resolve(c["f"], tab, r, asof), fmt=fmt, right=fmt not in (None, FMT_DATE),
                    wrap=bool(c.get("wrap")))
            elif kind == "link":
                u = own["URL"]
                put(ws, r, i, f'=IF(${u}{r}="","",HYPERLINK(${u}{r},"{c["label"]}"))', link=True)
            else:
                value = record.get(c["h"])
                put(ws, r, i, value, fmt=c.get("fmt") or FORMATS.get(kind), wrap=kind == "long",
                    right=kind in ("int", "num", "pct"), text=isinstance(value, str))
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[L(i)].width = max(c["w"], len(c["h"]) + 3)
        cells = f"{L(i)}{FIRST}:{L(i)}{LAST}"
        if c.get("chips"):
            chips(ws, cells, c["chips"])
        if c.get("flag"):               # a Check that names a problem reads as a red chip
            bg, fg = CHIPS["red"]
            ws.conditional_formatting.add(cells, FormulaRule(
                formula=[f'AND(${L(i)}{FIRST}<>"",${L(i)}{FIRST}<>"{IN_ORDER}")'], fill=_fill(bg),
                font=Font(color=fg)))
        if kind_words := c.get("words"):
            dv = DataValidation(type="list", formula1='"' + ",".join(kind_words) + '"', allow_blank=True,
                                showErrorMessage=False)
            dv.add(cells)
            ws.add_data_validation(dv)
    last_col = L(len(cols))
    band_rows(ws, FIRST, LAST, 1, len(cols))
    ws.print_title_rows = "1:1"
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{last_col}{LAST}"
    page(ws)


def write_notes(ws, book, cfg, notes):
    header(ws, 1, 1, ["Item", "Value", "Note"])
    asof = cfg["as_of"] if cfg["as_of"] else "=TODAY()"
    rows = [
        (NOTE_LABELS["company"], notes["company"], "Shown on the opening tab."),
        ("As of", asof, "Every Timing column reads this date. TODAY() unless a date was fixed to test."),
        (NOTE_LABELS["jurisdiction"], notes["jurisdiction"], "Per entity on Entities."),
        (NOTE_LABELS["reference_standard"], notes["reference_standard"],
         "The model documentation drafts and reviews are measured against: name, edition, date read."),
        (NOTE_LABELS["last_health_check"], notes["last_health_check"], "Date of the last health check."),
        (NOTE_LABELS["profile"], notes["profile"], "The private legal profile used, or roles."),
        ("Closing line", CLOSING, "Shown on the opening tab."),
        ("Built with", f"{NAME} {VERSION}", ""),
        ("Built on", cfg["date"], ""),
        ("Rows per tab", CAP, "Formulas are filled down to this many records."),
    ]
    for i, (item, value, note) in enumerate(rows):
        r = 2 + i
        put(ws, r, 1, item, fill=C_BAND if i % 2 else None)
        put(ws, r, 2, value, fill=C_BAND if i % 2 else None, wrap=True,
            fmt=FMT_DATE if isinstance(value, dt.date) or value == "=TODAY()" else None,
            text=isinstance(value, str) and value != "=TODAY()")
        ws.cell(row=r, column=2).alignment = Alignment(vertical="top", wrap_text=True, horizontal="left")
        put(ws, r, 3, note, fill=C_BAND if i % 2 else None, wrap=True, text=True)
        book["notes"][item] = f"{TAB_NOTES}!$B${r}"
    r = 2 + len(rows)
    tabs = [(TAB_DASH, "The one page to read: the state of the housekeeping by area, what needs you, the "
                       "open resolutions, the group, the next dates, the insurance renewals, the "
                       "restructuring in progress, the incentives and what is still owed on them. Every "
                       "value is a formula: nothing is typed on it.")]
    tabs += [(tab, SPECS[tab]["what"]) for tab in DATA_TABS]
    tabs += [("Rank and key columns", "Needs you no., Open no., Next no., Renewal no., Phase no., Open phase, "
                                      "Unit no. and the key columns order the rows for the opening tab; To "
                                      "date, Months and Steps done carry the vesting of an award. Do not "
                                      "type in them."),
             ("Commitment", "Awards: the units not yet settled, times the reference value when it has its "
                            "currency, source and date, otherwise in the award's own unit. Commit. in "
                            "names the currency or unit. Nothing is added across currencies or units."),
             ("Links", "Paste the address in URL, the last column. The link column beside it shows a word.")]
    for i, (name, what) in enumerate(tabs):
        fill = C_BAND if (len(rows) + i) % 2 else None
        c = put(ws, r + i, 1, name, fill=fill, link=name in TABS)
        if name in TABS:
            c.hyperlink = Hyperlink(ref=c.coordinate, location=f"{q(name)}!A1", display=name)
        put(ws, r + i, 2, "Tab" if name in TABS else "How to", fill=fill)
        put(ws, r + i, 3, what, fill=fill, wrap=True, text=True)
    r += len(tabs)
    first_word = r
    for i, (word, tone, meaning) in enumerate(WORDS):
        fill = C_BAND if (len(rows) + len(tabs) + i) % 2 else None
        put(ws, r + i, 1, word, fill=fill)
        put(ws, r + i, 2, "Status word", fill=fill)
        put(ws, r + i, 3, meaning, fill=fill, wrap=True, text=True)
    chips(ws, f"A{first_word}:A{first_word + len(WORDS) - 1}", {w: t for w, t, _ in WORDS if t})
    for letter, width in zip("ABC", (26, 40, 100)):
        ws.column_dimensions[letter].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:C{r + len(WORDS) - 1}"
    page(ws)


def chart_text(size=900, bold=False):
    return CharacterProperties(latin=DrawingFont(typeface=FONT_NAME), sz=size, b=bold, solidFill=C_TEXT)


def write_dashboard(ws, book):
    """The opening tab: blocks on a grid, a blank row and a blank column between them."""
    asof = book["notes"]["As of"]
    d = book["dash"] = {}
    blocks = book["blocks"] = []
    LEFT, RIGHT = 1, 8                                   # columns A and H

    def count(tab, word, header="Timing"):
        return f'COUNTIF({rng(tab, header)},"{word}")'

    def records(tab):
        return f"COUNTA({rng(tab, SPECS[tab]['cols'][0]['h'])})"

    def title(row, column, formula):
        put(ws, row, column, formula, bold=True)

    def ymd(x):
        return f'YEAR({x})&"-"&RIGHT("0"&MONTH({x}),2)&"-"&RIGHT("0"&DAY({x}),2)'

    def pick(tab, header, rank, k, date=False):
        got = f"INDEX({rng(tab, header)},MATCH({k},{rng(tab, rank)},0))"
        return f'IF({got}="","",{got})' if date else f'{got}&""'

    cal_open = f'({records(TAB_CAL)}-{count(TAB_CAL, "done")}-{count(TAB_CAL, "dropped")})'
    res_open = f"COUNT({rng(TAB_RES, 'Open key')})"
    needs = f"(COUNT({rng(TAB_CAL, 'Needs key')})+COUNT({rng(TAB_RES, 'Needs key')}))"
    gap = f'{rng(TAB_CAL, "Kind")},"gap",{rng(TAB_CAL, "Timing")}'
    n_plans = f'({records(TAB_PLANS)}-{count(TAB_PLANS, "closed")})'
    n_awards = f'({records(TAB_AWARDS)}-{count(TAB_AWARDS, "dropped")}-{count(TAB_AWARDS, "settled")})'

    # Housekeeping: one row per area.
    hk = 3
    areas = [
        ("Entities and registers", "watch: register not read, check due", records(TAB_ENT), "0",
         f'{count(TAB_ENT, "not read")}+{count(TAB_ENT, "check")}'),
        ("Company books", "act: missing. watch: to reconcile",
         f'{records(TAB_BOOKS)}-{count(TAB_BOOKS, "not required")}', count(TAB_BOOKS, "missing"),
         f'{count(TAB_BOOKS, "not reconciled")}+{count(TAB_BOOKS, "check")}'),
        ("Resolutions", "act: late. watch: no due date", res_open, count(TAB_RES, "late"),
         count(TAB_RES, "no due date")),
        ("Signing authority", "act: no basis. watch: check due", records(TAB_AUTH),
         count(TAB_AUTH, "no basis"), f'{count(TAB_AUTH, "not checked")}+{count(TAB_AUTH, "check")}'),
        ("Intercompany agreements", "act: unsigned. watch: support, review",
         f'{records(TAB_IC)}-{count(TAB_IC, "ended")}', count(TAB_IC, "not signed"),
         f'{count(TAB_IC, "no support")}+{count(TAB_IC, "review")}'),
        ("Restructuring", "act: late. watch: ruling first, no date",
         f'{records(TAB_RST)}-{count(TAB_RST, "done")}-{count(TAB_RST, "dropped")}', count(TAB_RST, "late"),
         f'{count(TAB_RST, "ruling first")}+{count(TAB_RST, "no due date")}'),
        ("Tax map", "watch: open, not verified, check due", records(TAB_TAX), "0",
         f'{count(TAB_TAX, "open question")}+{count(TAB_TAX, "not verified")}+{count(TAB_TAX, "check")}'
         f'+{count(TAB_TAX, "no date")}'),
        ("Insurance", "act: expired. watch: renewal due",
         f'{records(TAB_INS)}-{count(TAB_INS, "ended")}', count(TAB_INS, "expired"),
         f'{count(TAB_INS, "renew")}+{count(TAB_INS, "no end date")}'),
        ("Incentives", "act: a check fails. watch: vesting soon", f"{n_plans}+{n_awards}",
         f'{count(TAB_PLANS, "fix")}+{count(TAB_AWARDS, "fix")}',
         f'{count(TAB_AWARDS, "vests soon")}+{count(TAB_PLANS, "check")}+{count(TAB_PLANS, "draft")}'),
        ("Dated obligations", "act: late. watch: inside lead time", cal_open,
         count(TAB_CAL, "late"), f'{count(TAB_CAL, "due")}+{count(TAB_CAL, "no date")}'),
        ("Health check gaps", "act: late. watch: open",
         f'COUNTIFS({gap},"late")+COUNTIFS({gap},"due")+COUNTIFS({gap},"later")+COUNTIFS({gap},"no date")',
         f'COUNTIFS({gap},"late")',
         f'COUNTIFS({gap},"due")+COUNTIFS({gap},"later")+COUNTIFS({gap},"no date")'),
    ]
    header(ws, hk + 1, LEFT, ["Area", "Counted as", "Records", "Act", "Watch", "Status"], right=(2, 3, 4))
    for i, (area, meaning, n, act, watch) in enumerate(areas):
        r, b = hk + 2 + i, C_BAND if i % 2 else None
        put(ws, r, 1, area, fill=b)
        put(ws, r, 2, meaning, fill=b)
        put(ws, r, 3, "=" + n, fill=b, fmt=FMT_INT, right=True)
        put(ws, r, 4, "=" + act, fill=b, fmt=FMT_INT, right=True)
        put(ws, r, 5, "=" + watch, fill=b, fmt=FMT_INT, right=True)
        put(ws, r, 6, f'=IF(C{r}=0,"no data yet",IF(D{r}>0,"act",IF(E{r}>0,"watch","in order")))', fill=b)
        d[area] = dict(records=f"C{r}", act=f"D{r}", watch=f"E{r}", status=f"F{r}")
    hk_end = hk + 1 + len(areas)
    chips(ws, f"F{hk + 2}:F{hk_end}", {"in order": "green", "watch": "amber", "act": "red"})
    title(hk, LEFT, f'="Housekeeping. Areas to act on: "&COUNTIF(F{hk + 2}:F{hk_end},"act")&". To watch: "'
                    f'&COUNTIF(F{hk + 2}:F{hk_end},"watch")&". Last health check: "'
                    f'&IF({book["notes"][NOTE_LABELS["last_health_check"]]}="","not run",'
                    f'{ymd(book["notes"][NOTE_LABELS["last_health_check"]])})')
    d["housekeeping_title"] = f"A{hk}"
    blocks.append(("Housekeeping", hk, 1, hk_end, 6))

    # The group.
    n_ent = records(TAB_ENT)
    juris = rng(TAB_ENT, "Jurisdiction")
    title(hk, RIGHT, f'="The group. Entities: "&{n_ent}&". Jurisdictions: "&SUMPRODUCT(({juris}<>"")/COUNTIF('
                     f'{juris},{juris}&""))&IF({n_ent}>{SLOTS["group"]}," (first {SLOTS["group"]} shown)","")')
    d["group_title"] = f"{L(RIGHT)}{hk}"
    header(ws, hk + 1, RIGHT, ["Entity", "Role", "Seat", "Held by", "% held", "Signs"], right=(4,))
    ent = letters(TAB_ENT)
    for k in range(SLOTS["group"]):
        r, b, src = hk + 2 + k, None, FIRST + k
        for j, head in enumerate(("Entity", "Role", "Seat", "Held by", "% held", "Signs")):
            ref = f"{TAB_ENT}!${ent[head]}${src}"
            if head == "% held":
                put(ws, r, RIGHT + j, f'=IF({ref}="","",{ref})', fill=b, fmt=FMT_PCT, right=True)
            else:
                put(ws, r, RIGHT + j, f'={ref}&""', fill=b)
    band_rows(ws, hk + 2, hk + 1 + SLOTS["group"], RIGHT, RIGHT + 5)
    d["group"] = (hk + 2, hk + 1 + SLOTS["group"])
    blocks.append(("Group", hk, RIGHT, hk + 1 + SLOTS["group"], RIGHT + 5))

    # Needs you: the dated obligations that are late or inside their lead time, and the late resolutions,
    # in one list, soonest first.
    ny = hk_end + 2
    title(ny, LEFT, f'="Needs you: "&{needs}&IF({needs}>{SLOTS["needs"]}," (first {SLOTS["needs"]} shown)","")')
    d["needs_title"] = f"A{ny}"
    header(ws, ny + 1, LEFT, ["What", "Do", "Owner", "Due", "Timing", "Where"])
    for k in range(1, SLOTS["needs"] + 1):
        r, b = ny + 1 + k, None

        def both(cal_head, res_head, date=False, empty='""'):
            return (f'=IFERROR({pick(TAB_CAL, cal_head, "Needs you no.", k, date)},'
                    f'IFERROR({pick(TAB_RES, res_head, "Needs you no.", k, date)},{empty}))')

        put(ws, r, 1, both("What", "Decision", empty='"Nothing needs you"' if k == 1 else '""'), fill=b)
        put(ws, r, 2, f'=IFERROR({pick(TAB_CAL, "Action", "Needs you no.", k)},IF(ISNUMBER(MATCH({k},'
                      f'{rng(TAB_RES, "Needs you no.")},0)),"Carry out, or record as done",""))', fill=b)
        put(ws, r, 3, both("Owner", "Owner"), fill=b)
        put(ws, r, 4, both("Date", "Due", date=True), fill=b, fmt=FMT_DATE)
        put(ws, r, 5, both("Timing", "Timing"), fill=b)
        put(ws, r, 6, f'=IF(ISNUMBER(MATCH({k},{rng(TAB_CAL, "Needs you no.")},0)),"{TAB_CAL}",'
                      f'IF(ISNUMBER(MATCH({k},{rng(TAB_RES, "Needs you no.")},0)),"{TAB_RES}",""))', fill=b)
    ny_end = ny + 1 + SLOTS["needs"]
    chips(ws, f"E{ny + 2}:E{ny_end}", {"due": "amber", "late": "red"})
    band_rows(ws, ny + 2, ny_end, 1, 6)
    d["needs"] = (ny + 2, ny_end)
    blocks.append(("Needs you", ny, 1, ny_end, 6))

    # Open resolutions, by due date.
    orr = ny_end + 2
    title(orr, LEFT, f'="Open resolutions: "&{res_open}&". Late: "&{count(TAB_RES, "late")}'
                     f'&IF({res_open}>{SLOTS["res"]}," (first {SLOTS["res"]} shown)","")')
    d["res_title"] = f"A{orr}"
    header(ws, orr + 1, LEFT, ["Decision", "Body and entity", "Owner", "Due", "Timing", "Decided"])
    for k in range(1, SLOTS["res"] + 1):
        r, b = orr + 1 + k, None

        def res(head, date=False):
            return f'=IFERROR({pick(TAB_RES, head, "Open no.", k, date)},"")'

        put(ws, r, 1, res("Decision"), fill=b)
        put(ws, r, 2, f'=IFERROR({pick(TAB_RES, "Body", "Open no.", k)}&", "'
                      f'&{pick(TAB_RES, "Entity", "Open no.", k)},"")', fill=b)
        put(ws, r, 3, res("Owner"), fill=b)
        put(ws, r, 4, res("Due", True), fill=b, fmt=FMT_DATE)
        put(ws, r, 5, res("Timing"), fill=b)
        put(ws, r, 6, res("Date", True), fill=b, fmt=FMT_DATE)
    orr_end = orr + 1 + SLOTS["res"]
    chips(ws, f"E{orr + 2}:E{orr_end}", {"no due date": "amber", "late": "red"})
    band_rows(ws, orr + 2, orr_end, 1, 6)
    d["res"] = (orr + 2, orr_end)
    blocks.append(("Open resolutions", orr, 1, orr_end, 6))

    # Dates by month: the source of the chart.
    ms = orr_end + 2
    header(ws, ms + 1, LEFT, ["Month", "Inside lead time", "Later", "Total"], right=(1, 2, 3))
    dates, timing = rng(TAB_CAL, "Date"), rng(TAB_CAL, "Timing")
    for k in range(SLOTS["months"]):
        r, b = ms + 2 + k, C_BAND if k % 2 else None
        start = f"DATE(YEAR({asof}),MONTH({asof})+{k},1)"
        end = f"DATE(YEAR({asof}),MONTH({asof})+{k + 1},1)"
        put(ws, r, 1, f'=YEAR({start})&"-"&RIGHT("0"&MONTH({start}),2)', fill=b)
        for j, word in enumerate(("due", "later")):
            put(ws, r, 2 + j, f'=COUNTIFS({dates},">="&{start},{dates},"<"&{end},{timing},"{word}")',
                fill=b, fmt=FMT_INT, right=True)
        put(ws, r, 4, f"=B{r}+C{r}", fill=b, fmt=FMT_INT, right=True)
    ms_end = ms + 1 + SLOTS["months"]
    total = f"SUM(D{ms + 2}:D{ms_end})"
    busiest = f"INDEX(A{ms + 2}:A{ms_end},MATCH(MAX(D{ms + 2}:D{ms_end}),D{ms + 2}:D{ms_end},0))"
    finding = (f'="Dates by month: "&{total}&" open in the next 12 months"&IF({total}=0,"",", busiest "'
               f'&{busiest}&" with "&MAX(D{ms + 2}:D{ms_end}))')
    title(ms, LEFT, '="Dates by month (chart source)"')
    d["months"] = (ms + 2, ms_end)
    blocks.append(("Dates by month", ms, 1, ms_end, 4))

    # The chart, beside Needs you, under a title that states the finding.
    title(ny, RIGHT, finding)
    d["chart_title"] = f"{L(RIGHT)}{ny}"
    chart = BarChart()
    chart.type, chart.grouping, chart.overlap = "col", "stacked", 100
    chart.add_data(Reference(ws, min_col=2, max_col=3, min_row=ms + 1, max_row=ms_end), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=ms + 2, max_row=ms_end))
    chart.anchor = TwoCellAnchor(editAs="twoCell")
    chart.anchor._from = AnchorMarker(col=RIGHT - 1, row=ny)
    chart.anchor.to = AnchorMarker(col=RIGHT + 5, row=ny_end)
    chart.title = None
    chart.gapWidth = 60
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False
        axis.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                          endParaRPr=chart_text())])
    chart.y_axis.number_format = "0"
    chart.y_axis.majorUnit = 1
    chart.legend.position = "b"
    chart.legend.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                              endParaRPr=chart_text())])
    for series, colour in zip(chart.series, (C_ACCENT, C_GREY)):
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
    ws.add_chart(chart)
    blocks.append(("Chart", ny, RIGHT, ny_end, RIGHT + 5))

    # Next dates.
    nd = orr
    n_next = f"COUNT({rng(TAB_CAL, 'Next key')})"
    title(nd, RIGHT, f'="Next dates, {NEXT_DAYS} days: "&{n_next}'
                     f'&IF({n_next}>{SLOTS["next"]}," (first {SLOTS["next"]} shown)","")')
    d["next_title"] = f"{L(RIGHT)}{nd}"
    header(ws, nd + 1, RIGHT, ["What", "Kind", "Owner", "Date", "Lead days", "Timing"], right=(4,))
    for k in range(1, SLOTS["next"] + 1):
        r, b = nd + 1 + k, None

        def cal(head, date=False):
            return f'=IFERROR({pick(TAB_CAL, head, "Next no.", k, date)},"")'

        put(ws, r, RIGHT, cal("What"), fill=b)
        put(ws, r, RIGHT + 1, cal("Kind"), fill=b)
        put(ws, r, RIGHT + 2, cal("Owner"), fill=b)
        put(ws, r, RIGHT + 3, cal("Date", True), fill=b, fmt=FMT_DATE)
        put(ws, r, RIGHT + 4, cal("Lead (days)", True), fill=b, fmt=FMT_INT, right=True)
        put(ws, r, RIGHT + 5, cal("Timing"), fill=b)
    nd_end = nd + 1 + SLOTS["next"]
    chips(ws, f"{L(RIGHT + 5)}{nd + 2}:{L(RIGHT + 5)}{nd_end}", {"due": "amber"})
    band_rows(ws, nd + 2, nd_end, RIGHT, RIGHT + 5)
    d["next"] = (nd + 2, nd_end)
    blocks.append(("Next dates", nd, RIGHT, nd_end, RIGHT + 5))

    # Insurance renewals.
    ir = ms
    n_ins = f"COUNT({rng(TAB_INS, 'Renewal key')})"
    title(ir, RIGHT, f'="Insurance renewals. Policies: "&{n_ins}&". Expired: "&{count(TAB_INS, "expired")}'
                     f'&". To renew: "&{count(TAB_INS, "renew")}')
    d["ins_title"] = f"{L(RIGHT)}{ir}"
    header(ws, ir + 1, RIGHT, ["Policy", "Insurer", "Limit", "Ends", "Renew by", "Timing"], right=(2,))
    for k in range(1, SLOTS["ins"] + 1):
        r, b = ir + 1 + k, None

        def ins(head, date=False):
            return f'=IFERROR({pick(TAB_INS, head, "Renewal no.", k, date)},"")'

        put(ws, r, RIGHT, ins("Policy"), fill=b)
        put(ws, r, RIGHT + 1, ins("Insurer"), fill=b)
        put(ws, r, RIGHT + 2, ins("Limit", True), fill=b, fmt=FMT_NUM, right=True)
        put(ws, r, RIGHT + 3, ins("To", True), fill=b, fmt=FMT_DATE)
        put(ws, r, RIGHT + 4, ins("Renew by", True), fill=b, fmt=FMT_DATE)
        put(ws, r, RIGHT + 5, ins("Timing"), fill=b)
    ir_end = ir + 1 + SLOTS["ins"]
    chips(ws, f"{L(RIGHT + 5)}{ir + 2}:{L(RIGHT + 5)}{ir_end}",
          {"in force": "green", "renew": "amber", "no end date": "amber", "expired": "red"})
    band_rows(ws, ir + 2, ir_end, RIGHT, RIGHT + 5)
    d["ins"] = (ir + 2, ir_end)
    blocks.append(("Insurance renewals", ir, RIGHT, ir_end, RIGHT + 5))

    # The restructuring in progress: one row per phase, then the next filing.
    rs = ir_end + 2
    ph, tim, fkey = rng(TAB_RST, "Phase no."), rng(TAB_RST, "Timing"), rng(TAB_RST, "Filing key")
    steps_all = f'({records(TAB_RST)}-{count(TAB_RST, "dropped")})'
    steps_done, steps_late = count(TAB_RST, "done"), count(TAB_RST, "late")
    current = f"MIN({rng(TAB_RST, 'Open phase')})"
    progress = (f'IF({steps_all}=0,"",IF({current}=0,"all "&{steps_all}&" steps done","phase "&{current}'
                f'&" in progress, "&{steps_done}&" of "&{steps_all}&" steps done"))')
    title(rs, RIGHT, f'="Restructuring: "&IF({steps_all}=0,"none recorded",{progress}&IF({steps_late}>0,'
                     f'", late "&{steps_late},"")&IF(MAX({ph})>{SLOTS["phases"]},'
                     f'" (first {SLOTS["phases"]} phases shown)",""))')
    d["rst_title"] = f"{L(RIGHT)}{rs}"
    header(ws, rs + 1, RIGHT, ["Phase", "Steps", "Done", "Late", "Ruling first", "Status"], right=(1, 2, 3, 4))
    for k in range(1, SLOTS["phases"] + 1):
        r = rs + 1 + k
        n = f'(COUNTIF({ph},{k})-COUNTIFS({ph},{k},{tim},"dropped"))'

        def of(word, column=tim):
            return f'COUNTIFS({ph},{k},{column},"{word}")'

        gate = f'INDEX({rng(TAB_RST, "Step")},MATCH({k},{rng(TAB_RST, "Gate key")},0))&""'
        put(ws, r, RIGHT, f'=IF({n}=0,"",IFERROR({gate},"Phase {k}"))')
        for j, word in enumerate(("done", "late", "ruling first")):
            put(ws, r, RIGHT + 2 + j, f'=IF({n}=0,"",{of(word)})', fmt=FMT_INT, right=True)
        put(ws, r, RIGHT + 1, f'=IF({n}=0,"",{n})', fmt=FMT_INT, right=True)
        put(ws, r, RIGHT + 5, f'=IF({n}=0,"",IF({of("done")}={n},"done",IF({of("done")}'
                              f'+{of("in progress", rng(TAB_RST, "Status"))}>0,"in progress","not started")))')
    rs_end = rs + 1 + SLOTS["phases"]
    chips(ws, f"{L(RIGHT + 5)}{rs + 2}:{L(RIGHT + 5)}{rs_end}", {"done": "green", "in progress": "amber"})
    band_rows(ws, rs + 2, rs_end, RIGHT, RIGHT + 5)
    at = f"MATCH(MIN({fkey}),{fkey},0)"

    def filing(head):
        return f"INDEX({rng(TAB_RST, head)},{at})"

    put(ws, rs_end + 1, RIGHT, f'="Next filing: "&IF(COUNT({fkey})=0,"none",{filing("Step")}&", "&IF('
                               f'{filing("Owner")}="","no owner",{filing("Owner")})&", "&IF({filing("Due")}="",'
                               f'"no due date","due "&{ymd(filing("Due"))}))')
    d["rst"] = (rs + 2, rs_end)
    d["rst_next"] = f"{L(RIGHT)}{rs_end + 1}"
    blocks.append(("Restructuring", rs, RIGHT, rs_end + 1, RIGHT + 5))

    # Incentives: the counts in the title, then what is still owed on awards that are not equity, one
    # row per currency or unit. Nothing is added across them.
    inc = ms_end + 2
    cin, uno = rng(TAB_AWARDS, "Commit. in"), rng(TAB_AWARDS, "Unit no.")
    n_units = f"COUNT({rng(TAB_AWARDS, 'Unit key')})"
    n_vest = f'COUNTIF({rng(TAB_AWARDS, "Next vesting")},"<="&({asof}+{NEXT_DAYS}))'
    title(inc, LEFT, f'="Incentives. Plans: "&{n_plans}&". Awards: "&{n_awards}&". Vesting inside {NEXT_DAYS} '
                     f'days: "&{n_vest}&". Awards with a check failing: "&{count(TAB_AWARDS, "fix")}'
                     f'&IF({n_units}>{SLOTS["units"]}," (first {SLOTS["units"]} units shown)","")')
    d["inc_title"] = f"A{inc}"
    header(ws, inc + 1, LEFT, ["Owed, not equity, in", "Counted as", "Outstanding", "Awards", "Of it vested"],
           right=(2, 3, 4))
    for k in range(1, SLOTS["units"] + 1):
        r = inc + 1 + k
        has = f"ISNUMBER(MATCH({k},{uno},0))"
        at_value = f'SUMPRODUCT(({cin}=$A{r})*({rng(TAB_AWARDS, "Unit")}<>$A{r}))'
        none = '"None recorded"' if k == 1 else '""'
        put(ws, r, 1, f'=IFERROR(INDEX({cin},MATCH({k},{uno},0))&"",{none})')
        put(ws, r, 2, f'=IF({has},IF({at_value}=0,"as awarded",IF({at_value}=COUNTIF({cin},$A{r}),'
                      f'"at a reference value","awarded and at a reference value")),"")')
        put(ws, r, 3, f'=IF({has},SUMIF({cin},$A{r},{rng(TAB_AWARDS, "Commitment")}),"")', fmt=FMT_DEC,
            right=True)
        put(ws, r, 4, f'=IF({has},COUNTIF({cin},$A{r}),"")', fmt=FMT_INT, right=True)
        put(ws, r, 5, f'=IF({has},SUMIF({cin},$A{r},{rng(TAB_AWARDS, "Vested open")}),"")', fmt=FMT_DEC,
            right=True)
    inc_end = inc + 1 + SLOTS["units"]
    band_rows(ws, inc + 2, inc_end, 1, 5)
    d["inc"] = (inc + 2, inc_end)
    blocks.append(("Incentives", inc, 1, inc_end, 5))

    # State line and closing line.
    areas_rng = f"F{hk + 2}:F{hk_end}"
    put(ws, 1, 1, f'={book["notes"][NOTE_LABELS["company"]]}&", as of "&{ymd(asof)}&". Needs you: "&{needs}'
                  f'&". Open resolutions: "&{res_open}&". Areas to act on: "&COUNTIF({areas_rng},"act")'
                  f'&". Dates in the next {NEXT_DAYS} days: "&{n_next}&"."'
                  f'&IF({steps_all}=0,""," Restructuring: "&{progress}&".")', bold=True)
    d["state"] = "A1"
    close = max(inc_end, rs_end + 1) + 2
    put(ws, close, LEFT, f'={book["notes"]["Closing line"]}')
    d["closing"] = f"{L(LEFT)}{close}"
    blocks.append(("State", 1, 1, 1, 13))
    blocks.append(("Closing line", close, LEFT, close, LEFT + 5))

    for i, w in enumerate((40, 34, 14, 11, 14, 12, 3, 32, 14, 12, 14, 12, 14), 1):
        ws.column_dimensions[L(i)].width = w
    last = max(ms_end, close)
    for r in range(1, last + 1):
        ws.row_dimensions[r].height = 15
    ws.print_area = f"A1:M{last}"
    ws.sheet_view.showGridLines = False
    ws.print_options.gridLines = False
    page(ws, one_page=True)
    book["last_row"] = last


# --------------------------------------------------------------------------------------------------
# Build and save
# --------------------------------------------------------------------------------------------------

def build(cfg, data=None):
    """Return (workbook, book). `book` holds the addresses the checks read."""
    notes, rows = resolve_data(data)
    if cfg.get("company"):
        notes["company"] = _clean(None, dict(kind="text"), cfg["company"], "--company")
    book = dict(notes={}, rows=rows, note_values=notes)
    wb = Workbook()
    wb._fonts[0] = Font(name=FONT_NAME, size=FONT_SIZE, family=2, color=C_TEXT)  # the default cell font
    sheets = {}
    for i, name in enumerate(TABS):
        sheets[name] = wb.active if i == 0 else wb.create_sheet()
        sheets[name].title = name
    write_notes(sheets[TAB_NOTES], book, cfg, notes)
    for tab in DATA_TABS:
        write_table(sheets[tab], tab, rows[tab], book["notes"]["As of"])
    write_dashboard(sheets[TAB_DASH], book)
    stamp = dt.datetime.combine(cfg["date"], dt.time(0, 0))
    wb.properties.creator = NAME
    wb.properties.title = f"Corporate register: {notes['company']}"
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


def make(out, company=None, data=None, date=None, as_of=None, force=False):
    """Build one workbook on disk. Returns `book`, the addresses the checks read."""
    if not out.lower().endswith(".xlsx"):
        raise RegisterError("--out must end in .xlsx")
    if os.path.exists(out) and not force:
        raise RegisterError(f"{out} already exists. Rows typed in it would be lost: add rows in place, or "
                            "carry them over with --dump and --data, then pass --force.")
    cfg = dict(company=company, date=date or dt.date.today(), as_of=as_of)
    wb, book = build(cfg, data)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    save(wb, out, dt.datetime.combine(cfg["date"], dt.time(0, 0)))
    book["cfg"] = cfg
    return book


# --------------------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------------------

ERRORS = ("#REF!", "#NAME?", "#DIV/0!", "#VALUE!", "#N/A", "#NUM!", "#NULL!", "Err:")
AS_OF = dt.date(2027, 1, 15)
SAMPLE = {
    "notes": {"company": "Group A", "jurisdiction": "Country A", "last_health_check": "2026-11-30",
              "reference_standard": "Model documentation A, edition and date read"},
    TAB_ENT: [
        {"Entity": "Holding A", "Role": "holding", "Form": "company limited by shares", "Seat": "City A",
         "Jurisdiction": "Country A", "Held by": "shareholders", "Purpose": "Holds the shares "
         "of the group companies and the intellectual property.", "Signs": "two jointly",
         "Tax residence": "Country A", "Register read": "2026-11-30", "URL": "https://example.com/register/a"},
        {"Entity": "Operating B", "Role": "operating", "Seat": "City B", "Jurisdiction": "Country B",
         "Held by": "Holding A", "% held": 1.0, "Purpose": "Sells and supports the product.",
         "Signs": "one alone", "Register read": "2025-10-01"},
        {"Entity": "Services C", "Role": "services", "Seat": "City A", "Jurisdiction": "Country A",
         "Held by": "Holding A", "% held": 0.6, "Purpose": "Employs the shared team."},
    ],
    TAB_RES: [
        {"Decision": "Approve the option grants of the fourth quarter", "Entity": "Holding A",
         "Body": "board", "Form": "circular", "Date": "2026-12-10", "Consent needed": "investor director",
         "Basis": "Shareholders agreement, clause on important board matters", "Vote": "unanimous",
         "Owner": "CFO", "Due": "2027-01-05", "Status": "open"},
        {"Decision": "Approve the annual accounts", "Entity": "Holding A", "Body": "shareholders",
         "Form": "meeting", "Date": "2026-06-20", "Owner": "Chair", "Due": "2026-07-15", "Status": "done",
         "Done on": "2026-07-10", "URL": "https://example.com/minutes/1"},
        {"Decision": "Open a bank account for Operating B", "Entity": "Operating B", "Body": "board",
         "Form": "meeting", "Date": "2027-01-08", "Owner": "CEO", "Due": "2027-02-28", "Status": "open"},
        {"Decision": "Adopt the travel policy", "Entity": "Holding A", "Body": "board", "Form": "meeting",
         "Date": "2027-01-08", "Owner": "COO", "Status": "open"},
    ],
    TAB_AUTH: [
        {"Act": "Customer contracts", "Entity": "Operating B", "Up to": 50000, "Currency": "EUR",
         "Who": "CEO", "Mode": "alone", "Prior approval": "none", "Basis": "Board regulations, signing "
         "authority clause", "Since": "2026-01-01", "Checked": "2026-11-30"},
        {"Act": "Borrowing and guarantees", "Entity": "Holding A", "Who": "two directors", "Mode": "jointly",
         "Prior approval": "board", "Since": "2026-01-01"},
        {"Act": "Bank payments", "Entity": "Holding A", "Up to": 10000, "Currency": "EUR", "Who": "CFO",
         "Mode": "jointly", "With": "CEO", "Basis": "Bank mandate", "Checked": "2025-06-01"},
    ],
    TAB_IC: [
        {"Agreement": "Management services", "Type": "services", "Provider": "Holding A",
         "Recipient": "Operating B", "Price": "cost plus a markup", "Method": "cost plus",
         "Support": "Benchmark study on file", "Signed": "2026-03-01", "Last review": "2026-03-01",
         "Owner": "CFO", "Status": "signed"},
        {"Agreement": "Loan to Operating B", "Type": "loan", "Provider": "Holding A",
         "Recipient": "Operating B", "Price": "interest at the published safe-haven rate", "Owner": "CFO",
         "Status": "draft"},
        {"Agreement": "IP licence", "Type": "IP licence", "Provider": "Holding A", "Recipient": "Operating B",
         "Price": "royalty on net sales", "Signed": "2025-09-01", "Support": "Comparable licences on file",
         "Owner": "CFO", "Status": "signed"},
    ],
    TAB_TAX: [
        {"Tax": "Withholding on dividends", "Entity": "Operating B", "Jurisdiction": "Country B",
         "On what": "Dividends from Operating B to Holding A", "Question": "Is relief available at source?",
         "Status": "open question", "Owner": "Tax adviser"},
        {"Tax": "Profit tax", "Entity": "Holding A", "Jurisdiction": "Country A", "On what": "Net profit",
         "Rule read": "Relief on qualifying participations, as read", "Source": "Tax act, article read",
         "Read on": "2026-12-01", "Status": "read", "Owner": "CFO"},
        {"Tax": "Interest on the group loan", "Entity": "Holding A", "Jurisdiction": "Country A",
         "On what": "Loan to Operating B", "Status": "not verified", "Owner": "CFO"},
    ],
    TAB_INS: [
        {"Policy": "Directors and officers", "Entity": "Holding A", "Insurer": "Insurer A",
         "Covers": "Directors and officers of every group company", "Limit": 2000000, "Deductible": 10000,
         "Currency": "EUR", "From": "2026-03-01", "To": "2027-02-28", "Renew by": "2027-01-31",
         "Lead (days)": 30, "Notify": "Any claim or circumstance, as soon as known", "Status": "in force"},
        {"Policy": "Cyber", "Entity": "Operating B", "Insurer": "Insurer B", "Limit": 1000000,
         "Currency": "EUR", "From": "2026-07-01", "To": "2027-06-30", "Lead (days)": 60, "Status": "in force"},
        {"Policy": "General liability", "Entity": "Operating B", "Insurer": "Insurer A", "Limit": 5000000,
         "Currency": "EUR", "From": "2026-01-01", "To": "2026-12-31", "Status": "in force"},
    ],
    TAB_CAL: [
        {"What": "Ordinary shareholders meeting", "Kind": "meeting", "Entity": "Holding A",
         "Date": "2027-06-15", "Lead (days)": 60, "Owner": "Chair", "Action": "Send the notice and the agenda",
         "Basis": "Articles, read from the official source", "From": "corporate-legal", "Repeats": "yearly",
         "Status": "open"},
        {"What": "Decide the renewal of the directors and officers policy", "Kind": "insurance",
         "Entity": "Holding A", "Date": "2027-01-31", "Lead (days)": 30, "Owner": "CFO",
         "Action": "Ask the broker for terms, decide", "From": "corporate-legal", "Status": "open"},
        {"What": "Notice deadline of the office lease", "Kind": "notice deadline", "Entity": "Operating B",
         "Date": "2027-01-10", "Lead (days)": 30, "Owner": "COO", "Action": "Give notice or let it renew",
         "Basis": "Lease, notice clause", "From": "contract-ops", "Status": "open"},
        {"What": "Trade mark renewal", "Kind": "renewal", "Entity": "Holding A", "Date": "2027-03-20",
         "Lead (days)": 90, "Owner": "CEO", "Action": "Instruct the agent", "From": "ip-legal",
         "Status": "open"},
        {"What": "Vesting cliff of two grants", "Kind": "vesting", "Entity": "Holding A",
         "Date": "2027-04-01", "Lead (days)": 14, "Owner": "CFO", "Action": "Update the option register",
         "From": "corporate-legal", "Status": "open"},
        {"What": "Adopt board regulations", "Kind": "gap", "Entity": "Holding A", "Date": "2027-02-15",
         "Lead (days)": 14, "Owner": "Chair", "Action": "Draft from the checklist, send to counsel",
         "From": "corporate-legal", "Status": "open"},
        {"What": "File the annual return", "Kind": "filing", "Entity": "Operating B", "Date": "2026-12-20",
         "Lead (days)": 30, "Owner": "CFO", "From": "corporate-legal", "Status": "done",
         "Done on": "2026-12-18"},
        {"What": "Yearly review of the management services price", "Kind": "intercompany review",
         "Entity": "Holding A", "Date": "2027-09-01", "Lead (days)": 30, "Owner": "CFO",
         "From": "corporate-legal", "Status": "open"},
    ],
    TAB_BOOKS: [
        {"Book": "Share register", "Entity": "Holding A", "Kind": "share register", "Required": "yes",
         "Basis": "Company law, article read on 2026-11-30", "Kept by": "Board secretary",
         "Where": "Restricted folder, corporate books", "Form": "electronic", "Last entry": "2026-06-20",
         "Reconciled": "2026-11-30", "Owner": "Chair", "Status": "kept"},
        {"Book": "Register of beneficial owners", "Entity": "Holding A", "Kind": "beneficial owners",
         "Required": "not verified", "Kept by": "Board secretary", "Owner": "Chair", "Status": "kept"},
        {"Book": "Board minutes", "Entity": "Holding A", "Kind": "board minutes", "Required": "yes",
         "Kept by": "Board secretary", "Where": "Restricted folder, corporate books", "Form": "both",
         "Last entry": "2025-09-12", "Reconciled": "2025-10-01", "Owner": "Chair", "Status": "kept"},
        {"Book": "Share register", "Entity": "Operating B", "Kind": "share register", "Required": "yes",
         "Owner": "CEO", "Status": "missing"},
        {"Book": "Register of beneficial owners", "Entity": "Operating B", "Kind": "beneficial owners",
         "Required": "no", "Basis": "Wholly held by Holding A, rule read on 2026-11-30",
         "Status": "not required"},
    ],
    TAB_RST: [
        {"Step": "Phase 1: prepare", "Phase": 1, "No.": 1, "Kind": "phase gate",
         "Before": "The board asks for the plan", "After": "Plan approved, tax answer in hand",
         "Owner": "Chair", "Due": "2027-02-28", "Status": "planned"},
        {"Step": "Approve the restructuring plan", "Phase": 1, "No.": 2, "Kind": "other",
         "Entity": "Holding A", "Act": "Board resolution", "Consent": "Board, majority as read",
         "Owner": "Chair", "Due": "2026-12-15", "Status": "done", "Done on": "2026-12-10"},
        {"Step": "Put the tax questions to the adviser", "Phase": 1, "No.": 3, "Kind": "other",
         "Entity": "Holding A", "Tax question": "Is the contribution neutral, and is a ruling advised?",
         "Ruling": "not needed", "Owner": "CFO", "Due": "2027-01-10", "Status": "in progress"},
        {"Step": "Phase 2: set up IP holder D", "Phase": 2, "No.": 4, "Kind": "phase gate",
         "Before": "Phase 1 closed", "After": "IP holder D entered and holding the trade marks",
         "Owner": "Chair", "Status": "planned"},
        {"Step": "Incorporate IP holder D", "Phase": 2, "No.": 5, "Kind": "new company",
         "Entity": "IP holder D", "Act": "Deed of incorporation, form as read",
         "Consent": "Board of Holding A", "Filing": "Entry in the official register",
         "Books": "Share register opened; Entities, Authority", "Moves": "Bank account to open",
         "Ruling": "not needed", "Depends on": "2", "Irreversible": "no", "Owner": "Counsel",
         "Due": "2027-02-20", "Status": "planned"},
        {"Step": "Contribute the trade marks to IP holder D", "Phase": 2, "No.": 6,
         "Kind": "business contribution", "Entity": "IP holder D", "Act": "Contribution agreement",
         "Consent": "Shareholders of Holding A, reserved matter", "Filing": "Capital increase filed",
         "Books": "IP register, share register", "Moves": "Licences in force, insurers told",
         "Tax question": "Is the transfer taxed, at what value?", "Ruling": "asked",
         "Before": "Ruling obtained", "After": "Marks recorded in the name of IP holder D",
         "Depends on": "5", "Irreversible": "yes", "Owner": "Counsel", "Due": "2027-03-31",
         "Status": "planned"},
        {"Step": "Merge Services C into Operating B", "Phase": 3, "No.": 7, "Kind": "merger",
         "Entity": "Operating B", "Act": "Merger agreement, form as read",
         "Consent": "Shareholders of both companies", "Filing": "Merger filed with the register",
         "Moves": "Employees informed, contracts assigned", "Ruling": "to ask", "Depends on": "6",
         "Irreversible": "yes", "Owner": "Counsel", "Due": "2027-06-30", "Status": "planned"},
        {"Step": "Tell the bank and the insurers of the merger", "Phase": 3, "No.": 8, "Kind": "other",
         "Entity": "Operating B", "Depends on": "7", "Owner": "CFO", "Status": "planned"},
        {"Step": "Move the seat of Services C", "Phase": 3, "No.": 9, "Kind": "move of seat",
         "Entity": "Services C", "Owner": "Counsel", "Status": "dropped"},
    ],
    TAB_PLANS: [
        {"Plan": "Option plan 1", "Instrument": "options", "Purpose": "align with owners",
         "Entity": "Holding A", "Eligible": "Employees and advisers of the group",
         "Vesting": "Four years, a cliff at one year, monthly after it", "Leavers": "all stated",
         "Rules": "complete", "Resolution": "Shareholders of Holding A, pool and plan rules",
         "Approved on": "2025-12-01", "Owner": "CFO", "Status": "in force"},
        {"Plan": "Cash plan 1", "Instrument": "cash plan", "Purpose": "retain", "Entity": "Operating B",
         "Pool": 300000, "Unit": "EUR", "Eligible": "Senior team of Operating B",
         "Vesting": "Three instalments a year apart, in service on each date", "Leavers": "all stated",
         "Rules": "complete", "Resolution": "Board of Operating B, plan and budget",
         "Approved on": "2025-11-20", "Owner": "CFO", "Next check": "2027-06-30", "Status": "in force"},
        {"Plan": "Phantom plan 1", "Instrument": "phantom shares", "Purpose": "share in an exit",
         "Entity": "Holding A", "Pool": 10000, "Unit": "phantom shares", "Eligible": "Team of Operating B",
         "Vesting": "Four years, a cliff at one year, quarterly after it; paid at an exit",
         "Leavers": "some missing",
         "Valuation": "Price per share of the last closed round, as recorded in the cap table",
         "Rules": "gaps", "Gaps": "No line for death or disability; no clawback",
         "Resolution": "Board of Holding A, plan rules", "Approved on": "2026-06-20", "Owner": "CFO",
         "Status": "in force"},
        {"Plan": "In kind plan 1", "Instrument": "award in kind", "Purpose": "retain",
         "Entity": "Holding A", "Unit": "units of Asset A", "Owner": "CEO", "Status": "draft"},
        {"Plan": "Cash plan 0", "Instrument": "cash plan", "Purpose": "reward a result",
         "Entity": "Operating B", "Pool": 20000, "Unit": "EUR", "Leavers": "all stated", "Rules": "complete",
         "Resolution": "Board of Operating B", "Approved on": "2024-01-15", "Owner": "CFO",
         "Status": "closed"},
    ],
    TAB_AWARDS: [
        {"Award": "Award 1", "Plan": "Cash plan 1", "Holder ID": "H-01", "Employer": "Operating B",
         "Grantor": "Operating B", "Units": 60000, "Unit": "EUR", "Granted": "2025-12-01",
         "Vest start": "2026-01-01", "Cliff (months)": 12, "Cliff %": 0.4, "Step (months)": 12, "Steps": 2,
         "Step %": 0.3, "Leavers": "all stated", "Resolution": "Board of Operating B, awards of the year",
         "Approved on": "2025-11-20", "Signed": "2025-12-05", "Settled": 24000, "Owner": "CFO",
         "Status": "live"},
        {"Award": "Award 2", "Plan": "Cash plan 1", "Holder ID": "H-02", "Employer": "Operating B",
         "Grantor": "Operating B", "Units": 45000, "Unit": "EUR", "Granted": "2026-02-15",
         "Vest start": "2026-03-01", "Cliff (months)": 12, "Cliff %": 0.4, "Step (months)": 12, "Steps": 2,
         "Step %": 0.3, "Leavers": "all stated", "Resolution": "Board of Operating B, awards of the year",
         "Approved on": "2026-02-10", "Signed": "2026-02-20", "Owner": "CFO", "Status": "live"},
        {"Award": "Award 3", "Plan": "Phantom plan 1", "Holder ID": "H-03", "Employer": "Operating B",
         "Grantor": "Holding A", "Units": 2000, "Unit": "phantom shares", "Granted": "2026-06-25",
         "Vest start": "2025-07-01", "Cliff (months)": 12, "Cliff %": 0.25, "Step (months)": 3, "Steps": 12,
         "Step %": 0.0625, "Condition": "Paid only at an exit", "Leavers": "some missing",
         "Resolution": "Board of Holding A, first awards", "Approved on": "2026-06-20",
         "Signed": "2026-06-30", "Reference value": 12.5, "Value in": "EUR",
         "Source": "Price per share of the last closed round, cap table", "As of": "2026-06-30",
         "Owner": "CFO", "Status": "live"},
        {"Award": "Award 4", "Plan": "In kind plan 1", "Holder ID": "H-04", "Employer": "Services C",
         "Grantor": "Holding A", "Units": 1.5, "Unit": "units of Asset A", "Granted": "2026-01-20",
         "Vest start": "2026-02-01", "Cliff (months)": 12, "Cliff %": 0.25, "Step (months)": 1, "Steps": 36,
         "Step %": 0.0208, "Leavers": "not read", "Reference value": 40000, "Owner": "CEO",
         "Status": "live"},
        {"Award": "Award 5", "Plan": "Cash plan 1", "Holder ID": "H-05", "Employer": "Operating B",
         "Grantor": "Operating B", "Units": 30000, "Unit": "EUR", "Granted": "2025-05-20",
         "Vest start": "2025-06-01", "Cliff (months)": 12, "Cliff %": 0.4, "Step (months)": 12, "Steps": 2,
         "Step %": 0.3, "Leavers": "all stated", "Resolution": "Board of Operating B, awards of the year",
         "Approved on": "2025-05-15", "Signed": "2025-05-25", "Ended on": "2026-09-30", "Owner": "CFO",
         "Status": "ended"},
        {"Award": "Award 6", "Plan": "Cash plan 0", "Holder ID": "H-01", "Employer": "Operating B",
         "Grantor": "Operating B", "Units": 20000, "Unit": "EUR", "Vest start": "2024-02-01",
         "Cliff (months)": 12, "Cliff %": 1.0, "Leavers": "all stated", "Resolution": "Board of Operating B",
         "Approved on": "2024-01-15", "Signed": "2024-01-20", "Settled": 20000, "Owner": "CFO",
         "Status": "settled"},
        {"Award": "Award 7", "Plan": "Option plan 1", "Holder ID": "H-06", "Units": 5000, "Unit": "options",
         "Owner": "CFO", "Status": "live"},
        {"Award": "Award 8", "Plan": "Plan nobody adopted", "Holder ID": "H-07", "Employer": "Operating B",
         "Grantor": "Operating B", "Units": 10000, "Unit": "USD", "Vest start": "2026-10-01",
         "Cliff (months)": 6, "Cliff %": 0.5, "Step (months)": 6, "Steps": 1, "Step %": 0.5,
         "Leavers": "all stated", "Signed": "2026-10-05", "Owner": "CEO", "Status": "live"},
    ],
}
# The five defects the incentive tabs exist to name: the sample must show each of them.
MUST_SHOW = ("schedule does not sum to 100 percent", "no approval recorded",
             "grantor is not the employer and no recharge recorded", "agreement not signed",
             "leaver cases not all stated")


class Checks:
    def __init__(self):
        self.passed, self.failed = 0, []

    def ok(self, condition, message):
        if condition:
            self.passed += 1
        else:
            self.failed.append(message)

    def same(self, got, expected, message):
        self.ok(got == expected, f"{message}: workbook {got!r}, expected {expected!r}")


def add_months(day, months):
    """The same day of the month, that many months on; the last day where the month is shorter."""
    y, m = divmod(day.year * 12 + day.month - 1 + months, 12)
    last = (dt.date(y + (m == 11), (m + 1) % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(y, m + 1, min(day.day, last))


def incentives(rows, as_of):
    """Plans and awards computed in Python: what each formula column must show, row by row."""
    def day(row, key):
        return _date(row[key], key) if row.get(key) else None

    def same(a, b):                     # a spreadsheet compares text without regard to case
        return str(a or "").lower() == str(b or "").lower()

    plans, awards = rows[TAB_PLANS], rows[TAB_AWARDS]
    agreements = [r.get("Agreement") for r in rows[TAB_IC]]
    out_awards = []
    for r in awards:
        plan = next((p for p in plans if same(p["Plan"], r.get("Plan"))), None) if r.get("Plan") else None
        inst = (plan or {}).get("Instrument", "")
        units, settled, status = r.get("Units"), r.get("Settled", 0), r.get("Status", "")
        start, ended = day(r, "Vest start"), day(r, "Ended on")
        cliff, cliff_pct = r.get("Cliff (months)", 0), r.get("Cliff %", 0)
        step, steps, step_pct = r.get("Step (months)", 0), r.get("Steps", 0), r.get("Step %", 0)
        sched = cliff_pct + steps * step_pct if "Cliff %" in r or "Step %" in r else None
        months = done = vested = unvested = nxt = None
        if start:
            to = min(as_of, ended) if ended else as_of
            whole = (to.year - start.year) * 12 + to.month - start.month
            months = -1 if to < start else whole - (add_months(start, whole) > to)
            done = 0 if months < cliff or not step else min(steps, (months - cliff) // step)
        stopped = bool(ended) or status == "ended"
        if months is not None and units is not None and status != "dropped":
            vested = units * (0 if months < cliff else min(1, cliff_pct + done * step_pct))
            unvested = 0 if stopped else units - vested
            if not stopped and status != "settled":
                if months < cliff and cliff_pct > 0:
                    nxt = add_months(start, cliff)
                elif step and done < steps:
                    nxt = add_months(start, cliff + (done + 1) * step)
        open_units = None if units is None else 0 if status in ("settled", "dropped") else \
            max(0, (vested or 0) - settled) if stopped else units - settled
        valued = all(r.get(k) not in (None, "") for k in ("Reference value", "Value in", "Source", "As of"))
        factor = r["Reference value"] if valued else 1
        commitment = None if open_units is None or inst in EQUITY else open_units * factor
        commit_in = "" if not commitment else r["Value in"] if valued else r.get("Unit", "")
        vested_open = None if commitment is None else min(open_units, max(0, (vested or 0) - settled)) * factor
        wrong = {
            "no plan recorded": not r.get("Plan"),
            f"plan not on {TAB_PLANS}": bool(r.get("Plan")) and plan is None,
            "equity award: its home is the cap table": inst in EQUITY,
            "no approval recorded": not r.get("Resolution") or not r.get("Approved on"),
            "no employer or grantor recorded": not r.get("Employer") or not r.get("Grantor"),
            "grantor is not the employer and no recharge recorded":
                bool(r.get("Employer")) and bool(r.get("Grantor")) and not same(r["Employer"], r["Grantor"])
                and not any(same(a, r.get("Recharge")) for a in agreements if r.get("Recharge")),
            "agreement not signed": not r.get("Signed"),
            "leaver cases not all stated": r.get("Leavers") != "all stated",
            "no units or unit": units is None or not r.get("Unit"),
            "no vesting schedule": not start,
            "schedule does not sum to 100 percent": sched is not None and round(sched, 6) != 1,
            "reference value without source, date or currency": "Reference value" in r and not valued,
            "settled above vested": vested is not None and round(settled - vested, 6) > 0,
            "ended with no date": status == "ended" and not ended,
            "no owner": not r.get("Owner"),
        }
        said = [m for _, m in AWARD_CHECKS if wrong[m]]
        timing = status if status in ("dropped", "settled") else "fix" if said else "ended" if stopped else \
            "vested" if not nxt else "vests soon" if nxt <= as_of + dt.timedelta(days=NEXT_DAYS) else "vesting"
        out_awards.append(dict(instrument=inst, vested=vested, unvested=unvested, next=nxt,
                               commitment=commitment, commit_in=commit_in, vested_open=vested_open,
                               timing=timing, check="; ".join(said) or IN_ORDER, valued=valued))
    out_plans = []
    for p in plans:
        mine = [a for a in awards if same(a.get("Plan"), p["Plan"]) and a.get("Status") != "dropped"]
        in_unit = [a for a in mine if same(a.get("Unit"), p.get("Unit"))] if p.get("Unit") else []
        awarded = sum(a.get("Units", 0) for a in in_unit) if p.get("Unit") else None
        unallocated = None if awarded is None or p.get("Pool") is None else p["Pool"] - awarded
        inst, status = p.get("Instrument", ""), p.get("Status", "")
        wrong = {
            "no instrument": not inst,
            "purpose not stated": not p.get("Purpose"),
            "no approval recorded": (status == "in force" or bool(mine))
                and (not p.get("Resolution") or not p.get("Approved on")),
            "awards under a plan not in force": bool(mine) and status not in ("in force", "closed"),
            "no pool or unit": inst not in EQUITY and (p.get("Pool") is None or not p.get("Unit")),
            "awarded above the pool": unallocated is not None and round(unallocated, 6) < 0,
            "an award is in another unit than the pool": bool(p.get("Unit")) and len(mine) > len(in_unit),
            "leaver cases not all stated": p.get("Leavers") != "all stated",
            "plan rules incomplete or not read": p.get("Rules") != "complete",
            "no valuation rule": inst in ("phantom shares", "award in kind") and not p.get("Valuation"),
            "no owner": not p.get("Owner"),
        }
        said = [m for _, m in PLAN_CHECKS if wrong[m]]
        if status == "closed":
            timing = "closed"
        elif status != "in force" and not mine:
            timing = "draft"
        elif said:
            timing = "fix"
        else:
            due = day(p, "Next check") or day(p, "Approved on") + dt.timedelta(days=RECHECK_DAYS)
            timing = "check" if due < as_of else "in force"
        out_plans.append(dict(awards=len(mine), awarded=awarded, unallocated=unallocated, timing=timing,
                              check="; ".join(said) or IN_ORDER))
    # The block of the opening tab: one line per currency or unit, in the order each first appears.
    units = []
    for a in out_awards:
        if a["commit_in"] and not any(same(a["commit_in"], u) for u in units):
            units.append(a["commit_in"])
    block = []
    for u in units:
        mine = [(a, r) for a, r in zip(out_awards, awards) if same(a["commit_in"], u)]
        at_value = sum(1 for a, r in mine if not same(r.get("Unit"), u))
        block.append((u, "as awarded" if not at_value else "at a reference value"
                      if at_value == len(mine) else "awarded and at a reference value",
                      sum(a["commitment"] for a, _ in mine),
                      len(mine), sum(a["vested_open"] for a, _ in mine)))
    horizon = as_of + dt.timedelta(days=NEXT_DAYS)
    n_plans = sum(1 for p in out_plans if p["timing"] != "closed")
    n_awards = sum(1 for a in out_awards if a["timing"] not in ("dropped", "settled"))
    title = (f"Incentives. Plans: {n_plans}. Awards: {n_awards}. Vesting inside {NEXT_DAYS} days: "
             f"{sum(1 for a in out_awards if a['next'] and a['next'] <= horizon)}. Awards with a check "
             f"failing: {sum(1 for a in out_awards if a['timing'] == 'fix')}"
             + (f" (first {SLOTS['units']} units shown)" if len(units) > SLOTS["units"] else ""))
    return dict(plans=out_plans, awards=out_awards, block=block, title=title, n_plans=n_plans,
                n_awards=n_awards)


def reference(rows, notes, as_of):
    """The opening tab computed in Python from the same rows, to compare with the recalculated workbook."""
    def day(row, key):
        return _date(row[key], key) if row.get(key) else None

    def due_check(last, nxt):
        return (nxt or last + dt.timedelta(days=RECHECK_DAYS)) < as_of

    t = {}
    t[TAB_ENT] = ["not read" if not day(r, "Register read") else
                  "check" if due_check(day(r, "Register read"), day(r, "Next check")) else "read"
                  for r in rows[TAB_ENT]]
    t[TAB_RES] = [r["Status"] if r.get("Status") in ("done", "dropped") else
                  "no due date" if not day(r, "Due") else "late" if day(r, "Due") < as_of else "open"
                  for r in rows[TAB_RES]]
    t[TAB_AUTH] = ["no basis" if not r.get("Basis") else "not checked" if not day(r, "Checked") else
                   "check" if due_check(day(r, "Checked"), day(r, "Next check")) else "checked"
                   for r in rows[TAB_AUTH]]
    t[TAB_IC] = []
    for r in rows[TAB_IC]:
        if r.get("Status") == "ended":
            t[TAB_IC].append("ended")
        elif not day(r, "Signed"):
            t[TAB_IC].append("not signed")
        elif not r.get("Support"):
            t[TAB_IC].append("no support")
        else:
            last = day(r, "Last review") or day(r, "Signed")
            t[TAB_IC].append("review" if due_check(last, day(r, "Next review")) else "reviewed")
    t[TAB_TAX] = []
    for r in rows[TAB_TAX]:
        s = r.get("Status") or "open question"
        if s in ("open question", "not verified"):
            t[TAB_TAX].append(s)
        elif not day(r, "Read on"):
            t[TAB_TAX].append("no date")
        else:
            t[TAB_TAX].append("check" if due_check(day(r, "Read on"), day(r, "Next check")) else s)
    t[TAB_INS] = []
    for r in rows[TAB_INS]:
        if r.get("Status") == "ended":
            t[TAB_INS].append("ended")
        elif not day(r, "To"):
            t[TAB_INS].append("no end date")
        elif day(r, "To") < as_of:
            t[TAB_INS].append("expired")
        else:
            decide = (day(r, "Renew by") or day(r, "To")) - dt.timedelta(days=r.get("Lead (days)", 0))
            t[TAB_INS].append("renew" if decide <= as_of else "in force")
    t[TAB_CAL] = []
    for r in rows[TAB_CAL]:
        if r.get("Status") in ("done", "dropped"):
            t[TAB_CAL].append(r["Status"])
        elif not day(r, "Date"):
            t[TAB_CAL].append("no date")
        elif day(r, "Date") < as_of:
            t[TAB_CAL].append("late")
        else:
            lead = dt.timedelta(days=r.get("Lead (days)", 0))
            t[TAB_CAL].append("due" if day(r, "Date") - lead <= as_of else "later")

    t[TAB_BOOKS] = [r["Status"] if r.get("Status") in ("not required", "missing") else
                    "not reconciled" if not day(r, "Reconciled") else
                    "check" if due_check(day(r, "Reconciled"), day(r, "Next check")) else "reconciled"
                    for r in rows[TAB_BOOKS]]
    t[TAB_RST] = [r["Status"] if r.get("Status") in ("done", "dropped") else
                  "ruling first" if r.get("Ruling") in ("to ask", "asked", "not verified") else
                  "no due date" if not day(r, "Due") else "late" if day(r, "Due") < as_of else "open"
                  for r in rows[TAB_RST]]
    inc = incentives(rows, as_of)
    t[TAB_PLANS] = [p["timing"] for p in inc["plans"]]
    t[TAB_AWARDS] = [a["timing"] for a in inc["awards"]]

    def n(tab, *words):
        return sum(1 for x in t[tab] if x in words)

    # The restructuring block: one line per phase, the title, the next filing.
    rst = [(max(1, r.get("Phase") or 0), r, t[TAB_RST][i]) for i, r in enumerate(rows[TAB_RST])]
    phases = []
    for k in range(1, SLOTS["phases"] + 1):
        mine = [(r, w) for p, r, w in rst if p == k and w != "dropped"]
        if not mine:
            phases.append(("", "", "", "", "", ""))
            continue
        done = sum(1 for _, w in mine if w == "done")
        first_gate = next((r["Step"] for p, r, w in rst if p == k and r.get("Kind") == "phase gate"), None)
        state = "done" if done == len(mine) else "in progress" if done or any(
            r.get("Status") == "in progress" for r, _ in mine) else "not started"
        phases.append((first_gate or f"Phase {k}", len(mine), done, sum(1 for _, w in mine if w == "late"),
                       sum(1 for _, w in mine if w == "ruling first"), state))
    live = [x for x in rst if x[2] != "dropped"]
    still = [p for p, _, w in rst if w in STEP_OPEN]
    done_all, late_all = n(TAB_RST, "done"), n(TAB_RST, "late")
    progress = "" if not live else f"all {len(live)} steps done" if not still else \
        f"phase {min(still)} in progress, {done_all} of {len(live)} steps done"
    rst_title = "Restructuring: " + ("none recorded" if not live else progress
                                     + (f", late {late_all}" if late_all else "")
                                     + (f" (first {SLOTS['phases']} phases shown)"
                                        if max(p for p, _, _ in rst) > SLOTS["phases"] else ""))
    to_file = sorted((day(r, "Due") or dt.date.max, i, r) for i, (p, r, w) in enumerate(rst)
                     if w in STEP_OPEN and r.get("Filing") and not r.get("Filed on"))
    if to_file:
        due, _, r = to_file[0]
        rst_next = (f"Next filing: {r['Step']}, {r.get('Owner') or 'no owner'}, "
                    + (f"due {due.isoformat()}" if r.get("Due") else "no due date"))
    else:
        rst_next = "Next filing: none"

    cal, res = rows[TAB_CAL], rows[TAB_RES]
    needs = sorted(
        [(day(r, "Date"), 0, i, r["What"], r.get("Action", ""), r.get("Owner", ""), t[TAB_CAL][i], TAB_CAL)
         for i, r in enumerate(cal) if t[TAB_CAL][i] in ("late", "due")] +
        [(day(r, "Due"), 1, i, r["Decision"], "Carry out, or record as done", r.get("Owner", ""), "late",
          TAB_RES) for i, r in enumerate(res) if t[TAB_RES][i] == "late"])
    open_res = sorted([(day(r, "Due") or dt.date.max, i, r["Decision"]) for i, r in enumerate(res)
                       if t[TAB_RES][i] in ("open", "late", "no due date")])
    horizon = as_of + dt.timedelta(days=NEXT_DAYS)
    nxt = sorted([(day(r, "Date"), i, r["What"]) for i, r in enumerate(cal)
                  if t[TAB_CAL][i] in ("due", "later") and day(r, "Date") <= horizon])
    ins = sorted([(day(r, "Renew by") or day(r, "To") or dt.date.max, i, r["Policy"])
                  for i, r in enumerate(rows[TAB_INS]) if r.get("Status") != "ended"])
    months = []
    for k in range(SLOTS["months"]):
        y, m = divmod(as_of.month - 1 + k, 12)
        y += as_of.year
        inside = [i for i, r in enumerate(cal) if day(r, "Date") and (day(r, "Date").year, day(r, "Date").month)
                  == (y, m + 1)]
        months.append((f"{y}-{m + 1:02d}", sum(1 for i in inside if t[TAB_CAL][i] == "due"),
                       sum(1 for i in inside if t[TAB_CAL][i] == "later")))
    gaps = [t[TAB_CAL][i] for i, r in enumerate(cal) if r.get("Kind") == "gap"]
    areas = {
        "Entities and registers": (len(rows[TAB_ENT]), 0, n(TAB_ENT, "not read", "check")),
        "Company books": (len(rows[TAB_BOOKS]) - n(TAB_BOOKS, "not required"), n(TAB_BOOKS, "missing"),
                          n(TAB_BOOKS, "not reconciled", "check")),
        "Restructuring": (len(rows[TAB_RST]) - n(TAB_RST, "done", "dropped"), n(TAB_RST, "late"),
                          n(TAB_RST, "ruling first", "no due date")),
        "Resolutions": (len(open_res), n(TAB_RES, "late"), n(TAB_RES, "no due date")),
        "Signing authority": (len(rows[TAB_AUTH]), n(TAB_AUTH, "no basis"), n(TAB_AUTH, "not checked", "check")),
        "Intercompany agreements": (len(rows[TAB_IC]) - n(TAB_IC, "ended"), n(TAB_IC, "not signed"),
                                    n(TAB_IC, "no support", "review")),
        "Tax map": (len(rows[TAB_TAX]), 0, n(TAB_TAX, "open question", "not verified", "check", "no date")),
        "Insurance": (len(rows[TAB_INS]) - n(TAB_INS, "ended"), n(TAB_INS, "expired"),
                      n(TAB_INS, "renew", "no end date")),
        "Incentives": (inc["n_plans"] + inc["n_awards"], n(TAB_PLANS, "fix") + n(TAB_AWARDS, "fix"),
                       n(TAB_AWARDS, "vests soon") + n(TAB_PLANS, "check", "draft")),
        "Dated obligations": (len(cal) - n(TAB_CAL, "done", "dropped"), n(TAB_CAL, "late"),
                              n(TAB_CAL, "due", "no date")),
        "Health check gaps": (sum(1 for g in gaps if g in ("late", "due", "later", "no date")),
                              sum(1 for g in gaps if g == "late"),
                              sum(1 for g in gaps if g in ("due", "later", "no date"))),
    }
    status = {a: "no data yet" if v[0] == 0 else "act" if v[1] else "watch" if v[2] else "in order"
              for a, v in areas.items()}
    return dict(timing=t, needs=needs, open_res=open_res, next=nxt, ins=ins, months=months, areas=areas,
                phases=phases, rst_title=rst_title, rst_next=rst_next, progress=progress, incentives=inc,
                status=status, jurisdictions=len({r.get("Jurisdiction") for r in rows[TAB_ENT]
                                                 if r.get("Jurisdiction")}))


def check_structure(path, book, ck, tag):
    wb = load_workbook(path)
    ck.same(tuple(wb.sheetnames), TABS, f"{tag}: tabs in order")
    ck.ok(wb.active.title == TAB_DASH, f"{tag}: opens on {TAB_DASH}")
    for tab in DATA_TABS:
        ws = wb[tab]
        heads = [c.value for c in ws[1]]
        ck.same(heads, [c["h"] for c in SPECS[tab]["cols"]], f"{tag}: {tab} header")
        ck.ok(all(c.font.bold and (c.fill.start_color.rgb or "")[-6:] == C_HEADER for c in ws[1]),
              f"{tag}: {tab} header is bold on the house fill")
        ck.ok(ws.freeze_panes == "B2" and ws.auto_filter.ref, f"{tag}: {tab} frozen and filtered")
        ck.ok(not ws.merged_cells.ranges, f"{tag}: {tab} has no merged cell")
        ck.ok(max(len(h) for h in heads) <= 15, f"{tag}: {tab} headers are short")
        for c in SPECS[tab]["cols"]:
            if c["kind"] == "formula":
                cell = ws[f"{letters(tab)[c['h']]}{LAST}"]
                ck.ok(isinstance(cell.value, str) and cell.value.startswith("="),
                      f"{tag}: {tab}, {c['h']} is a formula down to row {LAST}")
        typed = len(book["rows"][tab])
        ck.same(sum(1 for r in range(FIRST, LAST + 1) if ws.cell(row=r, column=1).value), typed,
                f"{tag}: {tab} rows written")
    dash = wb[TAB_DASH]
    typed_numbers = [c.coordinate for row in dash.iter_rows() for c in row
                     if isinstance(c.value, (int, float)) and not isinstance(c.value, bool)]
    ck.ok(not typed_numbers, f"{tag}: a number is typed on the opening tab: {typed_numbers[:5]}")
    ck.ok(not dash.merged_cells.ranges and dash.sheet_view.showGridLines is False,
          f"{tag}: opening tab has no merged cell and no gridlines")
    ck.ok(dash.page_setup.fitToHeight == 1 and dash.page_setup.orientation == "landscape",
          f"{tag}: opening tab prints on one landscape page")
    spans = [(name, r1, c1, r2, c2) for name, r1, c1, r2, c2 in book["blocks"]]
    for i, a in enumerate(spans):
        for b in spans[i + 1:]:
            apart = a[3] < b[1] or b[3] < a[1] or a[4] < b[2] or b[4] < a[2]
            ck.ok(apart, f"{tag}: blocks {a[0]} and {b[0]} overlap")
    known = "|".join(re.escape(q(t)) for t in TABS)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if not isinstance(v, str):
                    continue
                ck.ok("\u2014" not in v and "\u2013" not in v, f"{tag}: a dash in {ws.title}!{c.coordinate}")
                if v.startswith("="):
                    bare = re.sub(r'"[^"]*"', '""', v)
                    used = set(re.findall(r"([A-Z][A-Z0-9.]+)\(", bare))
                    ck.ok(not used & set(FORBIDDEN_FUNCTIONS),
                          f"{tag}: {ws.title}!{c.coordinate} uses {sorted(used & set(FORBIDDEN_FUNCTIONS))}")
                    for sheet in re.findall(r"('[^']+'|[A-Za-z_]+)!", bare):
                        ck.ok(re.fullmatch(known, sheet) is not None,
                              f"{tag}: {ws.title}!{c.coordinate} points at an unknown tab {sheet}")
    with zipfile.ZipFile(path) as z:
        charts = [n for n in z.namelist() if n.startswith("xl/charts/chart")]
        ck.same(len(charts), 1, f"{tag}: one chart")
        if charts:
            xml = z.read(charts[0]).decode("utf8")
            ck.ok(xml.count("<ser>") == 2 and "barChart" in xml and 'val="stacked"' in xml,
                  f"{tag}: a stacked column chart of two series")
        styles = z.read("xl/styles.xml").decode("utf8")
        ck.ok('val="Arial"' in styles.split("<fonts", 1)[1].split("</font>", 1)[0],
              f"{tag}: default font is Arial")
        ck.ok(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist()), f"{tag}: archive dates fixed")


def find_office():
    return shutil.which("soffice") or shutil.which("libreoffice")


def recalculate(path, outdir, fmt="xlsx"):
    """Let LibreOffice open, compute and convert the file. Returns the converted path."""
    exe = find_office()
    if not exe:
        raise RegisterError("LibreOffice is not installed: soffice or libreoffice is not on the path")
    os.makedirs(outdir, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="lo-profile-")
    try:
        subprocess.run([exe, f"-env:UserInstallation=file://{profile}", "--headless", "--calc",
                        "--convert-to", fmt, "--outdir", outdir, path],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    out = os.path.join(outdir, os.path.splitext(os.path.basename(path))[0] + "." + fmt)
    if not os.path.exists(out):
        raise RegisterError(f"LibreOffice did not write {out}")
    return out


def check_values(path, book, ck, tag, work, as_of):
    """Recalculate with LibreOffice and compare the opening tab with the Python reference."""
    out = recalculate(path, os.path.join(work, "recalc"))
    wb = load_workbook(out, data_only=True)
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    ck.ok(not any(c.value.startswith(e) for e in ERRORS),
                          f"{tag}: error value in {ws.title}!{c.coordinate}: {c.value}")
    ref = reference(book["rows"], book["note_values"], as_of)
    for tab in DATA_TABS:
        col_letter = letters(tab)["Timing"]
        got = [wb[tab][f"{col_letter}{FIRST + i}"].value for i in range(len(book["rows"][tab]))]
        ck.same(got, ref["timing"][tab], f"{tag}: {tab} Timing")
        ck.ok(wb[tab][f"{col_letter}{LAST}"].value in (None, ""), f"{tag}: {tab} Timing empty on an empty row")
    ws, d = wb[TAB_DASH], book["dash"]

    def v(addr):
        x = ws[addr].value
        return x.date() if isinstance(x, dt.datetime) else ("" if x is None else x)

    for area, (n, act, watch) in ref["areas"].items():
        ck.same((v(d[area]["records"]), v(d[area]["act"]), v(d[area]["watch"]), v(d[area]["status"])),
                (n, act, watch, ref["status"][area]), f"{tag}: housekeeping, {area}")
    first, last = d["needs"]
    for k in range(last - first + 1):
        r = first + k
        if k < len(ref["needs"]):
            date, _, _, what, action, owner, timing, where = ref["needs"][k]
            ck.same((v(f"A{r}"), v(f"B{r}"), v(f"C{r}"), v(f"D{r}"), v(f"E{r}"), v(f"F{r}")),
                    (what, action, owner, date, timing, where), f"{tag}: needs you, line {k + 1}")
        else:
            ck.same(v(f"A{r}"), "Nothing needs you" if k == 0 else "", f"{tag}: needs you, line {k + 1}")
    for key, col_letter, expect in (("res", "A", [x[2] for x in ref["open_res"]]),
                                    ("next", "H", [x[2] for x in ref["next"]]),
                                    ("ins", "H", [x[2] for x in ref["ins"]])):
        first, last = d[key]
        got = [v(f"{col_letter}{r}") for r in range(first, last + 1)]
        want = (expect + [""] * SLOTS[key])[:SLOTS[key]]
        ck.same(got, want, f"{tag}: block {key}")
    first, last = d["months"]
    got = [(v(f"A{r}"), v(f"B{r}"), v(f"C{r}")) for r in range(first, last + 1)]
    ck.same(got, ref["months"], f"{tag}: dates by month")
    first, last = d["group"]
    got = [v(f"H{r}") for r in range(first, last + 1)]
    names = [r["Entity"] for r in book["rows"][TAB_ENT]]
    ck.same(got, (names + [""] * SLOTS["group"])[:SLOTS["group"]], f"{tag}: the group")
    n_needs, n_res = len(ref["needs"]), len(ref["open_res"])
    acts = sum(1 for s in ref["status"].values() if s == "act")
    state = v(d["state"])
    want = (f"{book['note_values']['company']}, as of {as_of.isoformat()}. Needs you: {n_needs}. "
            f"Open resolutions: {n_res}. Areas to act on: {acts}. Dates in the next {NEXT_DAYS} days: "
            f"{len(ref['next'])}." + (f" Restructuring: {ref['progress']}." if ref["progress"] else ""))
    ck.same(state, want, f"{tag}: state line")
    first, last = d["rst"]
    got = [tuple(v(f"{L(8 + j)}{r}") for j in range(6)) for r in range(first, last + 1)]
    ck.same(got, ref["phases"], f"{tag}: restructuring by phase")
    ck.same(v(d["rst_title"]), ref["rst_title"], f"{tag}: restructuring title")
    ck.same(v(d["rst_next"]), ref["rst_next"], f"{tag}: next filing")
    ck.ok(str(v(d["group_title"])).startswith(f"The group. Entities: {len(names)}. Jurisdictions: "
                                              f"{ref['jurisdictions']}"),
          f"{tag}: group title reads {v(d['group_title'])!r}")
    ck.ok(str(v(d["needs_title"])).startswith(f"Needs you: {n_needs}"), f"{tag}: needs title")
    ck.same(v(d["closing"]), CLOSING, f"{tag}: closing line")
    # Incentives: every computed column of the two tabs, then the block of the opening tab.
    inc = ref["incentives"]

    def cell(tab, header, i):
        x = wb[tab][f"{letters(tab)[header]}{FIRST + i}"].value
        if isinstance(x, dt.datetime):
            return x.date()
        return "" if x is None else round(float(x), 6) if isinstance(x, (int, float)) else x

    def want(x):
        return "" if x is None else round(float(x), 6) if isinstance(x, (int, float)) else x

    for i, p in enumerate(inc["plans"]):
        ck.same((cell(TAB_PLANS, "Awards", i), cell(TAB_PLANS, "Awarded", i), cell(TAB_PLANS, "Unallocated", i),
                 cell(TAB_PLANS, "Check", i)),
                (want(p["awards"]), want(p["awarded"]), want(p["unallocated"]), p["check"]),
                f"{tag}: plan {i + 1}, awards, awarded, unallocated, check")
    for i, a in enumerate(inc["awards"]):
        ck.same(tuple(cell(TAB_AWARDS, h, i) for h in ("Instrument", "Vested", "Unvested", "Next vesting",
                                                        "Commitment", "Commit. in", "Vested open", "Check")),
                (a["instrument"], want(a["vested"]), want(a["unvested"]), want(a["next"]),
                 want(a["commitment"]), a["commit_in"], want(a["vested_open"]), a["check"]),
                f"{tag}: award {i + 1}, instrument, vesting, commitment, check")
    ck.same(v(d["inc_title"]), inc["title"], f"{tag}: incentives title")
    first, last = d["inc"]
    got = [tuple(want(v(f"{L(1 + j)}{r}")) for j in range(5)) for r in range(first, last + 1)]
    lines = [tuple(want(x) for x in line) for line in inc["block"]] or [("None recorded", "", "", "", "")]
    ck.same(got, (lines + [("", "", "", "", "")] * SLOTS["units"])[:SLOTS["units"]],
            f"{tag}: owed on awards that are not equity, by currency or unit")
    total = sum(m[1] + m[2] for m in ref["months"])
    ck.ok(str(v(d["chart_title"])).startswith(f"Dates by month: {total} open"),
          f"{tag}: chart title reads {v(d['chart_title'])!r}")
    owed = "; ".join(f"{line[2]:,.2f} {line[0]} ({line[1]})" for line in inc["block"]) or "nothing"
    return dict(state=state, housekeeping=v(d["housekeeping_title"]), chart=v(d["chart_title"]),
                restructuring=f'{v(d["rst_title"])}. {v(d["rst_next"])}',
                incentives=f'{v(d["inc_title"])}. Owed, not equity: {owed}')


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="corporate-register-selftest-")
    os.makedirs(work, exist_ok=True)
    date = dt.date(2027, 1, 15)
    report = []
    if with_recalc and not find_office():
        print("LibreOffice is not installed: the recalculation is skipped, structure checks only.")
        with_recalc = False
    try:
        for tag, data in (("empty", None), ("sample", SAMPLE)):
            path = os.path.join(work, f"{tag}.xlsx")
            book = make(path, data=json.loads(json.dumps(data)) if data else None, date=date,
                        as_of=AS_OF, force=True)
            check_structure(path, book, ck, tag)
            if with_recalc:
                got = check_values(path, book, ck, tag, work, AS_OF)
                report += [f"{tag}: {got['state']}", f"{tag}: {got['housekeeping']}", f"{tag}: {got['chart']}",
                           f"{tag}: {got['restructuring']}", f"{tag}: {got['incentives']}"]
        # The incentive tabs: the sample shows each defect they exist to name, in words; amounts in
        # two currencies and one unit stay three lines; an equity grant typed here is sent back.
        inc = incentives(resolve_data(json.loads(json.dumps(SAMPLE)))[1], AS_OF)
        said = {m for a in inc["awards"] for m in a["check"].split("; ")}
        for message in MUST_SHOW:
            ck.ok(message in said, f"the sample shows no award with: {message}")
        ck.same([line[0] for line in inc["block"]], ["EUR", "units of Asset A", "USD"],
                "what is owed is kept apart by currency and unit")
        ck.same([a["commitment"] for a in inc["awards"]][6], None, "an equity award carries no commitment")
        ck.ok("equity award: its home is the cap table" in inc["awards"][6]["check"],
              "an equity grant typed on Awards is not sent back to the cap table")
        ck.ok(inc["awards"][3]["commit_in"] == "units of Asset A" and not inc["awards"][3]["valued"],
              "a reference value with no source or date was used")
        ck.same((inc["awards"][0]["vested"], inc["awards"][0]["next"]), (24000.0, dt.date(2028, 1, 1)),
                "vesting of the first award")
        ck.same(add_months(dt.date(2026, 1, 31), 1), dt.date(2026, 2, 28), "a month added to the 31st")
        ck.ok(all(m for _, m in PLAN_CHECKS + AWARD_CHECKS) and len({m for _, m in AWARD_CHECKS})
              == len(AWARD_CHECKS), "a check has no words, or two checks share them")
        # A live build reads TODAY(); the same arguments give the same bytes; no silent overwrite.
        a, b = os.path.join(work, "same-a.xlsx"), os.path.join(work, "same-b.xlsx")
        book = make(a, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        make(b, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        ck.ok(load_workbook(a)[TAB_NOTES]["B3"].value == "=TODAY()", "a live build does not read TODAY()")
        digest = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (a, b)]
        ck.ok(digest[0] == digest[1], "two builds with the same arguments differ")
        try:
            make(a, date=date)
            ck.ok(False, "an existing file was replaced without --force")
        except RegisterError:
            ck.ok(True, "")
        # Carry over: what --dump reads back is what was given.
        back = dump(a)
        want = json.loads(json.dumps(SAMPLE))
        ck.ok("_not_carried" not in back, "dump reports columns it could not carry")
        for tab in DATA_TABS:
            ck.same(back.get(tab), want[tab], f"dump of {tab}")
        ck.same(back["notes"].get("company"), "Group A", "dump of the company name")
        make(os.path.join(work, "carried.xlsx"), data=back, date=date, force=True)
        # Update in place: the plan first, then the write; the chart, the look and the formulas survive.
        patch = {"notes": {"last_health_check": "2027-01-14"},
                 TAB_CAL: [{"What": "Trade mark renewal", "Entity": "Holding A", "From": "ip-legal",
                            "Date": "2027-03-25"},
                           {"What": "File the annual return", "Entity": "Operating B", "From": "corporate-legal",
                            "Date": "2027-12-20", "Lead (days)": 30, "Owner": "CFO", "Kind": "filing",
                            "Status": "open"},
                           {"What": "Renewal of the supplier agreement", "Entity": "Operating B",
                            "From": "contract-ops", "Kind": "notice deadline", "Date": "2027-02-01",
                            "Lead (days)": 30, "Owner": "COO", "Action": "Renew or give notice",
                            "Status": "open"}],
                 TAB_RES: [{"Decision": "Adopt the travel policy", "Entity": "Holding A", "Date": "2027-01-08",
                            "Due": "2027-01-12"}],
                 TAB_INS: [{"Policy": "Key person", "Entity": "Holding A", "Insurer": "Insurer C",
                            "To": "2027-12-31", "Status": "in force"}],
                 TAB_RST: [{"Step": "Put the tax questions to the adviser", "Phase": 1, "Status": "done",
                            "Done on": "2027-01-14"}],
                 TAB_BOOKS: [{"Book": "Share register", "Entity": "Operating B", "Status": "kept",
                              "Reconciled": "2027-01-14"}],
                 # The recharge is written down and the leaver cases read: the third award is in order.
                 TAB_IC: [{"Agreement": "Recharge of awards", "Type": "other", "Provider": "Holding A",
                           "Recipient": "Operating B", "Price": "cost of each award as settled",
                           "Owner": "CFO", "Status": "draft"}],
                 TAB_AWARDS: [{"Award": "Award 3", "Recharge": "Recharge of awards", "Leavers": "all stated"}],
                 TAB_PLANS: [{"Plan": "Cash plan 2", "Instrument": "cash plan", "Purpose": "reward a result",
                              "Entity": "Operating B", "Owner": "CFO", "Status": "draft"}]}
        upd = os.path.join(work, "updated.xlsx")
        book = make(upd, data=json.loads(json.dumps(SAMPLE)), date=date, as_of=AS_OF, force=True)
        before = hashlib.sha256(open(upd, "rb").read()).hexdigest()
        plan = update(upd, json.loads(json.dumps(patch)))
        ck.same(len(plan), 14, "update plan: five new rows and nine changed cells")
        ck.ok(before == hashlib.sha256(open(upd, "rb").read()).hexdigest(), "a plan without --write wrote")
        update(upd, json.loads(json.dumps(patch)), write=True, date=date)
        ck.same(update(upd, json.loads(json.dumps(patch))), [], "a second update finds nothing to change")
        after = merged(SAMPLE, patch)
        book["note_values"], book["rows"] = resolve_data(json.loads(json.dumps(after)))
        check_structure(upd, book, ck, "updated")
        ck.same(dump(upd).get(TAB_CAL), after[TAB_CAL], "dump after update, Calendar")
        if with_recalc:
            got = check_values(upd, book, ck, "updated", work, AS_OF)
            report += [f"updated: {got['state']}", f"updated: {got['restructuring']}",
                       f"updated: {got['incentives']}"]
        fixed = incentives(book["rows"], AS_OF)
        ck.same((fixed["awards"][2]["check"], fixed["awards"][2]["timing"], fixed["plans"][-1]["timing"]),
                (IN_ORDER, "vests soon", "draft"), "after the update: the third award, the new plan")
        try:
            update(a, {TAB_CAL: [{"What": "x", "Timing": "late"}]})
            ck.ok(False, "update accepted a formula column")
        except RegisterError:
            ck.ok(True, "")
        # A register built before Books, Restructuring and the incentive tabs existed: other skills can
        # still write their dates; a row for a tab it lacks asks for the carry over.
        old = os.path.join(work, "older.xlsx")
        make(old, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        wb_old = load_workbook(old)
        for tab in ADDED_TABS:
            del wb_old[tab]
        wb_old.save(old)
        plan = update(old, {TAB_CAL: [{"What": "Domain renewal", "Entity": "Holding A", "From": "ip-legal",
                                       "Kind": "renewal", "Date": "2027-05-01", "Status": "open"}]})
        ck.same(len(plan), 1, "an older register takes a Calendar row")
        for lacking in ({TAB_RST: [{"Step": "x", "Phase": 1}]}, {TAB_AWARDS: [{"Award": "x"}]}):
            try:
                update(old, lacking)
                ck.ok(False, "an older register accepted a row for a tab it lacks")
            except RegisterError:
                ck.ok(True, "")
        ck.ok(TAB_ENT in dump(old) and TAB_RST not in dump(old), "dump of an older register")
        shape = template()
        ck.same([k for k in shape if k != "notes"], list(DATA_TABS), "template lists every register tab")
        for tab in DATA_TABS:
            ck.same(list(shape[tab][0]), typed_headers(tab), f"template of {tab}")
        for bad in ({"Nope": []}, {TAB_CAL: [{"What": "x", "Kind": "party"}]},
                    {TAB_CAL: [{"What": "x", "Date": "15.01.2027"}]}, {TAB_CAL: [{"Kind": "gap"}]},
                    {TAB_CAL: [{"What": "x", "Timing": "late"}]}, {TAB_ENT: [{"Entity": "x", "% held": 60}]},
                    {TAB_INS: [{"Policy": "x", "URL": "example.com"}]}, {"notes": {"owner": "x"}},
                    {TAB_RES: [{"Decision": "a \u2014 b"}]}, {TAB_RST: [{"Step": "x", "Kind": "swap"}]},
                    {TAB_RST: [{"Step": "x", "Phase": 1.5}]}, {TAB_BOOKS: [{"Book": "x", "Status": "lost"}]},
                    {TAB_PLANS: [{"Plan": "x", "Instrument": "warrants"}]}, {TAB_PLANS: [{"Purpose": "retain"}]},
                    {TAB_AWARDS: [{"Award": "x", "Cliff %": 25}]}, {TAB_AWARDS: [{"Award": "x", "Units": "ten"}]},
                    {TAB_AWARDS: [{"Award": "x", "Instrument": "cash plan"}]},
                    {TAB_AWARDS: [{"Award": "x", "Commitment": 1}]}):
            try:
                resolve_data(bad)
                ck.ok(False, f"bad data accepted: {bad}")
            except RegisterError:
                ck.ok(True, "")
        source = open(os.path.abspath(__file__), encoding="utf8").read()
        ck.ok(chr(0x2014) not in source and chr(0x2013) not in source, "a dash in the script")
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
        prog=NAME,
        description="Build the corporate register workbook: Company at a glance, Entities, Books, "
                    "Resolutions, Authority, Intercompany, Restructuring, Tax map, Insurance, Incentive "
                    "plans, Awards, Calendar, Notes. Facts are typed on the register tabs; every Timing, "
                    "every Check and the whole opening tab are formulas.",
        epilog="A register that exists is edited in place. To rebuild one, --dump it and pass the JSON "
               "back with --data and --force.")
    p.add_argument("--out", metavar="PATH.xlsx", help="the workbook to write")
    p.add_argument("--company", help="name of the company or group shown on the opening tab")
    p.add_argument("--data", metavar="FILE.json", help="rows per tab and notes; see --template")
    p.add_argument("--date", metavar="YYYY-MM-DD", help="build date written in Notes (default today)")
    p.add_argument("--as-of", metavar="YYYY-MM-DD",
                   help="fix the date every Timing reads, to test; by default the workbook reads TODAY()")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--update", metavar="REGISTER.xlsx",
                   help="write the rows of --data into this existing register, in place: prints the plan, "
                        "writes only with --write")
    p.add_argument("--write", action="store_true", help="with --update: write the plan")
    p.add_argument("--template", action="store_true", help="print the JSON of rows to fill")
    p.add_argument("--dump", metavar="REGISTER.xlsx", help="print the typed rows of a register as JSON")
    p.add_argument("--docx-tables", metavar="FILE.docx", help="print the tables of a document as JSON")
    p.add_argument("--selftest", action="store_true", help="build in a temporary folder and check the structure")
    p.add_argument("--recalc", action="store_true",
                   help="with --selftest: also recalculate with LibreOffice and check the values")
    p.add_argument("--keep", metavar="DIR", help="with --selftest: keep the built files in DIR")
    p.add_argument("--version", action="version", version=f"{NAME} {VERSION}")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.selftest:
            return selftest(with_recalc=args.recalc, keep=args.keep)
        for flag, fn in ((args.template, template), (args.dump, dump), (args.docx_tables, docx_tables)):
            if flag:
                json.dump(fn() if flag is True else fn(flag), sys.stdout, indent=2, ensure_ascii=False)
                sys.stdout.write("\n")
                return 0
        if not args.out and not args.update:
            p.error("--out or --update is required")
        data = None
        if args.data:
            try:
                with open(args.data, encoding="utf8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError) as exc:
                raise RegisterError(f"cannot read --data {args.data}: {exc}")
            if isinstance(data, dict) and data.get("_not_carried"):
                sys.stderr.write(f"{NAME}: not carried over, place by hand: "
                                 f"{json.dumps(data.pop('_not_carried'), ensure_ascii=False)}\n")
        if args.update:
            if data is None:
                raise RegisterError("--update needs --data")
            plan = update(args.update, data, write=args.write,
                          date=_date(args.date, "--date") if args.date else None)
            for line in plan_lines(plan):
                print(line)
            print(f"{len(plan)} changes for {args.update}: "
                  + ("written" if args.write and plan else "nothing to write" if not plan
                     else "nothing written, add --write after the go"))
            lacks = [t for t in ADDED_TABS if t not in load_workbook(args.update, read_only=True).sheetnames]
            if lacks:
                print(f"note: {args.update} was built by an older version and has no tab {', '.join(lacks)}. "
                      "Carry it over to get them: --dump, then --out with --data and --force.")
            return 0
        book = make(args.out, company=args.company, data=data,
                    date=_date(args.date, "--date") if args.date else None,
                    as_of=_date(args.as_of, "--as-of") if args.as_of else None, force=args.force)
        counts = ", ".join(f"{tab} {len(book['rows'][tab])}" for tab in DATA_TABS)
        print(f"wrote {args.out}: {book['note_values']['company']}; rows: {counts}")
        return 0
    except RegisterError as exc:
        sys.stderr.write(f"{NAME}: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
