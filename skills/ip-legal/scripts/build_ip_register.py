#!/usr/bin/env python3
"""Build the IP register workbook of one company: ip-register.xlsx.

    python3 build_ip_register.py --out ip-register.xlsx --subject "the company"
    python3 build_ip_register.py --out ip-register.xlsx --data rows.json --date 2027-01-15
    python3 build_ip_register.py --template            # the JSON of tabs and columns to fill, on stdout
    python3 build_ip_register.py --selftest            # structure checks, no office suite needed
    python3 build_ip_register.py --selftest --recalc   # plus a LibreOffice recalculation, where installed

Tabs, in this order: IP at a glance, Assets, Marks, Patents, Open source, Secrets, Chain of title, Notes.

Each tab after the first is one table: header in row 1, one row per thing. The opening tab is a one-page
dashboard and holds formulas only: what we own by kind and status, what needs the user, the deadlines
ahead, the chain of title gaps and the open source risks. Nothing is typed on it.

--data is a JSON object of tab name to a list of rows, each row an object of column header to value
(see --template). Dates are "YYYY-MM-DD". Computed columns (Days left, Timing, Link, Order) are never
given. A raw address goes in the URL column and shows as a link on a word in the Link column.

With no --data the register is empty and ready to fill. --out builds a new register and refuses to
overwrite a file unless --force. An existing register is updated in place, because people have typed in it:

    python3 build_ip_register.py --update ip-register.xlsx --data rows.json           # prints the plan
    python3 build_ip_register.py --update ip-register.xlsx --data rows.json --write   # after the go

A row given is matched to an existing one by its key (Asset; Sign and Jurisdiction; Title and Jurisdiction;
Component and Version; Secret; Creator and What they created). A match changes only the columns given, a
column given as "" is emptied, anything else takes the first empty row. Nothing else in the file is touched.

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
SCRIPT = "build_ip_register.py"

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
# The IP register
# ==================================================================================================

TAB_DASH = "IP at a glance"
KINDS = ("mark", "invention", "software", "design", "domain", "know-how", "content", "data", "licensed in")
ASSET_STATUS = ("registered", "filed", "protected", "unprotected", "lapsed")
MARK_STATUS = ("not filed", "cleared", "filed", "registered", "opposed", "refused", "lapsed")
PATENT_STATUS = ("disclosure", "kept secret", "filed", "published", "granted", "lapsed", "abandoned")
FAMILIES = ("permissive", "weak copyleft", "strong copyleft", "network copyleft", "source available",
            "proprietary", "none found")
RISKS = ("none", "watch", "fix")
RELATIONS = ("founder before incorporation", "founder", "employee", "consultant", "intern", "advisor",
             "agency", "former employer or university", "outside contributor", "partner")
TITLE_STATUS = ("complete", "in progress", "gap")
SECRET_STATUS = ("protected", "gaps", "exposed")
MARK_DEAD = (("Status", "lapsed"), ("Status", "refused"))
PATENT_DEAD = (("Status", "lapsed"), ("Status", "abandoned"), ("Status", "kept secret"))


def gap_order(t, r):
    """Gaps ranked high first, then medium, then the rest, in row order inside each."""
    st, sev = t.at("Status", r), t.at("Severity", r)
    st_up, sev_up = t.rng("Status", r), t.rng("Severity", r)
    st_all, sev_all = t.own("Status"), t.own("Severity")
    high = f'COUNTIFS({st_all},"gap",{sev_all},"high")'
    medium = f'COUNTIFS({st_all},"gap",{sev_all},"medium")'
    return (f'=IF({st}<>"gap","",IF({sev}="high",COUNTIFS({st_up},"gap",{sev_up},"high"),'
            f'IF({sev}="medium",{high}+COUNTIFS({st_up},"gap",{sev_up},"medium"),'
            f'{high}+{medium}+COUNTIFS({st_up},"gap",{sev_up},"<>high",{sev_up},"<>medium"))))')


def tables():
    assets = Table("Assets", 300, "Everything the company relies on, once: what it is, how it is protected, "
                   "what was decided and the next step. The detail of a registered sign, a patent, a "
                   "component or a secret sits on its own tab.", [
        col("Asset", 30),
        col("Kind", 12, "choice", KINDS),
        col("Used in", 24),
        col("Status", 13, "choice", ASSET_STATUS,
            chips={"registered": "green", "protected": "green", "filed": "amber", "unprotected": "red",
                   "lapsed": "red"}),
        col("How protected", 28),
        col("Owner entity", 18),
        col("Markets", 16),
        col("Decision", 26),
        col("Priority", 9, "choice", ("now", "next", "later"), chips={"now": "green", "next": "amber"}),
        col("Next step", 28),
        col("Owner", 14),
        col("Due", 12, "date"),
        col("Note", 30),
    ])
    marks = Table("Marks", 200, "Registered signs and the ones that should be: trade marks, designs and "
                  "domains, one row per sign and jurisdiction, with the next deadline.", [
        col("Sign", 24),
        col("Type", 11, "choice", ("word", "figurative", "combined", "design", "domain")),
        col("Owner entity", 18),
        col("Jurisdiction", 14),
        col("Classes", 12),
        col("Number", 16),
        col("Status", 11, "choice", MARK_STATUS,
            chips={"registered": "green", "cleared": "amber", "filed": "amber", "not filed": "red",
                   "opposed": "red", "refused": "red", "lapsed": "red"}),
        col("Searched on", 12, "date"),
        col("Filed on", 12, "date"),
        col("Registered on", 12, "date"),
        col("Next deadline", 12, "date"),
        col("What is due", 22),
        col("Days left", 8, "formula", formula=days_left("Next deadline", MARK_DEAD), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Owner", 14),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="register"),
        col("Order", 7, "formula", formula=order_by_days("Days left"), fmt=FMT_INT),
        col("URL", 30, "url"),
    ], keys=("Sign", "Jurisdiction"))
    patents = Table("Patents", 100, "Inventions from the disclosure to the grant, one row per filing, with "
                    "the next deadline. A working title only: never how the invention works.", [
        col("Title", 28),
        col("Family", 14),
        col("Owner entity", 18),
        col("Jurisdiction", 14),
        col("Route", 12, "choice", ("national", "regional", "international")),
        col("Number", 16),
        col("Status", 11, "choice", PATENT_STATUS,
            chips={"granted": "green", "disclosure": "amber", "filed": "amber", "published": "amber",
                   "lapsed": "red", "abandoned": "red"}),
        col("Priority date", 12, "date"),
        col("Filed on", 12, "date"),
        col("Next deadline", 12, "date"),
        col("What is due", 22),
        col("Days left", 8, "formula", formula=days_left("Next deadline", PATENT_DEAD), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Inventors assigned", 10, "choice", ("yes", "partly", "no"),
            chips={"yes": "green", "partly": "amber", "no": "red"}),
        col("Owner", 14),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="register"),
        col("Order", 7, "formula", formula=order_by_days("Days left"), fmt=FMT_INT),
        col("URL", 30, "url"),
    ], keys=("Title", "Jurisdiction"))
    oss = Table("Open source", 600, "Every outside component in what we build or ship, with the licence "
                "read in the package at that version, how we use it and what it asks of us.", [
        col("Component", 26),
        col("Version", 10),
        col("Licence", 16),
        col("Family", 15, "choice", FAMILIES),
        col("How used", 16, "choice", ("build only", "internal", "served over a network", "shipped to users")),
        col("Modified", 9, "choice", ("yes", "no")),
        col("Direct", 10, "choice", ("direct", "transitive")),
        col("Compatible", 10, "choice", ("yes", "no", "check"),
            chips={"yes": "green", "check": "amber", "no": "red"}),
        col("Risk", 8, "choice", RISKS, chips={"none": "green", "watch": "amber", "fix": "red"}),
        col("Action", 28),
        col("Owner", 14),
        col("Due", 12, "date"),
        col("Read on", 12, "date"),
        col("Note", 28),
        col("Link", 9, "link", source="URL", label="source"),
        col("Order", 7, "formula", formula=running_count([("Risk", "fix")]), fmt=FMT_INT),
        col("URL", 30, "url"),
    ], keys=("Component", "Version"))
    secrets = Table("Secrets", 100, "What is kept secret, by name, owner and place. Never the content of a "
                    "secret, never a path, never a credential.", [
        col("Secret", 24),
        col("Category", 13, "choice", ("source code", "algorithm", "data", "process", "commercial", "model",
                                       "other")),
        col("Owner", 14),
        col("Kept in", 20),
        col("Access", 22),
        col("Measures", 30),
        col("Last review", 12, "date"),
        col("Next review", 12, "date"),
        col("Days left", 8, "formula", formula=days_left("Next review"), fmt=FMT_INT),
        col("Timing", 9, "formula", formula=timing("Days left"), chips=TIMING),
        col("Status", 10, "choice", SECRET_STATUS,
            chips={"protected": "green", "gaps": "amber", "exposed": "red"}),
        col("Note", 28),
    ])
    title = Table("Chain of title", 300, "Everyone who created something the company uses, and the signed "
                  "paper that makes it the company's. A gap names the document that closes it.", [
        col("Creator", 22),
        col("Relationship", 24, "choice", RELATIONS),
        col("What they created", 28),
        col("Asset", 22),
        col("From", 12, "date"),
        col("To", 12, "date"),
        col("Agreement", 24),
        col("Signed on", 12, "date"),
        col("Covers it", 10, "choice", ("yes", "partly", "no", "not found"),
            chips={"yes": "green", "partly": "amber", "no": "red", "not found": "red"}),
        col("Gap", 28),
        col("Closing document", 24),
        col("Severity", 9, "choice", ("high", "medium", "low"), chips={"high": "red", "medium": "amber"}),
        col("Status", 11, "choice", TITLE_STATUS,
            chips={"complete": "green", "in progress": "amber", "gap": "red"}),
        col("Owner", 14),
        col("Due", 12, "date"),
        col("Note", 28),
        col("Link", 10, "link", source="URL", label="agreement"),
        col("Order", 7, "formula", formula=gap_order, fmt=FMT_INT),
        col("URL", 30, "url"),
    ], keys=("Creator", "What they created"))
    return [assets, marks, patents, oss, secrets, title]


def write_dashboard(ws, T, book):
    A, M, P, O, S, C = (T[n] for n in ("Assets", "Marks", "Patents", "Open source", "Secrets",
                                       "Chain of title"))

    def cnt(t, head, word):
        return f'COUNTIF({t.rng(head)},"{word}")'

    def cnt2(t, h1, w1, h2, w2):
        return f'COUNTIFS({t.rng(h1)},"{w1}",{t.rng(h2)},"{w2}")'

    unprotected = f'{cnt(A, "Status", "unprotected")}+{cnt(A, "Status", "lapsed")}'
    overdue = f'{cnt(M, "Timing", "overdue")}+{cnt(P, "Timing", "overdue")}'
    soon = f'{cnt(M, "Timing", "due soon")}+{cnt(P, "Timing", "due soon")}'
    gaps = cnt(C, "Status", "gap")
    state = (f'="IP register of "&Subject&". Assets: "&COUNTA({A.rng("Asset")})&", unprotected or lapsed: "'
             f'&({unprotected})&". Chain of title gaps: "&{gaps}&". Deadlines overdue: "&({overdue})'
             f'&", due within "&Window&" days: "&({soon})&"."')
    put(ws, 1, 1, state, bold=True, wrap=False)
    put(ws, 1, 15, "As of", bold=True, wrap=False)
    put(ws, 1, 16, "=AsOf", fmt=FMT_DATE, wrap=False)

    # Left: what we own, and the chart under it.
    own, own_end = matrix(ws, 3, 1, "What we own, by kind and status", "Kind", KINDS, ASSET_STATUS,
                          lambda k, s: cnt2(A, "Kind", k, "Status", s))
    chart_top = own_end + 2
    chart_end = chart_top + 22
    bar_chart(ws, "Assets by kind: registered, filed, protected, unprotected, lapsed",
              Reference(ws, min_col=1, min_row=5, max_row=4 + len(KINDS)),
              Reference(ws, min_col=2, max_col=1 + len(ASSET_STATUS), min_row=4, max_row=4 + len(KINDS)),
              (1, chart_top), (7, chart_end), stacked=True,
              series_colours=[GREYS[0], GREYS[1], GREYS[2], INK, GREYS[3]])

    # Middle: deadlines, the next ones, the gaps and the components to settle first.
    mid = 9
    dl, dl_end = matrix(ws, 3, mid, "Deadlines ahead", "Tab", ("Signs", "Patents"),
                        ("overdue", "due soon", "later"),
                        lambda tab, w: cnt(M if tab == "Signs" else P, "Timing", w), total_row=False)
    chips = {"Timing": TIMING}
    signs, signs_end = toplist(ws, dl_end + 2, mid, "Next for signs", M, "Order",
                               [("Sign", "Sign", None), ("Where", "Jurisdiction", None),
                                ("What is due", "What is due", None), ("Date", "Next deadline", FMT_DATE),
                                ("Timing", "Timing", None)], 5, "no dated deadline", chips)
    pats, pats_end = toplist(ws, signs_end + 2, mid, "Next for patents", P, "Order",
                             [("Title", "Title", None), ("Where", "Jurisdiction", None),
                              ("What is due", "What is due", None), ("Date", "Next deadline", FMT_DATE),
                              ("Timing", "Timing", None)], 5, "no dated deadline", chips)
    gap_rows, gap_end = toplist(ws, pats_end + 2, mid, "Chain of title: gaps to close first", C, "Order",
                                [("Creator", "Creator", None), ("Relationship", "Relationship", None),
                                 ("Closing document", "Closing document", None), ("Due", "Due", FMT_DATE),
                                 ("Severity", "Severity", None)], 5, "no gap",
                                {"Severity": {"high": "red", "medium": "amber"}})
    fix_rows, fix_end = toplist(ws, gap_end + 2, mid, "Open source: components to fix first", O, "Order",
                                [("Component", "Component", None), ("Licence", "Licence", None),
                                 ("Action", "Action", None), ("Due", "Due", FMT_DATE),
                                 ("Compatible", "Compatible", None)], 4, "nothing to fix",
                                {"Compatible": {"yes": "green", "check": "amber", "no": "red"}})

    # Right: what needs the user, the chain of title, open source and secrets.
    right = 15
    need, need_end = needs(ws, 3, right, "Needs you", [
        ("Assets unprotected or lapsed", unprotected, "act"),
        ("Deadlines overdue", overdue, "act"),
        ("Deadlines due soon", soon, "watch"),
        ("Signs in use, not filed", cnt(M, "Status", "not filed"), "act"),
        ("Patents, inventors not fully assigned",
         f'{cnt(P, "Inventors assigned", "no")}+{cnt(P, "Inventors assigned", "partly")}', "act"),
        ("Chain of title gaps, high", cnt2(C, "Status", "gap", "Severity", "high"), "act"),
        ("Chain of title gaps, all", gaps, "watch"),
        ("Open source to fix", cnt(O, "Risk", "fix"), "act"),
        ("Open source, no licence found", cnt(O, "Family", "none found"), "act"),
        ("Secrets with gaps or exposed", f'{cnt(S, "Status", "gaps")}+{cnt(S, "Status", "exposed")}', "act"),
        ("Secret reviews overdue", cnt(S, "Timing", "overdue"), "watch"),
    ])
    chain, chain_end = matrix(ws, need_end + 2, right, "Chain of title, by relationship", "Relationship",
                              RELATIONS, TITLE_STATUS,
                              lambda rel, st: cnt2(C, "Relationship", rel, "Status", st))
    oss, oss_end = matrix(ws, chain_end + 2, right, "Open source, by licence family and risk", "Family",
                          FAMILIES, RISKS, lambda fam, risk: cnt2(O, "Family", fam, "Risk", risk))
    sec, sec_end = matrix(ws, fix_end + 2, mid, "Secrets", "Status", SECRET_STATUS, ("Count",),
                          lambda st, _c: cnt(S, "Status", st), total_row=False, total_col=False)

    last = max(chart_end, sec_end, oss_end)
    finish_dashboard(ws, [15, 12, 8, 11, 13, 9, 8, 2, 22, 25, 25, 12, 11, 2, 31, 12, 12, 8, 8], last)
    book.update(own=own, deadlines=dl, signs=signs, patents=pats, gap_rows=gap_rows, fix_rows=fix_rows,
                need=need, chain=chain, oss=oss, secrets=sec, mid=mid, last=last)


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
    rows = {t.tab: clean_rows(t, data.get(t.tab, [])) for t in tabs}
    settings = [
        ("Subject", "Register of", cfg["subject"], "Whose register this is, as shown on the opening tab.",
         None, None),
        ("AsOf", "As of", cfg["as_of"] or "=TODAY()",
         "The day every Days left is counted from. Today, unless a date is typed for a dated copy.",
         None, FMT_DATE),
        ("Window", "Deadline window, days", cfg["window"],
         "A deadline inside this many days reads due soon. A house default: set the lead time counsel needs.",
         None, FMT_INT),
    ]
    extra = [
        ("How to read", "Opening tab", "Formulas only: it counts what the other tabs hold. Nothing is typed on it."),
        ("How to read", "Adding a row", "Type in the first empty row of a tab. Each tab counts the rows listed "
         "under Tabs below; the opening tab ignores anything beyond."),
        ("How to read", "Computed columns", "Days left, Timing, Link and Order fill themselves. Order feeds the "
         "lists of the opening tab."),
        ("How to read", "Deadlines", "A row holds its next deadline only. The full list of dates is the Calendar "
         "of the corporate register."),
        ("How to read", "Secrets and inventions", "A name and a place, never the content. An invention not yet "
         "filed is a working title."),
        ("Words", "Timing", "overdue: the date has passed · due soon: inside the deadline window · later"),
        ("Words", "Reading", "in order: the count is zero · watch: look at it this month · act: needs a decision now"),
        ("Words", "Covers it", "yes: a signed assignment covers this work and this period · partly: some work, "
         "some period or some right is outside it · no: the agreement does not transfer it · not found: no "
         "signed copy"),
        ("Words", "Risk", "none: nothing asked beyond a notice · watch: an obligation to keep meeting · fix: "
         "the way we use it breaks the licence, or no licence was found"),
    ]
    for t in tabs:
        write_table(sheets[t.tab], t, rows[t.tab])
    for t in tabs:
        extra.append(("Tabs", f"{t.tab}: rows counted", str(t.limit)))
    write_notes(sheets[TAB_NOTES], wb, settings, tabs, extra, cfg)
    book = dict(tables=T, rows=rows, names=names)
    write_dashboard(sheets[TAB_DASH], T, book)
    wb.properties.creator = SCRIPT
    wb.properties.title = f"IP register: {cfg['subject']}"
    wb.properties.created = wb.properties.modified = dt.datetime.combine(cfg["date"], dt.time(0, 0))
    wb.active = 0
    return wb, book


def make(out, subject="the company", data=None, date=None, as_of=None, window=90, force=False):
    subject = (subject or "").strip()
    if not subject:
        raise BuildError("--subject cannot be empty")
    if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= 730:
        raise BuildError("--window is a number of days between 1 and 730")
    check_out(out, force)
    cfg = dict(subject=subject, date=date or dt.date.today(), as_of=as_of, window=window)
    wb, book = build(cfg, data)
    save(wb, out, dt.datetime.combine(cfg["date"], dt.time(0, 0)))
    book["cfg"] = cfg
    return book


# ---- selftest ------------------------------------------------------------------------------------

SAMPLE_AS_OF = dt.date(2027, 1, 15)
SAMPLE = {
    "Assets": [
        {"Asset": "Product name A", "Kind": "mark", "Used in": "Product A", "Status": "registered",
         "Owner entity": "Company A", "Priority": "later"},
        {"Asset": "Product name B", "Kind": "mark", "Used in": "Product B", "Status": "unprotected",
         "Priority": "now", "Next step": "Clearance, then the filing brief", "Due": "2027-02-01"},
        {"Asset": "Logo A", "Kind": "mark", "Status": "filed"},
        {"Asset": "Method A", "Kind": "invention", "Status": "filed"},
        {"Asset": "Method B", "Kind": "invention", "Status": "unprotected", "Decision": "to decide"},
        {"Asset": "Platform code", "Kind": "software", "Status": "protected",
         "How protected": "copyright, assignments complete, source kept secret"},
        {"Asset": "Mobile app code", "Kind": "software", "Status": "unprotected",
         "How protected": "assignment from the agency not found"},
        {"Asset": "Main domain", "Kind": "domain", "Status": "registered"},
        {"Asset": "Old domain", "Kind": "domain", "Status": "lapsed"},
        {"Asset": "Pricing rules", "Kind": "know-how", "Status": "protected"},
        {"Asset": "Mapping library", "Kind": "licensed in", "Status": "protected"},
        {"Asset": "=Injected()", "Kind": "content", "Status": "unprotected"},
    ],
    "Marks": [
        {"Sign": "Product name A", "Type": "word", "Jurisdiction": "Country A", "Status": "registered",
         "Next deadline": "2027-03-01", "What is due": "renewal", "URL": "https://example.com/mark-a"},
        {"Sign": "Product name A", "Type": "word", "Jurisdiction": "Region B", "Status": "filed",
         "Next deadline": "2027-01-05", "What is due": "end of the opposition period"},
        {"Sign": "Logo A", "Type": "figurative", "Jurisdiction": "Country A", "Status": "filed",
         "Next deadline": "2027-09-30", "What is due": "extension abroad inside the priority period"},
        {"Sign": "Product name B", "Type": "word", "Jurisdiction": "Country A", "Status": "not filed"},
        {"Sign": "Old name", "Type": "word", "Jurisdiction": "Country A", "Status": "lapsed",
         "Next deadline": "2026-06-01", "What is due": "renewal"},
        {"Sign": "Main domain", "Type": "domain", "Jurisdiction": "worldwide", "Status": "registered",
         "Next deadline": "2027-03-01", "What is due": "renewal"},
    ],
    "Patents": [
        {"Title": "Method A", "Family": "Family 1", "Jurisdiction": "Country A", "Route": "national",
         "Status": "filed", "Priority date": "2026-05-10", "Next deadline": "2027-05-10",
         "What is due": "filing abroad inside the priority period", "Inventors assigned": "partly"},
        {"Title": "Method B", "Status": "disclosure", "Inventors assigned": "no"},
        {"Title": "Method C", "Status": "kept secret", "Next deadline": "2026-12-01"},
        {"Title": "Method D", "Jurisdiction": "Region B", "Route": "regional", "Status": "granted",
         "Next deadline": "2027-02-20", "What is due": "renewal fee", "Inventors assigned": "yes",
         "URL": "https://example.com/patent-d"},
    ],
    "Open source": [
        {"Component": "Component 1", "Version": "1.0", "Licence": "Licence P", "Family": "permissive",
         "How used": "shipped to users", "Risk": "none"},
        {"Component": "Component 2", "Version": "2.3", "Licence": "Licence P", "Family": "permissive",
         "How used": "shipped to users", "Risk": "none"},
        {"Component": "Component 3", "Version": "0.9", "Licence": "Licence W", "Family": "weak copyleft",
         "How used": "shipped to users", "Modified": "no", "Risk": "watch"},
        {"Component": "Component 4", "Version": "4.1", "Licence": "Licence S", "Family": "strong copyleft",
         "How used": "shipped to users", "Modified": "yes", "Risk": "fix", "Action": "replace",
         "Due": "2027-02-15"},
        {"Component": "Component 5", "Version": "3.0", "Licence": "Licence N", "Family": "network copyleft",
         "How used": "served over a network", "Risk": "fix", "Action": "isolate or buy the commercial licence",
         "URL": "https://example.com/component-5"},
        {"Component": "Component 6", "Version": "0.1", "Family": "none found", "How used": "internal",
         "Risk": "fix", "Action": "ask the author, or remove"},
        {"Component": "Component 7", "Version": "7.0", "Licence": "Licence S", "Family": "strong copyleft",
         "How used": "build only", "Risk": "none"},
    ],
    "Secrets": [
        {"Secret": "Secret 1", "Category": "algorithm", "Owner": "Head of engineering",
         "Next review": "2026-12-15", "Status": "protected"},
        {"Secret": "Secret 2", "Category": "data", "Next review": "2027-06-30", "Status": "gaps"},
        {"Secret": "Secret 3", "Category": "commercial", "Status": "exposed"},
    ],
    "Chain of title": [
        {"Creator": "Founder 1", "Relationship": "founder before incorporation",
         "What they created": "first version of the platform", "Covers it": "no", "Severity": "high",
         "Status": "gap", "Closing document": "assignment of work made before incorporation",
         "Due": "2027-02-01"},
        {"Creator": "Founder 2", "Relationship": "founder", "Covers it": "yes", "Status": "complete",
         "Signed on": "2026-03-01", "URL": "https://example.com/assignment-founder-2"},
        {"Creator": "Employee 1", "Relationship": "employee", "Covers it": "yes", "Status": "complete"},
        {"Creator": "Employee 2", "Relationship": "employee", "Covers it": "partly", "Severity": "medium",
         "Status": "gap", "Closing document": "confirmatory assignment"},
        {"Creator": "Consultant 1", "Relationship": "consultant", "Covers it": "not found", "Severity": "high",
         "Status": "gap", "Closing document": "confirmatory assignment"},
        {"Creator": "Agency A", "Relationship": "agency", "Covers it": "partly", "Severity": "low",
         "Status": "gap", "Closing document": "proof of payment and assignment"},
        {"Creator": "Intern 1", "Relationship": "intern", "Covers it": "no", "Severity": "medium",
         "Status": "in progress", "Closing document": "assignment"},
        {"Creator": "Advisor 1", "Relationship": "advisor", "Covers it": "yes", "Status": "complete"},
    ],
}


def expected(sample, as_of, window):
    """The opening tab's numbers, counted here from the sample rows."""
    def days(row, key, dead=()):
        if not row.get(key) or row.get("Status") in dead:
            return None
        return (dt.datetime.strptime(row[key], "%Y-%m-%d").date() - as_of).days

    def word(d):
        return None if d is None else "overdue" if d < 0 else "due soon" if d <= window else "later"

    out = {"own": {}, "chain": {}, "oss": {}}
    for k in KINDS:
        for s in ASSET_STATUS:
            out["own"][(k, s)] = sum(1 for r in sample["Assets"] if r.get("Kind") == k and r.get("Status") == s)
    m_days = [days(r, "Next deadline", ("lapsed", "refused")) for r in sample["Marks"]]
    p_days = [days(r, "Next deadline", ("lapsed", "abandoned", "kept secret")) for r in sample["Patents"]]
    s_days = [days(r, "Next review") for r in sample["Secrets"]]
    out["deadlines"] = {(tab, w): sum(1 for d in ds if word(d) == w)
                        for tab, ds in (("Signs", m_days), ("Patents", p_days))
                        for w in ("overdue", "due soon", "later")}

    def ranked(rows, ds, key):
        order = sorted((d, i) for i, d in enumerate(ds) if d is not None)
        return [rows[i][key] for _d, i in order]

    out["signs"] = ranked(sample["Marks"], m_days, "Sign")
    out["sign_where"] = ranked(sample["Marks"], m_days, "Jurisdiction")
    out["patents"] = ranked(sample["Patents"], p_days, "Title")
    title = sample["Chain of title"]
    rank = {"high": 0, "medium": 1}
    gaps = sorted((rank.get(r.get("Severity"), 2), i) for i, r in enumerate(title) if r.get("Status") == "gap")
    out["gaps"] = [title[i]["Creator"] for _s, i in gaps]
    for rel in RELATIONS:
        for st in TITLE_STATUS:
            out["chain"][(rel, st)] = sum(1 for r in title if r.get("Relationship") == rel and r.get("Status") == st)
    comp = sample["Open source"]
    out["fix"] = [r["Component"] for r in comp if r.get("Risk") == "fix"]
    for fam in FAMILIES:
        for risk in RISKS:
            out["oss"][(fam, risk)] = sum(1 for r in comp if r.get("Family") == fam and r.get("Risk") == risk)
    a_status = [r.get("Status") for r in sample["Assets"]]
    out["need"] = {
        "Assets unprotected or lapsed": a_status.count("unprotected") + a_status.count("lapsed"),
        "Deadlines overdue": sum(1 for d in m_days + p_days if word(d) == "overdue"),
        "Deadlines due soon": sum(1 for d in m_days + p_days if word(d) == "due soon"),
        "Signs in use, not filed": sum(1 for r in sample["Marks"] if r.get("Status") == "not filed"),
        "Patents, inventors not fully assigned":
            sum(1 for r in sample["Patents"] if r.get("Inventors assigned") in ("no", "partly")),
        "Chain of title gaps, high":
            sum(1 for r in title if r.get("Status") == "gap" and r.get("Severity") == "high"),
        "Chain of title gaps, all": sum(1 for r in title if r.get("Status") == "gap"),
        "Open source to fix": len(out["fix"]),
        "Open source, no licence found": sum(1 for r in comp if r.get("Family") == "none found"),
        "Secrets with gaps or exposed":
            sum(1 for r in sample["Secrets"] if r.get("Status") in ("gaps", "exposed")),
        "Secret reviews overdue": sum(1 for d in s_days if word(d) == "overdue"),
    }
    out["secrets"] = {st: sum(1 for r in sample["Secrets"] if r.get("Status") == st) for st in SECRET_STATUS}
    return out


