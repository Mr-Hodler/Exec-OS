#!/usr/bin/env python3
"""Build the deal file of one transaction: deal-file-<name>.xlsx.

    python3 build_deal_file.py --out deal-file-project-a.xlsx --name "Project A" --side "Sell side"
    python3 build_deal_file.py --out deal-file-project-a.xlsx --data rows.json --stage diligence --currency EUR
    python3 build_deal_file.py --template            # the JSON of tabs and columns to fill, on stdout
    python3 build_deal_file.py --selftest            # structure checks, no office suite needed
    python3 build_deal_file.py --selftest --recalc   # plus a LibreOffice recalculation, where installed

Tabs, in this order: Deal at a glance, Price, Findings, Terms, Conditions, Closing, After closing, Notes.

Each tab after the first is one table: header in row 1, one row per thing. The opening tab is a one-page
dashboard and holds formulas only: the state and the stage, the price from enterprise value to equity
value in three cases and how it is paid, the open findings by severity and effect, the terms by class,
the conditions outstanding, the next dates and who decides what. Nothing is typed on it.

Price: every amount is typed as a positive number and its Group decides whether it adds or subtracts.
Equity value = enterprise value + cash - debt - debt-like items + (working capital - its target).
Not allocated = equity value - what is listed as paid (at closing, escrow or holdback, earn-out, vendor
loan, rollover): zero when the price is fully described. No amount is ever written by the script: with
no --data the Price tab holds the lines to fill, empty.

--data is a JSON object of tab name to a list of rows, each row an object of column header to value
(see --template). Dates are "YYYY-MM-DD". Computed columns (Days left, Timing, Reading, Link, Order,
Approval no.) are never given. A raw address goes in the URL column and shows as a link on a word.

One file is one transaction. --out builds a new file and refuses to overwrite one unless --force. An
existing deal file is updated in place, because people have typed in it:

    python3 build_deal_file.py --update deal-file-project-a.xlsx --data rows.json           # prints the plan
    python3 build_deal_file.py --update deal-file-project-a.xlsx --data rows.json --write   # after the go

A row given is matched to an existing one by its key (Line; Finding; Term and Document; Condition; Item).
A match changes only the columns given, a column given as "" is emptied, anything else takes the first
empty row. Nothing else in the file is touched: the settings on Notes (stage, structure, mechanism) are
changed by hand.

"As of" on Notes is TODAY() unless --as-of fixes it (a dated copy). Standard library plus openpyxl. The
same arguments and the same --date give the same file, byte for byte. Formulas use functions that Excel,
Google Sheets and LibreOffice all have.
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
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.series import DataPoint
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
    sys.stderr.write("This script needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.0.0"
SCRIPT = "build_deal_file.py"

# ==================================================================================================
# Engine: tables, look, opening tab blocks, save, checks. The same code in every register builder.
# ==================================================================================================

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND, C_INPUT, C_LINK = "000000", "E3E8EF", "F7F9FB", "FFF2CC", "1155CC"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
INK, GREYS = "1F2933", ("D5DBE1", "B4BEC9", "93A1AF", "52606D")
FMT_DATE, FMT_INT, FMT_AMOUNT = "yyyy-mm-dd", "0", "#,##0"
TAB_NOTES = "Notes"
TIMING = {"overdue": "red", "due soon": "amber"}
READING = {"in order": "green", "watch": "amber", "act": "red"}
FORBIDDEN_FUNCTIONS = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY",
                       "LAMBDA", "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY", "INDIRECT",
                       "OFFSET")
ERRORS = ("#REF!", "#NAME?", "#DIV/0!", "#VALUE!", "#N/A", "#NUM!", "#NULL!", "Err:")
COMPUTED = ("formula", "link")


class BuildError(Exception):
    """A problem with the arguments or the data file, reported without a traceback."""


def col(header, width, kind="text", choices=None, chips=None, formula=None, source=None, label=None,
        fmt=None):
    """One column of a table.

    kind: text, date, number, int, choice (with `choices`), url, link (shows `label` as a link to the
    address typed in the column `source`), formula (`formula(table, row)` returns the cell formula).
    chips: word to tone (green, amber, red).
    """
    return dict(header=header, width=width, kind=kind, choices=choices or (), chips=chips or {},
                formula=formula, source=source, label=label, fmt=fmt)


class Table:
    def __init__(self, tab, limit, purpose, cols, preset=None, keys=None):
        self.tab, self.limit, self.purpose, self.cols = tab, limit, purpose, cols
        self.last = limit + 1
        self.preset = preset or []
        self.index = {c["header"]: i + 1 for i, c in enumerate(cols)}
        self.keys = keys or (cols[0]["header"],)      # what makes a row the same row on an update

    def letter(self, header):
        return L(self.index[header])

    def rng(self, header, upto=None):
        """The column as an absolute range with the sheet name; `upto` gives a range growing to that row."""
        c = self.letter(header)
        if upto is not None:
            return f"${c}$2:${c}{upto}"
        return f"{q(self.tab)}!${c}$2:${c}${self.last}"

    def own(self, header):
        """The column as an absolute range inside its own sheet."""
        c = self.letter(header)
        return f"${c}$2:${c}${self.last}"

    def at(self, header, row):
        return f"${self.letter(header)}{row}"


def q(sheet):
    """A sheet name as it is written in a formula."""
    return f"'{sheet}'" if " " in sheet else sheet


def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, col_no, value=None, *, bold=False, fill=None, fmt=None, wrap=True, link=False,
        text=False, right=False):
    """Write one cell in the house look. `text=True` forces a string, so a leading = is never a formula."""
    right = right or fmt is not None
    c = ws.cell(row=row, column=col_no)
    if value is not None:
        c.value = value
        if text and isinstance(value, str):
            c.data_type = "s"
    c.font = Font(name=FONT_NAME, size=FONT_SIZE, bold=bold, color=C_LINK if link else C_TEXT,
                  underline="single" if link else None)
    if fill:
        c.fill = _fill(fill)
    c.alignment = Alignment(vertical="top", wrap_text=wrap, horizontal="right" if right else None,
                            indent=1 if right else 0)
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, col_no, labels, wrap=True, right=()):
    for i, label in enumerate(labels):
        put(ws, row, col_no + i, label, bold=True, fill=C_HEADER, wrap=wrap, right=i in right)


def chip_equal(ws, rng, word, tone):
    bg, fg = CHIPS[tone]
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{word}"'],
                                                  fill=_fill(bg), font=Font(color=fg)))


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


# ---- formulas shared by the tables ---------------------------------------------------------------

def days_left(date_header, closed=()):
    """Days from `As of` to the date; blank with no date, on an unused row, or on a closed status."""
    def formula(t, r):
        tests = [f'{t.at(t.cols[0]["header"], r)}=""', f'{t.at(date_header, r)}=""']
        tests += [f'{t.at(h, r)}="{w}"' for h, w in closed]
        return f'=IF(OR({",".join(tests)}),"",{t.at(date_header, r)}-AsOf)'
    return formula


def timing(days_header):
    def formula(t, r):
        d = t.at(days_header, r)
        return f'=IF({d}="","",IF({d}<0,"overdue",IF({d}<=Window,"due soon","later")))'
    return formula


def order_by_days(days_header, open_tests=None):
    """1, 2, 3 by date, soonest first. With `open_tests`, open rows without a date follow the dated ones.

    open_tests: list of (header, criterion) that a row must pass to be open, written as COUNTIFS criteria,
    for example ("Status", "<>done"). The first column not blank is always required.
    """
    def formula(t, r):
        d, own = t.at(days_header, r), t.own(days_header)
        dated = f"COUNTIF({own},\"<\"&{d})+COUNTIF({t.rng(days_header, r)},{d})"
        if open_tests is None:
            return f'=IF({d}="","",{dated})'
        first = t.cols[0]["header"]
        closed = [f'{t.at(first, r)}=""']
        running = [f'{t.rng(first, r)},"<>"', f'{t.rng(days_header, r)},""']
        for h, crit in open_tests:
            closed.append(f'{t.at(h, r)}="{crit[2:]}"')
            running.append(f'{t.rng(h, r)},"{crit}"')
        undated = f"COUNT({own})+COUNTIFS({','.join(running)})"
        return f'=IF(OR({",".join(closed)}),"",IF({d}="",{undated},{dated}))'
    return formula


def running_count(tests):
    """1, 2, 3 down the rows that pass every (header, word) test."""
    def formula(t, r):
        here = ",".join(f'{t.at(h, r)}="{w}"' for h, w in tests)
        upto = ",".join(f'{t.rng(h, r)},"{w}"' for h, w in tests)
        return f'=IF(AND({here}),COUNTIFS({upto}),"")'
    return formula


# ---- a table tab ---------------------------------------------------------------------------------

def _parse_date(value, where):
    if isinstance(value, dt.date):
        return value
    try:
        return dt.datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise BuildError(f"{where}: {value!r} is not a date written YYYY-MM-DD")


def clean_rows(t, rows, room=0):
    """Check the rows given for one tab and return them as lists of cell values, one per column.

    `room=None` skips the row count: on an update the free rows are counted in the file itself.
    """
    if not isinstance(rows, list):
        raise BuildError(f"{t.tab}: the rows are a list")
    if room is not None and len(rows) > t.limit:
        raise BuildError(f"{t.tab}: {len(rows)} rows, the tab counts {t.limit}")
    out = []
    for n, row in enumerate(rows, 2):
        if not isinstance(row, dict):
            raise BuildError(f"{t.tab} row {n}: a row is an object of column to value")
        for key in row:
            if key not in t.index:
                raise BuildError(f"{t.tab} row {n}: no column named {key!r}")
        first = t.cols[0]["header"]
        if not str(row.get(first, "") or "").strip():
            raise BuildError(f"{t.tab} row {n}: {first!r} cannot be empty")
        values = []
        for c in t.cols:
            v, where = row.get(c["header"]), f"{t.tab} row {n}, {c['header']}"
            if c["kind"] in COMPUTED:
                if v is not None:
                    raise BuildError(f"{where}: the column is computed, give no value")
                values.append(None)
                continue
            if v is None or v == "":
                values.append(None)
            elif c["kind"] == "date":
                values.append(_parse_date(v, where))
            elif c["kind"] in ("number", "int"):
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise BuildError(f"{where}: {v!r} is not a number")
                values.append(v)
            elif c["kind"] == "choice":
                if v not in c["choices"]:
                    raise BuildError(f"{where}: {v!r} is not one of {', '.join(c['choices'])}")
                values.append(v)
            elif c["kind"] == "url":
                if not re.match(r"^https?://[^\s\"]+$", str(v)):
                    raise BuildError(f"{where}: {v!r} is not an http or https address")
                values.append(str(v))
            else:
                values.append(str(v))
        out.append(values)
    return out


def write_table(ws, t, rows):
    header(ws, 1, 1, [c["header"] for c in t.cols],
           right=[i for i, c in enumerate(t.cols) if c["kind"] in ("number", "int") or c["fmt"]])
    for r in range(2, t.last + 1):
        values = rows[r - 2] if r - 2 < len(rows) else [None] * len(t.cols)
        for i, c in enumerate(t.cols, 1):
            kind = c["kind"]
            if kind == "formula":
                put(ws, r, i, c["formula"](t, r), fmt=c["fmt"])
            elif kind == "link":
                src = t.at(c["source"], r)
                put(ws, r, i, f'=IF({src}="","",HYPERLINK({src},"{c["label"]}"))', link=True, wrap=False)
            elif kind == "date":
                put(ws, r, i, values[i - 1], fmt=FMT_DATE)
            elif kind == "number":
                put(ws, r, i, values[i - 1], fmt=c["fmt"] or FMT_AMOUNT)
            elif kind == "int":
                put(ws, r, i, values[i - 1], fmt=FMT_INT)
            else:
                put(ws, r, i, values[i - 1], text=True, wrap=kind != "url")
    for i, c in enumerate(t.cols, 1):
        letter = L(i)
        ws.column_dimensions[letter].width = c["width"]
        rng = f"{letter}2:{letter}{t.last}"
        if c["kind"] == "choice":
            joined = ",".join(c["choices"])
            dv = DataValidation(type="list", formula1=f'"{joined}"', allow_blank=True)
            dv.error, dv.errorTitle = "Pick one of the words in the list.", c["header"]
            ws.add_data_validation(dv)
            dv.add(rng)
        elif c["kind"] == "date":
            dv = DataValidation(type="date", operator="greaterThan", formula1="1", allow_blank=True)
            dv.error, dv.errorTitle = "Type a date.", c["header"]
            ws.add_data_validation(dv)
            dv.add(rng)
        for word, tone in c["chips"].items():
            chip_equal(ws, rng, word, tone)
    last_col = L(len(t.cols))
    ws.conditional_formatting.add(
        f"A2:{last_col}{t.last}",
        FormulaRule(formula=['AND($A2<>"",MOD(ROW(),2)=1)'], fill=_fill(C_BAND)))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{last_col}{t.last}"
    page(ws)


# ---- opening tab blocks --------------------------------------------------------------------------

def block_title(ws, row, col_no, text):
    put(ws, row, col_no, text, bold=True, wrap=False)


def matrix(ws, top, left, title, corner, row_labels, col_labels, cell, total_row=True, total_col=True,
           fmt=FMT_INT):
    """A count table: `cell(row_label, col_label)` gives the formula without its equals sign.

    Returns {(row_label, col_label): address}; totals under the label "Total".
    """
    block_title(ws, top, left, title)
    heads = [corner] + list(col_labels) + (["Total"] if total_col else [])
    header(ws, top + 1, left, heads, wrap=False, right=range(1, len(heads)))
    where = {}
    first, n = top + 2, len(col_labels)
    for i, rl in enumerate(row_labels):
        r = first + i
        put(ws, r, left, rl, wrap=False)
        for j, cl in enumerate(col_labels):
            put(ws, r, left + 1 + j, "=" + cell(rl, cl), fmt=fmt, wrap=False)
            where[(rl, cl)] = f"{L(left + 1 + j)}{r}"
        if total_col:
            put(ws, r, left + 1 + n, f"=SUM({L(left + 1)}{r}:{L(left + n)}{r})", fmt=fmt, wrap=False)
            where[(rl, "Total")] = f"{L(left + 1 + n)}{r}"
    end = first + len(row_labels) - 1
    if total_row:
        end += 1
        put(ws, end, left, "Total", bold=True, wrap=False)
        for j in range(n + (1 if total_col else 0)):
            c = L(left + 1 + j)
            put(ws, end, left + 1 + j, f"=SUM({c}{first}:{c}{end - 1})", bold=True, fmt=fmt, wrap=False)
            where[("Total", (list(col_labels) + ["Total"])[j])] = f"{c}{end}"
    return where, end


def pick(t, field, order, k, empty='""'):
    idx = f"INDEX({t.rng(field)},MATCH({k},{t.rng(order)},0))"
    return f'=IFERROR(IF({idx}="","",{idx}),{empty})'


def toplist(ws, top, left, title, t, order, fields, k, none_text, chips=None):
    """The first `k` rows of a table by its `order` column. fields: (label, column header, format)."""
    block_title(ws, top, left, title)
    header(ws, top + 1, left, [f[0] for f in fields], wrap=False,
           right=[i for i, f in enumerate(fields) if f[2]])
    where = []
    for n in range(1, k + 1):
        r = top + 1 + n
        for j, (_, head, fmt) in enumerate(fields):
            empty = f'"{none_text}"' if (n == 1 and j == 0) else '""'
            put(ws, r, left + j, pick(t, head, order, n, empty), fmt=fmt, wrap=False, right=bool(fmt))
        where.append(r)
    for j, (_, head, _fmt) in enumerate(fields):
        for word, tone in (chips or {}).get(head, {}).items():
            chip_equal(ws, f"{L(left + j)}{top + 2}:{L(left + j)}{top + 1 + k}", word, tone)
    return where, top + 1 + k


def needs(ws, top, left, title, lines):
    """Counts with a reading. lines: (label, formula without equals, word shown when not zero)."""
    block_title(ws, top, left, title)
    header(ws, top + 1, left, ["What", "Count", "Reading"], wrap=False, right=(1,))
    where = {}
    for i, (label, formula, word) in enumerate(lines):
        r = top + 2 + i
        put(ws, r, left, label, wrap=False)
        put(ws, r, left + 1, "=" + formula, fmt=FMT_INT, wrap=False)
        put(ws, r, left + 2, f'=IF({L(left + 1)}{r}=0,"in order","{word}")', wrap=False)
        where[label] = f"{L(left + 1)}{r}"
    end = top + 1 + len(lines)
    for word, tone in READING.items():
        chip_equal(ws, f"{L(left + 2)}{top + 2}:{L(left + 2)}{end}", word, tone)
    return where, end


def chart_text(size=900, bold=False):
    return CharacterProperties(latin=DrawingFont(typeface=FONT_NAME), sz=size, b=bold, solidFill=C_TEXT)


def bar_chart(ws, title, cats, data, corner, far, series_colours=None, point_colours=None,
              stacked=False, legend=True, horizontal=False):
    """A native bar chart between two cells. `corner` and `far` are (column, row), 1 based, inclusive.

    `horizontal` lays the bars on their side, first category on top: the shape for long labels.
    """
    chart = BarChart()
    chart.type = "bar" if horizontal else "col"
    if horizontal:
        chart.x_axis.scaling.orientation = "maxMin"
        chart.x_axis.tickLblPos = "low"
        chart.y_axis.crosses = "max"
    if stacked:
        chart.grouping, chart.overlap = "stacked", 100
    chart.gapWidth = 60
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.anchor = TwoCellAnchor(editAs="twoCell")
    chart.anchor._from = AnchorMarker(col=corner[0] - 1, row=corner[1] - 1)
    chart.anchor.to = AnchorMarker(col=far[0], row=far[1])
    run = RegularTextRun(rPr=chart_text(1000, True), t=title)
    chart.title = Title(tx=Text(rich=RichText(p=[Paragraph(
        pPr=ParagraphProperties(defRPr=chart_text(1000, True)), r=[run])])), overlay=False)
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False
        axis.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                          endParaRPr=chart_text())])
    chart.y_axis.number_format = "#,##0"
    chart.y_axis.majorGridlines = None
    if legend:
        chart.legend.position = "b"
        chart.legend.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                                  endParaRPr=chart_text())])
    else:
        chart.legend = None
    for i, series in enumerate(chart.series):
        colour = (series_colours or [GREYS[2]])[i % len(series_colours or [GREYS[2]])]
        series.graphicalProperties.solidFill = colour
        series.graphicalProperties.line.solidFill = colour
        for idx, pc in enumerate(point_colours or []):
            point = DataPoint(idx=idx)
            point.graphicalProperties.solidFill = pc
            point.graphicalProperties.line.solidFill = pc
            series.dPt.append(point)
    ws.add_chart(chart)


def finish_dashboard(ws, column_widths, last_row):
    for i, w in enumerate(column_widths, 1):
        ws.column_dimensions[L(i)].width = w
    for r in range(1, last_row + 1):
        ws.row_dimensions[r].height = 15
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 85          # three blocks side by side fit a laptop screen
    ws.print_options.gridLines = False
    page(ws, one_page=True)


# ---- Notes ---------------------------------------------------------------------------------------

def write_notes(ws, wb, settings, tables, extra, cfg):
    """One table: Section, Item, Value or meaning. `settings` rows become named cells, typed in yellow.

    settings: (name, item, value, meaning, choices or None, format or None)
    """
    header(ws, 1, 1, ["Section", "Item", "Value or meaning"])
    r = 2
    for name, item, value, _meaning, choices, fmt in settings:
        put(ws, r, 1, "Settings")
        put(ws, r, 2, item)
        formula = isinstance(value, str) and value.startswith("=")
        put(ws, r, 3, value, fill=C_INPUT, fmt=fmt, text=not formula)
        ws.cell(row=r, column=3).alignment = Alignment(vertical="top", horizontal="left", wrap_text=True)
        wb.defined_names[name] = DefinedName(name, attr_text=f"{TAB_NOTES}!$C${r}")
        if choices:
            dv = DataValidation(type="list", formula1='"{}"'.format(",".join(choices)), allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"C{r}")
        r += 1
    lines = [("Settings", item, meaning) for _n, item, _v, meaning, _c, _f in settings if meaning]
    lines = [("Settings: " + i, m) for _s, i, m in lines]
    rows = [("How to read", a, b) for a, b in lines]
    rows += [("Tabs", t.tab, t.purpose) for t in tables]
    for t in tables:
        for c in t.cols:
            if c["kind"] == "choice":
                rows.append(("Words", f"{t.tab}: {c['header']}", " · ".join(c["choices"])))
    rows += extra
    rows += [("Colours", "Green, amber, red", "Status and timing words only: green is in order or done, "
              "amber is to watch or under way, red is late, missing or blocked."),
             ("Colours", "Light yellow", "A setting typed by hand on this tab."),
             ("Colours", "Blue, underlined", "A link. The raw address sits in the URL column at the end."),
             ("Version", "Built by", f"{SCRIPT} {VERSION}"),
             ("Version", "Built on", cfg["date"].isoformat())]
    for section, item, meaning in rows:
        put(ws, r, 1, section)
        put(ws, r, 2, item)
        put(ws, r, 3, meaning, text=True)
        r += 1
    for letter, w in zip("ABC", (14, 34, 110)):
        ws.column_dimensions[letter].width = w
    ws.conditional_formatting.add(f"A{2 + len(settings)}:C{r - 1}",
                                  FormulaRule(formula=["MOD(ROW(),2)=1"], fill=_fill(C_BAND)))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:C{r - 1}"
    page(ws)


# ---- save ----------------------------------------------------------------------------------------

def new_workbook(names):
    wb = Workbook()
    wb._fonts[0] = Font(name=FONT_NAME, size=FONT_SIZE, family=2, color=C_TEXT)  # the default cell font
    sheets = {}
    for i, name in enumerate(names):
        sheets[name] = wb.active if i == 0 else wb.create_sheet()
        sheets[name].title = name
    return wb, sheets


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


def check_out(out, force):
    if not out.lower().endswith(".xlsx"):
        raise BuildError("--out must end in .xlsx")
    if os.path.exists(out) and not force:
        raise BuildError(f"{out} already exists. An existing workbook is updated in place; pass --force "
                         "only to replace it, and what was typed in it is lost.")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)


def parse_day(text, what):
    try:
        return dt.datetime.strptime(text, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise BuildError(f"{what} is a date written YYYY-MM-DD, got {text!r}")


def template(tables):
    out = {}
    for t in tables:
        row = {}
        for c in t.cols:
            if c["kind"] in COMPUTED:
                continue
            row[c["header"]] = {"choice": " | ".join(c["choices"]), "date": "YYYY-MM-DD", "number": 0,
                                "int": 0, "url": "https://"}.get(c["kind"], "")
        out[t.tab] = [row]
    return out


# ---- update in place -----------------------------------------------------------------------------

def _plain(value):
    if isinstance(value, dt.datetime):
        return value.date()
    return "" if value is None else value


def update(path, tables, data, write=False, date=None):
    """Write rows into an existing workbook, in place. Returns the plan; saves only when `write`.

    A row given is matched to an existing one by the key columns of its tab; with no match it takes the
    first empty row. Only the columns given are written; a column given as "" is emptied.
    """
    if not os.path.exists(path):
        raise BuildError(f"{path} does not exist: build it first with --out")
    if not isinstance(data, dict):
        raise BuildError("--data is an object of tab name to rows")
    T = {t.tab: t for t in tables}
    for key in data:
        if key not in T:
            raise BuildError(f"--data: no tab named {key!r}; tabs are {', '.join(T)}")
    try:
        wb = load_workbook(path)
    except Exception as exc:
        raise BuildError(f"cannot read {path}: {exc}")
    missing = [t.tab for t in tables if t.tab not in wb.sheetnames]
    if missing:
        raise BuildError(f"{path} was not built by {SCRIPT}: no tab {missing[0]}")
    plan = []
    for t in tables:
        given = data.get(t.tab) or []
        cleaned = clean_rows(t, given, room=None)
        if not given:
            continue
        ws, heads = wb[t.tab], [c["header"] for c in t.cols]
        if [c.value for c in ws[1]][:len(heads)] != heads:
            raise BuildError(f"{t.tab}: the header row was changed, the rows cannot be placed")
        index, free = {}, []
        for r in range(2, t.last + 1):
            if ws.cell(row=r, column=1).value in (None, ""):
                free.append(r)
                continue
            index.setdefault(tuple(_plain(ws.cell(row=r, column=t.index[k]).value) for k in t.keys), r)
        for row, values in zip(given, cleaned):
            key = tuple(_plain(values[t.index[k] - 1]) for k in t.keys)
            label = ", ".join(str(k) for k in key if k != "")
            new = key not in index
            if new:
                if not free:
                    raise BuildError(f"{t.tab}: no empty row left, the tab counts {t.limit}")
                index[key] = free.pop(0)
                plan.append((t.tab, label, "new row", None, None))
            for head in row:
                value = values[t.index[head] - 1]
                cell = ws.cell(row=index[key], column=t.index[head])
                old = _plain(cell.value)
                if old == _plain(value):
                    continue
                if not new:
                    plan.append((t.tab, label, head, old, _plain(value)))
                cell.value = value
                if isinstance(value, str):
                    cell.data_type = "s"
    if write and plan:
        wb.active = 0
        save(wb, path, dt.datetime.combine(date or dt.date.today(), dt.time(0, 0)))
    return plan


def plan_lines(plan):
    out = []
    for tab, label, what, old, value in plan:
        if what == "new row":
            out.append(f"{tab}: new row: {label}")
        else:
            out.append(f"{tab}: {label}: {what} from {old if old != '' else 'empty'} "
                       f"to {value if value != '' else 'empty'}")
    return out


def merged(tables, data, patch):
    """The rows after an update, for the reference figures of the self-test."""
    out = json.loads(json.dumps(data))
    for t in tables:
        rows = out.setdefault(t.tab, [])
        for row in patch.get(t.tab, []):
            key = tuple(row.get(k, "") or "" for k in t.keys)
            hit = [r for r in rows if tuple(r.get(k, "") or "" for k in t.keys) == key]
            if hit:
                hit[0].update(row)
            else:
                rows.append(dict(row))
    return out


def run_update(path, tables, data, write, date):
    plan = update(path, tables, data, write=write, date=date)
    for line in plan_lines(plan):
        print(line)
    if not plan:
        print(f"{path}: nothing to change")
    elif write:
        print(f"{path}: {len(plan)} changes written. Recalculate and look at the opening tab.")
    else:
        print(f"{path}: {len(plan)} changes planned, nothing written. Pass --write after the user's go.")
    return 0


# ---- checks --------------------------------------------------------------------------------------

class Checks:
    def __init__(self):
        self.passed, self.failed = 0, []

    def ok(self, condition, message):
        if condition:
            self.passed += 1
        else:
            self.failed.append(message)

    def same(self, got, expected, message):
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            good = isinstance(got, (int, float)) and abs(got - expected) < 1e-6
        else:
            good = got == expected
        self.ok(good, f"{message}: workbook {got!r}, expected {expected!r}")


def _rgb(colour):
    return (colour.rgb or "")[-6:] if colour is not None and isinstance(colour.rgb, str) else ""


def check_structure(path, tabs, tables, dash, ck, tag, charts=1):
    """What can be checked on the written file without an office suite."""
    wb = load_workbook(path)
    ck.ok(wb.sheetnames == tabs, f"{tag}: tabs are {wb.sheetnames}")
    ck.ok(wb.active.title == dash, f"{tag}: opens on {wb.active.title}")
    ck.ok(wb[dash].sheet_view.showGridLines is False, f"{tag}: gridlines off on the opening tab")
    allowed = {"", "000000", "FFFFFF", C_HEADER, C_INPUT}
    names = set(wb.defined_names.keys()) if hasattr(wb.defined_names, "keys") else set()
    functions = set()
    for ws in wb.worksheets:
        ck.ok(not ws.merged_cells.ranges, f"{tag}/{ws.title}: no merged cells")
        for row in ws.iter_rows():
            for c in row:
                where = f"{tag}/{ws.title}!{c.coordinate}"
                fill = _rgb(c.fill.fgColor) if c.fill is not None and c.fill.fill_type == "solid" else ""
                ck.ok(fill in allowed, f"{where}: fill {fill} is outside the house look")
                if c.value is None:
                    continue
                ck.ok(c.font.name == FONT_NAME and c.font.sz == FONT_SIZE, f"{where}: font is not Arial 10")
                colour = _rgb(c.font.color) if c.font.color is not None else ""
                is_link = isinstance(c.value, str) and c.data_type == "f" and "HYPERLINK(" in c.value
                ck.ok(colour == (C_LINK if is_link else C_TEXT) or (not is_link and colour == ""),
                      f"{where}: text colour {colour}")
                if c.data_type == "f":
                    body = re.sub(r'"[^"]*"', '""', c.value)
                    functions.update(re.findall(r"([A-Z][A-Z0-9.]*)\(", body))
                    for sheet in re.findall(r"'([^']+)'!", body) + re.findall(r"(?<![A-Za-z'])([A-Za-z]+)!", body):
                        ck.ok(sheet in wb.sheetnames, f"{where}: points at a sheet named {sheet}")
                elif ws.title == dash:
                    ck.ok(isinstance(c.value, str), f"{where}: a typed number on the opening tab")
    bad = functions & set(FORBIDDEN_FUNCTIONS)
    ck.ok(not bad, f"{tag}: functions not in all three suites: {sorted(bad)}")
    for t in tables:
        ws = wb[t.tab]
        heads = [c.value for c in ws[1]]
        ck.ok(heads == [c["header"] for c in t.cols], f"{tag}/{t.tab}: header row is {heads}")
        ck.ok(all(c.font.b and _rgb(c.fill.fgColor) == C_HEADER for c in ws[1]),
              f"{tag}/{t.tab}: header bold on the header fill")
        ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref is not None, f"{tag}/{t.tab}: frozen and filtered")
        ck.ok(ws.max_row == t.last, f"{tag}/{t.tab}: {ws.max_row} rows written, {t.last} expected")
        for c in t.cols:
            if c["kind"] == "choice":
                ck.ok(len(",".join(c["choices"])) <= 250, f"{tag}/{t.tab}: list of {c['header']} too long")
                ck.ok(all("," not in w and '"' not in w for w in c["choices"]),
                      f"{tag}/{t.tab}: a word of {c['header']} holds a comma or a quote")
        ck.ok(heads[-1] == "URL" or "URL" not in heads, f"{tag}/{t.tab}: the raw address is the last column")
    notes = wb[TAB_NOTES]
    text = " ".join(str(c.value) for row in notes.iter_rows() for c in row if c.value is not None)
    for word in ("Settings", "Tabs", "Words", "Colours", "Version", VERSION):
        ck.ok(word in text, f"{tag}: Notes misses {word}")
    for name in ("AsOf", "Window", "Subject"):
        ck.ok(name in names, f"{tag}: the name {name} is defined")
    with zipfile.ZipFile(path) as z:
        found = [n for n in z.namelist() if n.startswith("xl/charts/chart")]
        ck.ok(len(found) == charts, f"{tag}: {charts} chart expected, found {len(found)}")
        styles = z.read("xl/styles.xml").decode("utf8")
        first_font = styles.split("<fonts", 1)[1].split("</font>", 1)[0]
        ck.ok('val="Arial"' in first_font, f"{tag}: default font is Arial")
        dated = [i.filename for i in z.infolist() if i.date_time != (1980, 1, 1, 0, 0, 0)]
        ck.ok(not dated, f"{tag}: archive dates are fixed")
    return wb


def find_office():
    return shutil.which("soffice") or shutil.which("libreoffice")


def recalculate(path, outdir, fmt="xlsx"):
    """Let LibreOffice open, compute and convert the file. Returns the converted path."""
    exe = find_office()
    if not exe:
        raise BuildError("LibreOffice is not installed: soffice or libreoffice is not on the path")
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
        raise BuildError(f"LibreOffice did not write {out}")
    return out


def no_errors(wb, ck, tag):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    ck.ok(not any(c.value.startswith(e) for e in ERRORS),
                          f"{tag}/{ws.title}!{c.coordinate}: {c.value}")


def report(ck, lines, mode):
    for line in lines:
        print(line)
    if ck.failed:
        print(f"SELFTEST FAILED ({mode}): {len(ck.failed)} of {ck.passed + len(ck.failed)} checks")
        for message in ck.failed[:40]:
            print("  - " + message)
        return 1
    print(f"selftest ok ({mode}): {ck.passed} checks")
    return 0


# ==================================================================================================
# The deal file
# ==================================================================================================

TAB_DASH = "Deal at a glance"
SIDES = ("Buy side", "Sell side")
STAGES = ("readiness", "approach", "price", "letter of intent", "diligence", "sale agreement", "signing",
          "closing", "after closing")
STRUCTURES = ("shares", "assets", "to decide")
PROCESSES = ("bilateral", "auction", "to decide")
MECHANISMS = ("locked box", "completion accounts", "to decide")
GROUPS = ("enterprise value", "cash", "debt", "debt-like", "working capital", "working capital target",
          "at closing", "escrow or holdback", "earn-out", "vendor loan", "rollover")
CASES = ("Low", "Base", "High")
SEVERITIES = ("high", "medium", "low")
EFFECTS = ("price", "protection", "condition", "walk away", "to decide")
FINDING_STATUS = ("open", "agreed", "closed")
CLASSES = ("GREEN", "YELLOW", "RED")
TERM_STATUS = ("open", "agreed", "conceded", "escalated")
COND_KINDS = ("regulatory", "third party consent", "corporate approval", "financing", "people", "other")
COND_STATUS = ("not started", "in progress", "met", "waived", "failed")
CLOSING_GROUPS = ("approval", "consent", "signing", "funds flow", "filing", "handover")
CLOSING_STATUS = ("to do", "ready", "done", "blocked")
AFTER_GROUPS = ("people", "contracts", "systems", "brand", "entities", "finance", "earn-out", "claims",
                "escrow", "other")
AFTER_STATUS = ("to do", "working on", "done", "blocked")
BRIDGE = ("Enterprise value", "plus cash", "less financial debt", "less debt-like items",
          "working capital against target", "Equity value")
PAID = (("paid at closing", "at closing"), ("escrow or holdback", "escrow or holdback"),
        ("earn-out, maximum", "earn-out"), ("vendor loan", "vendor loan"), ("rollover", "rollover"))
PRICE_PRESET = [
    {"Line": "Enterprise value", "Group": "enterprise value"},
    {"Line": "Cash", "Group": "cash"},
    {"Line": "Financial debt", "Group": "debt"},
    {"Line": "Debt-like items (one row each)", "Group": "debt-like"},
    {"Line": "Working capital at closing", "Group": "working capital"},
    {"Line": "Working capital target", "Group": "working capital target"},
    {"Line": "Paid at closing", "Group": "at closing"},
    {"Line": "Escrow or holdback", "Group": "escrow or holdback"},
    {"Line": "Earn-out, maximum", "Group": "earn-out"},
    {"Line": "Vendor loan", "Group": "vendor loan"},
    {"Line": "Rollover", "Group": "rollover"},
]


def earn_out_reading(t, r):
    target, actual = t.at("Target", r), t.at("Actual", r)
    return f'=IF(OR({target}="",{actual}=""),"",IF({actual}>={target},"on target","below"))'


def tables():
    price = Table("Price", 60, "From enterprise value to equity value, and how the price is paid. One row "
                  "per line, typed as a positive amount in each of the three cases, with its source.", [
        col("Line", 34),
        col("Group", 22, "choice", GROUPS),
        col("Low", 13, "number"),
        col("Base", 13, "number"),
        col("High", 13, "number"),
        col("Source", 32),
        col("Status", 12, "choice", ("confirmed", "to document", "assumed"),
            chips={"confirmed": "green", "to document": "amber", "assumed": "red"}),
        col("Note", 36),
    ], preset=PRICE_PRESET)
    findings = Table("Findings", 400, "What the diligence, or our own readiness check, found: the source, "
                     "how serious, and what it changes: the price, a protection, a condition, or the deal.", [
        col("Finding", 36),
        col("Area", 13, "choice", ("corporate", "financial", "tax", "contracts", "IP", "people", "compliance",
                                   "technology", "disputes", "assets", "commercial", "other")),
        col("Origin", 14, "choice", ("readiness", "our diligence", "their question", "adviser report",
                                      "after closing")),
        col("Source", 26),
        col("Severity", 9, "choice", SEVERITIES, chips={"high": "red", "medium": "amber"}),
        col("Effect", 12, "choice", EFFECTS),
        col("Fix or ask", 32),
        col("Amount", 13, "number"),
        col("Status", 9, "choice", FINDING_STATUS,
            chips={"open": "amber", "agreed": "green", "closed": "green"}),
        col("Owner", 14),
        col("Due", 12, "date"),
        col("Raised on", 12, "date"),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="source"),
        col("URL", 30, "url"),
    ])
    terms = Table("Terms", 200, "Each term of the letter of intent and of the sale agreement: our position, "
                  "what is offered, quoted with its clause, and the class.", [
        col("Term", 28),
        col("Group", 18, "choice", ("price", "warranties", "disclosure", "indemnities", "limits", "conditions",
                                    "conduct until closing", "restrictive covenants", "material adverse change",
                                    "insurance", "law and disputes", "exclusivity", "confidentiality", "costs",
                                    "other")),
        col("Document", 16, "choice", ("letter of intent", "sale agreement", "disclosure letter", "other")),
        col("Our position", 32),
        col("Offered", 32),
        col("Clause", 9),
        col("Class", 9, "choice", CLASSES, chips={"GREEN": "green", "YELLOW": "amber", "RED": "red"}),
        col("Why it matters", 30),
        col("Decided by", 16),
        col("Status", 10, "choice", TERM_STATUS,
            chips={"agreed": "green", "open": "amber", "conceded": "amber", "escalated": "red"}),
        col("Note", 26),
        col("Order", 7, "formula", formula=running_count([("Class", "RED"), ("Status", "open")]), fmt=FMT_INT),
    ], keys=("Term", "Document"))
    conditions = Table("Conditions", 100, "What must happen between signing and closing, who must make it "
                       "happen and by when. A regulatory condition names the official source read.", [
        col("Condition", 34),
        col("Kind", 20, "choice", COND_KINDS),
        col("Who satisfies", 11, "choice", ("us", "them", "both")),
        col("Basis", 18),
        col("Official source", 26),
        col("Read on", 12, "date"),
        col("Status", 12, "choice", COND_STATUS,
            chips={"met": "green", "waived": "green", "in progress": "amber", "not started": "amber",
                   "failed": "red"}),
        col("Due", 12, "date"),
        col("Days left", 8, "formula",
            formula=days_left("Due", (("Status", "met"), ("Status", "waived"))), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Owner", 14),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="evidence"),
        col("Order", 7, "formula", fmt=FMT_INT,
            formula=order_by_days("Days left", [("Status", "<>met"), ("Status", "<>waived")])),
        col("URL", 30, "url"),
    ])
    closing = Table("Closing", 150, "The signing and closing checklist: who approves what, the consents, the "
                    "funds flow, the filings and what is handed over.", [
        col("Item", 34),
        col("Group", 12, "choice", CLOSING_GROUPS),
        col("Who", 22),
        col("Basis", 24),
        col("Status", 9, "choice", CLOSING_STATUS, chips={"done": "green", "ready": "amber", "blocked": "red"}),
        col("Due", 12, "date"),
        col("Days left", 8, "formula", formula=days_left("Due", (("Status", "done"),)), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Owner", 14),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="evidence"),
        col("Order", 7, "formula", fmt=FMT_INT, formula=order_by_days("Days left", [("Status", "<>done")])),
        col("Approval no.", 9, "formula", fmt=FMT_INT, formula=running_count([("Group", "approval")])),
        col("URL", 30, "url"),
    ])
    after = Table("After closing", 200, "The first hundred days, and every date that survives the closing: "
                  "earn-out periods against their metric, claim deadlines, escrow releases.", [
        col("Item", 34),
        col("Group", 12, "choice", AFTER_GROUPS),
        col("Date", 12, "date"),
        col("Fixed or target", 9, "choice", ("fixed", "target")),
        col("Owner", 14),
        col("Target", 13, "number"),
        col("Actual", 13, "number"),
        col("Reading", 10, "formula", formula=earn_out_reading, chips={"on target": "green", "below": "amber"}),
        col("Status", 11, "choice", AFTER_STATUS,
            chips={"done": "green", "working on": "amber", "blocked": "red"}),
        col("On calendar", 9, "choice", ("yes", "no"), chips={"yes": "green", "no": "red"}),
        col("Days left", 8, "formula", formula=days_left("Date", (("Status", "done"),)), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Note", 28),
        col("Order", 7, "formula", fmt=FMT_INT, formula=order_by_days("Days left", [("Status", "<>done")])),
    ])
    return [price, findings, terms, conditions, closing, after]


def write_dashboard(ws, T, book):
    P, F, X, C, K, A = (T[n] for n in ("Price", "Findings", "Terms", "Conditions", "Closing", "After closing"))

    def cnt(t, *pairs):
        if len(pairs) == 2:
            return f'COUNTIF({t.rng(pairs[0])},"{pairs[1]}")'
        body = ",".join(f'{t.rng(pairs[i])},"{pairs[i + 1]}"' for i in range(0, len(pairs), 2))
        return f"COUNTIFS({body})"

    open_findings = cnt(F, "Status", "open")
    high = cnt(F, "Status", "open", "Severity", "high")
    red = cnt(X, "Class", "RED", "Status", "open")
    used = f'COUNTA({C.rng("Condition")})'
    outstanding = f'({used}-{cnt(C, "Status", "met")}-{cnt(C, "Status", "waived")})'
    state = (f'=Side&": "&Subject&", stage "&Stage&". Open findings: "&{open_findings}&" (high: "&{high}'
             f'&"). RED terms open: "&{red}&". Conditions outstanding: "&{outstanding}&"."')
    put(ws, 1, 1, state, bold=True, wrap=False)
    put(ws, 2, 1, '="Structure: "&Structure&". Process: "&Process&". Price mechanism: "&Mechanism'
                  '&". Amounts in "&Currency&"."', wrap=False)
    put(ws, 1, 14, "As of", bold=True, wrap=False)
    put(ws, 1, 15, "=AsOf", fmt=FMT_DATE, wrap=False)

    # Left: the price, from enterprise value to equity value, then how it is paid.
    top = 4
    block_title(ws, top, 1, "Price: from enterprise value to equity value")
    header(ws, top + 1, 1, ["Line"] + list(CASES), wrap=False, right=(1, 2, 3))
    price = {}
    first = top + 2
    for j, case in enumerate(CASES):
        c, amounts = L(2 + j), P.rng(case)

        def total(group):
            return f'SUMIF({P.rng("Group")},"{group}",{amounts})'

        lines = [total("enterprise value"), total("cash"), "-" + total("debt"), "-" + total("debt-like"),
                 f'{total("working capital")}-{total("working capital target")}',
                 f"SUM({c}{first}:{c}{first + 4})"]
        lines += [total(group) for _label, group in PAID]
        lines.append(f"{c}{first + 5}-SUM({c}{first + 6}:{c}{first + 5 + len(PAID)})")
        for i, formula in enumerate(lines):
            put(ws, first + i, 2 + j, "=" + formula, fmt=FMT_AMOUNT, wrap=False, bold=i == 5)
    labels = list(BRIDGE) + [label for label, _g in PAID] + ["not allocated"]
    for i, label in enumerate(labels):
        put(ws, first + i, 1, label, wrap=False, bold=i == 5)
        price[label] = {case: f"{L(2 + j)}{first + i}" for j, case in enumerate(CASES)}
    price_end = first + len(labels) - 1
    chart_top, chart_end = price_end + 2, price_end + 20
    bar_chart(ws, "From enterprise value to equity value, Base case",
              Reference(ws, min_col=1, min_row=first, max_row=first + 5),
              Reference(ws, min_col=3, min_row=top + 1, max_row=first + 5),
              (1, chart_top), (4, chart_end), legend=False, horizontal=True,
              point_colours=[GREYS[2]] * 5 + [INK])

    # Middle: findings, terms, conditions and the closing checklist, counted.
    mid = 6
    find, find_end = matrix(ws, top, mid, "Open findings, by severity and effect", "Severity", SEVERITIES,
                            EFFECTS, lambda s, e: cnt(F, "Status", "open", "Severity", s, "Effect", e))
    amount_row = find_end + 1
    put(ws, amount_row, mid, "Amount, open", wrap=False)
    amounts = {}
    for j, e in enumerate(EFFECTS):
        put(ws, amount_row, mid + 1 + j,
            f'=SUMIFS({F.rng("Amount")},{F.rng("Status")},"open",{F.rng("Effect")},"{e}")',
            fmt=FMT_AMOUNT, wrap=False)
        amounts[e] = f"{L(mid + 1 + j)}{amount_row}"
    put(ws, amount_row, mid + 1 + len(EFFECTS),
        f"=SUM({L(mid + 1)}{amount_row}:{L(mid + len(EFFECTS))}{amount_row})", fmt=FMT_AMOUNT, wrap=False)
    terms, terms_end = matrix(ws, amount_row + 2, mid, "Terms, by class", "Class", CLASSES, TERM_STATUS,
                              lambda c, s: cnt(X, "Class", c, "Status", s))
    conds, conds_end = matrix(ws, terms_end + 2, mid, "Conditions, by kind", "Kind", COND_KINDS, COND_STATUS,
                              lambda k, s: cnt(C, "Kind", k, "Status", s))
    steps, steps_end = matrix(ws, conds_end + 2, mid, "Closing checklist, by group", "Group", CLOSING_GROUPS,
                              CLOSING_STATUS, lambda g, s: cnt(K, "Group", g, "Status", s))

    # Right: who decides, and the next things with a date.
    right = 14
    chips = {"Timing": TIMING,
             "Status": {"done": "green", "met": "green", "waived": "green", "ready": "amber",
                        "in progress": "amber", "not started": "amber", "working on": "amber",
                        "blocked": "red", "failed": "red"},
             "Class": {"RED": "red"}}
    who, who_end = toplist(ws, top, right, "Who decides what", K, "Approval no.",
                           [("Decision", "Item", None), ("Who", "Who", None), ("Status", "Status", None),
                            ("Due", "Due", FMT_DATE), ("Timing", "Timing", None)], 5, "no approval listed", chips)
    out, out_end = toplist(ws, who_end + 2, right, "Conditions outstanding, soonest first", C, "Order",
                           [("Condition", "Condition", None), ("Kind", "Kind", None), ("Status", "Status", None),
                            ("Due", "Due", FMT_DATE), ("Timing", "Timing", None)], 5, "none outstanding", chips)
    todo, todo_end = toplist(ws, out_end + 2, right, "Closing steps open, soonest first", K, "Order",
                             [("Step", "Item", None), ("Group", "Group", None), ("Status", "Status", None),
                              ("Due", "Due", FMT_DATE), ("Timing", "Timing", None)], 5, "nothing open", chips)
    nxt, nxt_end = toplist(ws, todo_end + 2, right, "After closing, next dates", A, "Order",
                           [("Item", "Item", None), ("Group", "Group", None), ("Status", "Status", None),
                            ("Date", "Date", FMT_DATE), ("Timing", "Timing", None)], 5, "nothing dated", chips)
    reds, reds_end = toplist(ws, nxt_end + 2, right, "RED terms still open", X, "Order",
                             [("Term", "Term", None), ("Document", "Document", None),
                              ("Decided by", "Decided by", None), ("Clause", "Clause", None),
                              ("Class", "Class", None)], 4, "no RED term open", chips)

    last = max(chart_end, steps_end, reds_end)
    finish_dashboard(ws, [31, 13, 13, 13, 2, 20, 12, 12, 11, 11, 11, 9, 2, 30, 22, 12, 12, 10], last)
    book.update(price=price, find=find, amounts=amounts, terms=terms, conds=conds, steps=steps, who=who,
                out=out, todo=todo, nxt=nxt, reds=reds, right=right, last=last)


def build(cfg, data=None):
    tabs = tables()
    T = {t.tab: t for t in tabs}
    data = data or {}
    if not isinstance(data, dict):
        raise BuildError("--data is an object of tab name to rows")
    for key in data:
        if key not in T:
            raise BuildError(f"--data: no tab named {key!r}; tabs are {', '.join(T)}")
    names = [TAB_DASH] + [t.tab for t in tabs] + [TAB_NOTES]
    wb, sheets = new_workbook(names)
    rows = {t.tab: clean_rows(t, data[t.tab] if t.tab in data else t.preset) for t in tabs}
    cur = cfg["currency"]
    settings = [
        ("Subject", "Deal", cfg["name"], "The transaction this file is about: one file, one transaction. "
         "The code name where the deal has one.", None, None),
        ("Side", "Side", cfg["side"], "Which side of the table we sit on.", SIDES, None),
        ("Stage", "Stage", cfg["stage"], "Where the deal stands. Changed by hand when a stage closes.",
         STAGES, None),
        ("Structure", "Structure", cfg["structure"], "A sale of shares or of assets.", STRUCTURES, None),
        ("Process", "Process", cfg["process"], "One counterparty, or several in competition.", PROCESSES, None),
        ("Mechanism", "Price mechanism", cfg["mechanism"],
         "Locked box: the price is fixed on past accounts. Completion accounts: it is adjusted after closing.",
         MECHANISMS, None),
        ("Currency", "Currency", cur, "The currency of every amount in this file.", None, None),
        ("AsOf", "As of", cfg["as_of"] or "=TODAY()",
         "The day every Days left is counted from. Today, unless a date is typed for a dated copy.",
         None, FMT_DATE),
        ("Window", "Deadline window, days", cfg["window"],
         "A date inside this many days reads due soon. A house default: set it to the deal's pace.",
         None, FMT_INT),
    ]
    extra = [
        ("How to read", "Opening tab", "Formulas only: it counts and adds what the other tabs hold. Nothing is "
         "typed on it."),
        ("How to read", "Price", "Type every amount as a positive number; the Group decides whether it adds or "
         "subtracts. Low, Base and High are three cases of the equity value: in the Low case each line takes "
         "the amount that goes against the price, in the High case the amount that favours it. Not allocated "
         "is the equity value less everything listed as paid: it reads zero when the price is fully described."),
        ("How to read", "Adding a row", "Type in the first empty row of a tab. Each tab counts the rows listed "
         "under Tabs below; the opening tab ignores anything beyond."),
        ("How to read", "Computed columns", "Days left, Timing, Reading, Link, Order and Approval no. fill "
         "themselves. Order feeds the lists of the opening tab."),
        ("How to read", "Dates", "Every date here also sits on the Calendar of the corporate register, with an "
         "owner and a lead time. On calendar says whether that was done."),
        ("How to read", "Tier", "Restricted: this file lives in a folder shared with named people only."),
        ("Words", "Class", "GREEN: at or better than our standard · YELLOW: outside our standard, inside what we "
         "accept · RED: what we never accept, or a risk beyond our limits"),
        ("Words", "Effect", "price: changes what is paid · protection: an indemnity, an escrow or a warranty · "
         "condition: must be fixed before closing · walk away: goes to the reason for the deal · to decide"),
        ("Words", "Timing", "overdue: the date has passed · due soon: inside the deadline window · later"),
        ("Words", "Price: Status", "confirmed: from a document or the person who knows · to document: said, not "
         "yet written · assumed: our own estimate"),
    ]
    for t in tabs:
        write_table(sheets[t.tab], t, rows[t.tab])
    for t in tabs:
        extra.append(("Tabs", f"{t.tab}: rows counted", str(t.limit)))
    write_notes(sheets[TAB_NOTES], wb, settings, tabs, extra, cfg)
    book = dict(tables=T, rows=rows, names=names)
    write_dashboard(sheets[TAB_DASH], T, book)
    wb.properties.creator = SCRIPT
    wb.properties.title = f"Deal file: {cfg['name']}"
    wb.properties.created = wb.properties.modified = dt.datetime.combine(cfg["date"], dt.time(0, 0))
    wb.active = 0
    return wb, book


def config(name="Project A", side="Buy side", stage="readiness", structure="to decide", process="to decide",
           mechanism="to decide", currency="CHF", date=None, as_of=None, window=30):
    name = (name or "").strip()
    if not name:
        raise BuildError("--name cannot be empty")
    for value, allowed, what in ((side, SIDES, "--side"), (stage, STAGES, "--stage"),
                                 (structure, STRUCTURES, "--structure"), (process, PROCESSES, "--process"),
                                 (mechanism, MECHANISMS, "--mechanism")):
        if value not in allowed:
            raise BuildError(f"{what} is one of: {', '.join(allowed)}")
    if not re.match(r"^[A-Za-z]{3}$", currency or ""):
        raise BuildError(f"--currency is a three letter code such as CHF, got {currency!r}")
    if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= 730:
        raise BuildError("--window is a number of days between 1 and 730")
    return dict(name=name, side=side, stage=stage, structure=structure, process=process, mechanism=mechanism,
                currency=currency.upper(), date=date or dt.date.today(), as_of=as_of, window=window)


def make(out, data=None, force=False, **kwargs):
    cfg = config(**kwargs)
    check_out(out, force)
    wb, book = build(cfg, data)
    save(wb, out, dt.datetime.combine(cfg["date"], dt.time(0, 0)))
    book["cfg"] = cfg
    return book


# ---- selftest ------------------------------------------------------------------------------------

SAMPLE_AS_OF = dt.date(2027, 1, 15)
SAMPLE_WINDOW = 30
SAMPLE = {
    "Price": [
        {"Line": "Enterprise value", "Group": "enterprise value", "Low": 9000000, "Base": 10000000,
         "High": 11500000, "Source": "Valuation file, three methods", "Status": "to document"},
        {"Line": "Cash", "Group": "cash", "Low": 400000, "Base": 500000, "High": 500000,
         "Source": "Bank statements at the reference date", "Status": "confirmed"},
        {"Line": "Bank loan", "Group": "debt", "Low": 1200000, "Base": 1200000, "High": 1200000,
         "Source": "Loan agreement, balance confirmed", "Status": "confirmed"},
        {"Line": "Tax for past periods", "Group": "debt-like", "Low": 300000, "Base": 150000, "High": 0,
         "Source": "Finding on Findings", "Status": "assumed"},
        {"Line": "Bonuses accrued, unpaid", "Group": "debt-like", "Low": 100000, "Base": 100000, "High": 80000,
         "Source": "Payroll records", "Status": "to document"},
        {"Line": "Working capital at closing", "Group": "working capital", "Low": 700000, "Base": 800000,
         "High": 850000, "Source": "Management accounts", "Status": "to document"},
        {"Line": "Working capital target", "Group": "working capital target", "Low": 800000, "Base": 800000,
         "High": 800000, "Source": "Twelve month average, as proposed", "Status": "assumed"},
        {"Line": "Paid at closing", "Group": "at closing", "Low": 5700000, "Base": 6550000, "High": 8000000},
        {"Line": "Escrow", "Group": "escrow or holdback", "Low": 800000, "Base": 900000, "High": 1000000},
        {"Line": "Earn-out, maximum", "Group": "earn-out", "Low": 1000000, "Base": 1000000, "High": 1000000},
        {"Line": "Vendor loan", "Group": "vendor loan", "Low": 200000, "Base": 600000, "High": 770000},
    ],
    "Findings": [
        {"Finding": "Assignment of the platform code from a founder not found", "Area": "IP",
         "Origin": "our diligence", "Severity": "high", "Effect": "condition", "Status": "open",
         "Fix or ask": "Assignment signed before closing", "URL": "https://example.com/room/item-12"},
        {"Finding": "Tax assessment for an earlier year still open", "Area": "tax", "Origin": "adviser report",
         "Severity": "high", "Effect": "price", "Amount": 150000, "Status": "open"},
        {"Finding": "Top customer may end the contract on a change of control", "Area": "contracts",
         "Origin": "our diligence", "Severity": "high", "Effect": "condition", "Status": "agreed"},
        {"Finding": "Unpaid overtime claims possible", "Area": "people", "Origin": "our diligence",
         "Severity": "medium", "Effect": "protection", "Amount": 60000, "Status": "open"},
        {"Finding": "One component under a network copyleft licence", "Area": "technology",
         "Origin": "our diligence", "Severity": "medium", "Effect": "protection", "Status": "open"},
        {"Finding": "Lease renewal not documented", "Area": "assets", "Origin": "our diligence",
         "Severity": "low", "Effect": "to decide", "Status": "open"},
        {"Finding": "Privacy register incomplete", "Area": "compliance", "Origin": "our diligence",
         "Severity": "low", "Effect": "protection", "Status": "closed"},
        {"Finding": "=Injected()", "Area": "other", "Severity": "medium", "Effect": "price", "Amount": 40000,
         "Status": "open"},
    ],
    "Terms": [
        {"Term": "Liability cap", "Group": "limits", "Document": "sale agreement", "Class": "RED",
         "Status": "open", "Clause": "9.2", "Decided by": "Board"},
        {"Term": "Time limit for claims", "Group": "limits", "Document": "sale agreement", "Class": "YELLOW",
         "Status": "open", "Clause": "9.4"},
        {"Term": "Non-compete", "Group": "restrictive covenants", "Document": "sale agreement",
         "Class": "YELLOW", "Status": "agreed"},
        {"Term": "Exclusivity", "Group": "exclusivity", "Document": "letter of intent", "Class": "GREEN",
         "Status": "agreed"},
        {"Term": "Material adverse change", "Group": "material adverse change", "Document": "sale agreement",
         "Class": "RED", "Status": "escalated"},
        {"Term": "Specific indemnity for tax", "Group": "indemnities", "Document": "sale agreement",
         "Class": "RED", "Status": "open", "Clause": "10.1", "Decided by": "Board"},
        {"Term": "Governing law", "Group": "law and disputes", "Document": "sale agreement", "Class": "GREEN",
         "Status": "conceded"},
    ],
    "Conditions": [
        {"Condition": "Merger control: does a filing apply", "Kind": "regulatory", "Who satisfies": "both",
         "Status": "in progress", "Due": "2027-02-10", "Official source": "The authority's own page"},
        {"Condition": "Consent of the top customer", "Kind": "third party consent", "Who satisfies": "them",
         "Status": "not started", "Due": "2027-01-10"},
        {"Condition": "Shareholders approve the sale", "Kind": "corporate approval", "Who satisfies": "them",
         "Status": "met", "Due": "2027-01-05"},
        {"Condition": "Financing confirmed", "Kind": "financing", "Who satisfies": "us", "Status": "in progress"},
        {"Condition": "Key people sign new contracts", "Kind": "people", "Who satisfies": "them",
         "Status": "not started", "Due": "2027-03-31"},
        {"Condition": "Assignment of the platform code signed", "Kind": "other", "Who satisfies": "them",
         "Status": "waived"},
    ],
    "Closing": [
        {"Item": "Approve the letter of intent", "Group": "approval", "Who": "Board of directors",
         "Status": "done", "Due": "2026-12-01"},
        {"Item": "Approve the sale agreement", "Group": "approval", "Who": "Board of directors",
         "Status": "to do", "Due": "2027-02-20"},
        {"Item": "Approve the financing", "Group": "approval", "Who": "Shareholders, reserved matter",
         "Status": "to do"},
        {"Item": "Consent letter to the landlord", "Group": "consent", "Who": "Landlord", "Status": "ready",
         "Due": "2027-02-01"},
        {"Item": "Funds flow memo agreed", "Group": "funds flow", "Who": "Both finance leads",
         "Status": "to do", "Due": "2027-02-25"},
        {"Item": "Register the new directors", "Group": "filing", "Who": "Notary", "Status": "blocked",
         "Due": "2027-01-12"},
        {"Item": "Hand over the books and records", "Group": "handover", "Who": "Sellers", "Status": "to do"},
    ],
    "After closing": [
        {"Item": "Day one announcement to staff", "Group": "people", "Date": "2027-03-01",
         "Fixed or target": "target", "Status": "to do", "On calendar": "yes"},
        {"Item": "Earn-out, first period statement", "Group": "earn-out", "Date": "2028-03-31",
         "Fixed or target": "fixed", "Target": 2000000, "Actual": 2100000, "Status": "to do",
         "On calendar": "no"},
        {"Item": "Earn-out, second period statement", "Group": "earn-out", "Date": "2029-03-31",
         "Fixed or target": "fixed", "Target": 2500000, "Status": "to do", "On calendar": "no"},
        {"Item": "Warranty claims, last day to notify", "Group": "claims", "Date": "2028-09-01",
         "Fixed or target": "fixed", "Status": "to do", "On calendar": "yes"},
        {"Item": "Escrow release", "Group": "escrow", "Date": "2028-09-01", "Fixed or target": "fixed",
         "Status": "to do", "On calendar": "yes"},
        {"Item": "Move the domain accounts", "Group": "brand", "Status": "working on"},
        {"Item": "Signing powers updated", "Group": "entities", "Date": "2027-01-20", "Status": "done"},
    ],
}


def expected(sample, as_of, window):
    """The opening tab's numbers and lists, computed here from the sample rows."""
    def day(text):
        return dt.datetime.strptime(text, "%Y-%m-%d").date()

    def word(d):
        return None if d is None else "overdue" if d < 0 else "due soon" if d <= window else "later"

    def ordered(rows, date_key, closed, name_key):
        open_rows = [(i, r) for i, r in enumerate(rows) if r.get("Status") not in closed]
        dated = sorted(((day(r[date_key]) - as_of).days, i) for i, r in open_rows if r.get(date_key))
        undated = [i for i, r in open_rows if not r.get(date_key)]
        idx = [i for _d, i in dated] + undated
        return [rows[i][name_key] for i in idx], [word(d) for d, _i in dated]

    out = {"price": {}}
    for case in CASES:
        def total(group):
            return sum(r.get(case, 0) or 0 for r in sample["Price"] if r.get("Group") == group)
        lines = [total("enterprise value"), total("cash"), -total("debt"), -total("debt-like"),
                 total("working capital") - total("working capital target")]
        equity = sum(lines)
        paid = [total(group) for _label, group in PAID]
        values = lines + [equity] + paid + [equity - sum(paid)]
        labels = list(BRIDGE) + [label for label, _g in PAID] + ["not allocated"]
        for label, value in zip(labels, values):
            out["price"][(label, case)] = value
    f = sample["Findings"]
    out["find"] = {(s, e): sum(1 for r in f if r.get("Status") == "open" and r.get("Severity") == s
                               and r.get("Effect") == e) for s in SEVERITIES for e in EFFECTS}
    out["amounts"] = {e: sum(r.get("Amount", 0) or 0 for r in f if r.get("Status") == "open"
                             and r.get("Effect") == e) for e in EFFECTS}
    x = sample["Terms"]
    out["terms"] = {(c, s): sum(1 for r in x if r.get("Class") == c and r.get("Status") == s)
                    for c in CLASSES for s in TERM_STATUS}
    c = sample["Conditions"]
    out["conds"] = {(k, s): sum(1 for r in c if r.get("Kind") == k and r.get("Status") == s)
                    for k in COND_KINDS for s in COND_STATUS}
    k = sample["Closing"]
    out["steps"] = {(g, s): sum(1 for r in k if r.get("Group") == g and r.get("Status") == s)
                    for g in CLOSING_GROUPS for s in CLOSING_STATUS}
    out["who"] = [r["Item"] for r in k if r.get("Group") == "approval"]
    out["out"], out["out_timing"] = ordered(c, "Due", ("met", "waived"), "Condition")
    out["todo"], _ = ordered(k, "Due", ("done",), "Item")
    out["nxt"], _ = ordered(sample["After closing"], "Date", ("done",), "Item")
    out["reds"] = [r["Term"] for r in x if r.get("Class") == "RED" and r.get("Status") == "open"]
    out["open"] = sum(1 for r in f if r.get("Status") == "open")
    out["high"] = sum(1 for r in f if r.get("Status") == "open" and r.get("Severity") == "high")
    out["outstanding"] = sum(1 for r in c if r.get("Status") not in ("met", "waived"))
    return out


def check_values(path, book, ck, tag, work, exp):
    """Recalculate with LibreOffice and compare the opening tab with the figures computed in Python."""
    wb = load_workbook(recalculate(path, os.path.join(work, "calc-" + tag)), data_only=True)
    no_errors(wb, ck, tag)
    d = wb[TAB_DASH]
    right = book["right"]
    for (label, case), value in exp["price"].items():
        ck.same(d[book["price"][label][case]].value, value, f"{tag}: price, {label}, {case}")
    for key in ("find", "terms", "conds", "steps"):
        for cell, value in exp[key].items():
            ck.same(d[book[key][cell]].value, value, f"{tag}: {key} {cell}")
    for effect, value in exp["amounts"].items():
        ck.same(d[book["amounts"][effect]].value, value, f"{tag}: open amount, {effect}")

    def column(rows, offset=0):
        return [d.cell(row=r, column=right + offset).value for r in rows]

    def padded(values, k, none):
        values = list(values[:k]) + [None] * (k - len(values[:k]))
        return [none if (i == 0 and v is None) else v for i, v in enumerate(values)]

    ck.same(column(book["who"]), padded(exp["who"], 5, "no approval listed"), f"{tag}: who decides what")
    ck.same(column(book["out"]), padded(exp["out"], 5, "none outstanding"), f"{tag}: conditions outstanding")
    ck.same(column(book["out"], 4), padded(exp["out_timing"], 5, None), f"{tag}: conditions, timing")
    ck.same(column(book["todo"]), padded(exp["todo"], 5, "nothing open"), f"{tag}: closing steps open")
    ck.same(column(book["nxt"]), padded(exp["nxt"], 5, "nothing dated"), f"{tag}: after closing")
    ck.same(column(book["reds"]), padded(exp["reds"], 4, "no RED term open"), f"{tag}: RED terms open")
    cfg = book["cfg"]
    state = d["A1"].value or ""
    wanted = (f"{cfg['side']}: {cfg['name']}, stage {cfg['stage']}. Open findings: {exp['open']} "
              f"(high: {exp['high']}). RED terms open: {len(exp['reds'])}. "
              f"Conditions outstanding: {exp['outstanding']}.")
    ck.same(state, wanted, f"{tag}: state line")
    ck.ok(f"Amounts in {cfg['currency']}." in (d["A2"].value or ""), f"{tag}: second line reads {d['A2'].value!r}")
    if exp["open"]:
        after = wb["After closing"]
        ck.same(after["H3"].value, "on target", f"{tag}: earn-out reading with an actual")
        ck.same(after["H4"].value in (None, ""), True, f"{tag}: no earn-out reading without an actual")
        ck.same(wb["Findings"]["N2"].value, "source", f"{tag}: the link shows its word")
        ck.ok(any(wb["Findings"].cell(row=r, column=1).value == "=Injected()" for r in range(2, 20)),
              f"{tag}: a value starting with = stayed text")
    return d


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="deal-file-selftest-")
    os.makedirs(work, exist_ok=True)
    date = dt.date(2027, 1, 4)
    lines = []
    if with_recalc and not find_office():
        print("LibreOffice is not installed: the recalculation is skipped, structure checks only.")
        with_recalc = False
    try:
        tabs = tables()
        names = [TAB_DASH] + [t.tab for t in tabs] + [TAB_NOTES]
        blank = {t.tab: [] for t in tabs}
        for tag, data, side, stage in (("empty", None, "Sell side", "readiness"),
                                       ("sample", SAMPLE, "Buy side", "diligence")):
            path = os.path.join(work, f"deal-file-{tag}.xlsx")
            book = make(path, data=json.loads(json.dumps(data)) if data else None, name="Project A",
                        side=side, stage=stage, date=date, as_of=SAMPLE_AS_OF, window=SAMPLE_WINDOW,
                        force=True)
            check_structure(path, names, tabs, TAB_DASH, ck, tag)
            exp = expected(data or blank, SAMPLE_AS_OF, SAMPLE_WINDOW)
            if data is None:
                ck.ok(len(book["rows"]["Price"]) == len(PRICE_PRESET), f"{tag}: the price lines are preset")
                ck.ok(all(v == 0 for v in exp["price"].values()), f"{tag}: nothing priced")
            line = (f"{tag}: equity value Low {exp['price'][('Equity value', 'Low')]:,.0f}, Base "
                    f"{exp['price'][('Equity value', 'Base')]:,.0f}, High "
                    f"{exp['price'][('Equity value', 'High')]:,.0f}, not allocated in Base "
                    f"{exp['price'][('not allocated', 'Base')]:,.0f} (Python)")
            if with_recalc:
                d = check_values(path, book, ck, tag, work, exp)
                line += (f"; LibreOffice Base {d[book['price']['Equity value']['Base']].value:,.0f}; "
                         f"state line: {d['A1'].value}")
            lines.append(line)

        a, b = os.path.join(work, "same-a.xlsx"), os.path.join(work, "same-b.xlsx")
        make(a, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        make(b, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        digest = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (a, b)]
        ck.ok(digest[0] == digest[1], "two builds with the same arguments differ")
        live = load_workbook(a)
        as_of = [r for r in range(2, 12) if live[TAB_NOTES].cell(row=r, column=2).value == "As of"]
        ck.ok(as_of and live[TAB_NOTES].cell(row=as_of[0], column=3).value == "=TODAY()",
              "As of is today when no date is fixed")
        try:
            make(a, date=date)
            ck.ok(False, "an existing file was replaced without --force")
        except BuildError:
            ck.ok(True, "")
        # Update in place: a plan first, then the same file with rows changed or added.
        patch = {"Price": [{"Line": "Tax for past periods", "Base": 200000, "Status": "to document"},
                           {"Line": "Customer deposits", "Group": "debt-like", "Low": 50000, "Base": 50000,
                            "High": 50000, "Status": "assumed"}],
                 "Findings": [{"Finding": "Unpaid overtime claims possible", "Status": "agreed"}],
                 "Terms": [{"Term": "Liability cap", "Document": "sale agreement", "Class": "YELLOW",
                            "Status": "agreed"}],
                 "Conditions": [{"Condition": "Financing confirmed", "Status": "met", "Due": ""}],
                 "Closing": [{"Item": "Approve the financing", "Due": "2027-01-25"}]}
        upd = os.path.join(work, "deal-file-updated.xlsx")
        book = make(upd, data=json.loads(json.dumps(SAMPLE)), name="Project A", side="Buy side",
                    stage="diligence", date=date, as_of=SAMPLE_AS_OF, window=SAMPLE_WINDOW, force=True)
        before = hashlib.sha256(open(upd, "rb").read()).hexdigest()
        plan = update(upd, tabs, json.loads(json.dumps(patch)))
        ck.same(len(plan), 8, "update plan: one new row and seven changed cells")
        ck.ok(before == hashlib.sha256(open(upd, "rb").read()).hexdigest(), "a plan without --write wrote")
        update(upd, tabs, json.loads(json.dumps(patch)), write=True, date=date)
        ck.same(update(upd, tabs, json.loads(json.dumps(patch))), [], "a second update finds nothing to change")
        check_structure(upd, names, tabs, TAB_DASH, ck, "updated")
        after = merged(tabs, SAMPLE, patch)
        book["rows"] = {t.tab: clean_rows(t, after.get(t.tab, [])) for t in tabs}
        exp = expected(after, SAMPLE_AS_OF, SAMPLE_WINDOW)
        line = (f"updated: equity value Base {exp['price'][('Equity value', 'Base')]:,.0f}, not allocated in "
                f"Base {exp['price'][('not allocated', 'Base')]:,.0f} (Python)")
        if with_recalc:
            d = check_values(upd, book, ck, "updated", work, exp)
            line += f"; LibreOffice Base {d[book['price']['Equity value']['Base']].value:,.0f}"
        lines.append(line)
        for bad in ({"Conditions": [{"Condition": "A", "Timing": "overdue"}]}, {"Nope": []},
                    {"Terms": [{"Term": "A", "Class": "BLUE"}]}):
            try:
                update(upd, tabs, bad)
                ck.ok(False, f"update accepted {str(bad)[:60]}")
            except BuildError:
                ck.ok(True, "")

        bad_sets = (
            {"Nope": []},
            {"Price": [{"Line": "A", "Group": "something else"}]},
            {"Price": [{"Line": "A", "Group": "cash", "Base": "a lot"}]},
            {"Price": [{"Group": "cash"}]},
            {"Findings": [{"Finding": "A", "Due": "01/02/2027"}]},
            {"Findings": [{"Finding": "A", "Colour": "red"}]},
            {"Conditions": [{"Condition": "A", "Days left": 3}]},
            {"Findings": [{"Finding": "A", "URL": "javascript:alert(1)"}]},
            {"Conditions": [{"Condition": str(i)} for i in range(101)]},
        )
        cfg = config(date=date)
        for bad in bad_sets:
            try:
                build(cfg, bad)
                ck.ok(False, f"bad data accepted: {str(bad)[:80]}")
            except BuildError:
                ck.ok(True, "")
        for kwargs in ({"side": "both"}, {"stage": "done"}, {"currency": "francs"}, {"name": " "},
                       {"window": 0}):
            try:
                config(**kwargs)
                ck.ok(False, f"bad argument accepted: {kwargs}")
            except BuildError:
                ck.ok(True, "")
        ck.ok(set(template(tabs)) == {t.tab for t in tabs}, "the template lists every tab")
        ck.ok("Order" not in template(tabs)["Terms"][0], "the template leaves computed columns out")
        source = open(os.path.abspath(__file__), encoding="utf8").read()
        ck.ok("\u2014" not in source and "\u2013" not in source, "a dash in the script")
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)
    return report(ck, lines, "structure and LibreOffice values" if with_recalc else "structure")