def check_values(path, book, ck, tag, work, exp):
    """Recalculate with LibreOffice and compare the opening tab with the counts made in Python."""
    wb = load_workbook(recalculate(path, os.path.join(work, "calc-" + tag)), data_only=True)
    no_errors(wb, ck, tag)
    d = wb[TAB_DASH]
    mid = book["mid"]
    for key, where in (("own", book["own"]), ("deadlines", book["deadlines"]), ("chain", book["chain"]),
                       ("oss", book["oss"])):
        for cell, value in exp[key].items():
            ck.same(d[where[cell]].value, value, f"{tag}: {key} {cell}")
    n_assets = len(book["rows"]["Assets"])
    ck.same(d[book["own"][("Total", "Total")]].value, n_assets, f"{tag}: total assets")
    for label, value in exp["need"].items():
        ck.same(d[book["need"][label]].value, value, f"{tag}: needs you, {label}")
        reading = d.cell(row=d[book["need"][label]].row, column=d[book["need"][label]].column + 1).value
        ck.ok((reading == "in order") == (value == 0), f"{tag}: reading of {label} is {reading}")
    for st, value in exp["secrets"].items():
        ck.same(d[book["secrets"][(st, "Count")]].value, value, f"{tag}: secrets {st}")

    def column(rows, offset=0):
        return [d.cell(row=r, column=mid + offset).value for r in rows]

    def padded(values, k, none):
        values = list(values[:k]) + [None] * (k - len(values[:k]))
        return [none if (i == 0 and v is None) else v for i, v in enumerate(values)]

    ck.same(column(book["signs"]), padded(exp["signs"], 5, "no dated deadline"), f"{tag}: next for signs")
    ck.same(column(book["signs"], 1), padded(exp["sign_where"], 5, None), f"{tag}: next for signs, where")
    ck.same(column(book["patents"]), padded(exp["patents"], 5, "no dated deadline"), f"{tag}: next for patents")
    ck.same(column(book["gap_rows"]), padded(exp["gaps"], 5, "no gap"), f"{tag}: gaps to close first")
    ck.same(column(book["fix_rows"]), padded(exp["fix"], 4, "nothing to fix"), f"{tag}: components to fix")
    first_date = d.cell(row=book["signs"][0], column=mid + 3).value
    ck.ok(isinstance(first_date, (dt.datetime, dt.date)) or (not exp["signs"] and first_date is None),
          f"{tag}: the first deadline is a date, got {first_date!r}")
    state = d["A1"].value or ""
    ck.ok(state.startswith("IP register of ") and f"Assets: {n_assets}," in state,
          f"{tag}: state line reads {state!r}")
    if n_assets:
        assets = wb["Assets"]
        ck.ok(any(assets.cell(row=r, column=1).value == "=Injected()" for r in range(2, 20)),
              f"{tag}: a value starting with = stayed text")
        ck.same(wb["Marks"]["Q2"].value, "register", f"{tag}: the link shows its word")
        ck.same(wb["Marks"]["Q3"].value in (None, ""), True, f"{tag}: no link without an address")
    return d


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="ip-register-selftest-")
    os.makedirs(work, exist_ok=True)
    date = dt.date(2027, 1, 4)
    lines = []
    if with_recalc and not find_office():
        print("LibreOffice is not installed: the recalculation is skipped, structure checks only.")
        with_recalc = False
    try:
        tabs = tables()
        names = [TAB_DASH] + [t.tab for t in tabs] + [TAB_NOTES]
        empty = dict(own={(k, s): 0 for k in KINDS for s in ASSET_STATUS},
                     chain={(r, s): 0 for r in RELATIONS for s in TITLE_STATUS},
                     oss={(f, r): 0 for f in FAMILIES for r in RISKS})
        for tag, data in (("empty", None), ("sample", SAMPLE)):
            path = os.path.join(work, f"ip-register-{tag}.xlsx")
            book = make(path, subject="Company A", data=json.loads(json.dumps(data)) if data else None,
                        date=date, as_of=SAMPLE_AS_OF, force=True)
            check_structure(path, names, tabs, TAB_DASH, ck, tag)
            exp = expected(data or {k: [] for k in SAMPLE}, SAMPLE_AS_OF, 90)
            if data is None:
                ck.ok(exp["own"] == empty["own"] and not exp["signs"], f"{tag}: nothing counted")
            line = (f"{tag}: {sum(exp['own'].values())} assets, needs you "
                    f"{sum(1 for v in exp['need'].values() if v)} of {len(exp['need'])} lines (Python)")
            if with_recalc:
                d = check_values(path, book, ck, tag, work, exp)
                line += f"; LibreOffice state line: {d['A1'].value}"
            lines.append(line)

        a, b = os.path.join(work, "same-a.xlsx"), os.path.join(work, "same-b.xlsx")
        make(a, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        make(b, data=json.loads(json.dumps(SAMPLE)), date=date, force=True)
        digest = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (a, b)]
        ck.ok(digest[0] == digest[1], "two builds with the same arguments differ")
        live = load_workbook(a)
        ck.ok(live[TAB_NOTES]["C3"].value == "=TODAY()", "As of is today when no date is fixed")
        try:
            make(a, date=date)
            ck.ok(False, "an existing file was replaced without --force")
        except BuildError:
            ck.ok(True, "")
        # Update in place: a plan first, then the same file with three rows changed or added.
        patch = {"Assets": [{"Asset": "Product name B", "Status": "filed", "Next step": ""},
                            {"Asset": "New design", "Kind": "design", "Status": "unprotected"}],
                 "Marks": [{"Sign": "Product name B", "Jurisdiction": "Country A", "Status": "filed",
                            "Filed on": "2027-01-14", "Next deadline": "2027-07-14",
                            "What is due": "extension abroad inside the priority period"}],
                 "Chain of title": [{"Creator": "Consultant 1", "What they created": "", "Covers it": "yes",
                                     "Status": "complete", "Signed on": "2027-01-12"}]}
        upd = os.path.join(work, "ip-register-updated.xlsx")
        book = make(upd, subject="Company A", data=json.loads(json.dumps(SAMPLE)), date=date,
                    as_of=SAMPLE_AS_OF, force=True)
        before = hashlib.sha256(open(upd, "rb").read()).hexdigest()
        plan = update(upd, tabs, json.loads(json.dumps(patch)))
        ck.same(len(plan), 10, "update plan: one new row and nine changed cells")
        ck.ok(before == hashlib.sha256(open(upd, "rb").read()).hexdigest(), "a plan without --write wrote")
        update(upd, tabs, json.loads(json.dumps(patch)), write=True, date=date)
        ck.same(update(upd, tabs, json.loads(json.dumps(patch))), [], "a second update finds nothing to change")
        check_structure(upd, names, tabs, TAB_DASH, ck, "updated")
        after = merged(tabs, SAMPLE, patch)
        book["rows"] = {t.tab: clean_rows(t, after.get(t.tab, [])) for t in tabs}
        exp = expected(after, SAMPLE_AS_OF, 90)
        line = (f"updated: {sum(exp['own'].values())} assets, "
                f"{exp['need']['Chain of title gaps, all']} chain of title gaps (Python)")
        if with_recalc:
            d = check_values(upd, book, ck, "updated", work, exp)
            line += f"; LibreOffice state line: {d['A1'].value}"
        lines.append(line)
        for bad in ({"Marks": [{"Sign": "A", "Timing": "overdue"}]}, {"Nope": []},
                    {"Assets": [{"Asset": "A", "Status": "fine"}]}):
            try:
                update(upd, tabs, bad)
                ck.ok(False, f"update accepted {str(bad)[:60]}")
            except BuildError:
                ck.ok(True, "")
        try:
            update(os.path.join(work, "missing.xlsx"), tabs, patch)
            ck.ok(False, "update of a missing file")
        except BuildError:
            ck.ok(True, "")

        bad_sets = (
            {"Nope": []},
            {"Assets": [{"Asset": "A", "Kind": "something else"}]},
            {"Assets": [{"Kind": "mark"}]},
            {"Assets": [{"Asset": "A", "Due": "01/02/2027"}]},
            {"Assets": [{"Asset": "A", "Colour": "red"}]},
            {"Marks": [{"Sign": "A", "Days left": 3}]},
            {"Marks": [{"Sign": "A", "URL": "javascript:alert(1)"}]},
            {"Marks": [{"Sign": "A", "URL": 'https://example.com/"&A1&"'}]},
            {"Patents": [{"Title": str(i)} for i in range(101)]},
        )
        for bad in bad_sets:
            try:
                build(dict(subject="x", date=date, as_of=None, window=90), bad)
                ck.ok(False, f"bad data accepted: {str(bad)[:80]}")
            except BuildError:
                ck.ok(True, "")
        ck.ok(set(template(tabs)) == {t.tab for t in tabs}, "the template lists every tab")
        ck.ok("Order" not in template(tabs)["Marks"][0], "the template leaves computed columns out")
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
        description="Build the IP register workbook: IP at a glance, Assets, Marks, Patents, Open source, "
                    "Secrets, Chain of title, Notes. One table per tab; the opening tab is formulas only.",
        epilog="With no --data the register is empty. An existing register is updated with --update, "
               "never rebuilt.")
    p.add_argument("--out", metavar="PATH.xlsx", help="the workbook to write")
    p.add_argument("--subject", default="the company", help='whose register it is (default "the company")')
    p.add_argument("--data", metavar="FILE.json", help="JSON of tab name to rows; see --template")
    p.add_argument("--date", metavar="YYYY-MM-DD", help="build date written in the workbook (default today)")
    p.add_argument("--as-of", metavar="YYYY-MM-DD", dest="as_of",
                   help="fix the day deadlines are counted from, for a dated copy (default: TODAY())")
    p.add_argument("--window", type=int, default=90, metavar="DAYS",
                   help="a deadline inside this many days reads due soon (default 90)")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--update", metavar="PATH.xlsx",
                   help="write the rows of --data into this existing register; prints the plan")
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
        book = make(args.out, subject=args.subject, data=data,
                    date=parse_day(args.date, "--date") if args.date else None,
                    as_of=parse_day(args.as_of, "--as-of") if args.as_of else None,
                    window=args.window, force=args.force)
        counts = ", ".join(f"{tab} {len(rows)}" for tab, rows in book["rows"].items())
        print(f"wrote {args.out}: IP register of {book['cfg']['subject']}, rows: {counts}")
        return 0
    except BuildError as exc:
        sys.stderr.write(f"{SCRIPT}: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