# ---- command line --------------------------------------------------------------------------------

def parser():
    p = argparse.ArgumentParser(
        prog=SCRIPT,
        description="Build the deal file of one transaction: Deal at a glance, Price, Findings, Terms, "
                    "Conditions, Closing, After closing, Notes. One table per tab; the opening tab is "
                    "formulas only.",
        epilog="With no --data the file holds the price lines to fill and nothing else. An existing deal "
               "file is updated with --update, never rebuilt.")
    p.add_argument("--out", metavar="PATH.xlsx", help="the workbook to write, deal-file-<name>.xlsx")
    p.add_argument("--name", default="Project A", help='the deal, by its code name (default "Project A")')
    p.add_argument("--side", default="Buy side", choices=SIDES, help="which side we are on")
    p.add_argument("--stage", default="readiness", choices=STAGES, help="where the deal stands")
    p.add_argument("--structure", default="to decide", choices=STRUCTURES)
    p.add_argument("--process", default="to decide", choices=PROCESSES)
    p.add_argument("--mechanism", default="to decide", choices=MECHANISMS, help="the price mechanism")
    p.add_argument("--currency", default="CHF", help="three letter code of every amount (default CHF)")
    p.add_argument("--data", metavar="FILE.json", help="JSON of tab name to rows; see --template")
    p.add_argument("--date", metavar="YYYY-MM-DD", help="build date written in the workbook (default today)")
    p.add_argument("--as-of", metavar="YYYY-MM-DD", dest="as_of",
                   help="fix the day dates are counted from, for a dated copy (default: TODAY())")
    p.add_argument("--window", type=int, default=30, metavar="DAYS",
                   help="a date inside this many days reads due soon (default 30)")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--update", metavar="PATH.xlsx",
                   help="write the rows of --data into this existing deal file; prints the plan")
    p.add_argument("--write", action="store_true", help="with --update: apply the plan")
    p.add_argument("--template", action="store_true", help="print the JSON of tabs and columns to fill")
    p.add_argument("--selftest", action="store_true", help="build in a temporary folder and check the structure")
    p.add_argument("--recalc", action="store_true",
                   help="with --selftest: also recalculate with LibreOffice and check the values")
    p.add_argument("--keep", metavar="DIR", help="with --selftest: keep the built files in DIR")
    p.add_argument("--version", action="version", version=f"{SCRIPT} {VERSION}")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.selftest:
            return selftest(with_recalc=args.recalc, keep=args.keep)
        if args.template:
            json.dump(template(tables()), sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 0
        data = None
        if args.data:
            try:
                with open(args.data, encoding="utf8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError) as exc:
                raise BuildError(f"cannot read --data {args.data}: {exc}")
        if args.update:
            if data is None:
                p.error("--update needs --data")
            return run_update(args.update, tables(), data, args.write,
                              parse_day(args.date, "--date") if args.date else None)
        if not args.out:
            p.error("--out or --update is required")
        book = make(args.out, data=data, force=args.force, name=args.name, side=args.side, stage=args.stage,
                    structure=args.structure, process=args.process, mechanism=args.mechanism,
                    currency=args.currency,
                    date=parse_day(args.date, "--date") if args.date else None,
                    as_of=parse_day(args.as_of, "--as-of") if args.as_of else None, window=args.window)
        counts = ", ".join(f"{tab} {len(rows)}" for tab, rows in book["rows"].items())
        cfg = book["cfg"]
        print(f"wrote {args.out}: {cfg['side'].lower()} of {cfg['name']}, stage {cfg['stage']}, rows: {counts}")
        return 0
    except BuildError as exc:
        sys.stderr.write(f"{SCRIPT}: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
