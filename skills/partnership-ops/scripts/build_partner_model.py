#!/usr/bin/env python3
"""Build the revenue model workbook of one partner deal.

    python3 build_partner_model.py --type referral --out partner-a-model.xlsx --partner "Partner A"
    python3 build_partner_model.py --type widget   --out model.xlsx --currency EUR --start 2027-Q1 --quarters 8
    python3 build_partner_model.py --type resale   --out model.xlsx --inputs inputs.json
    python3 build_partner_model.py --type resale   --template          # the JSON of inputs to fill, on stdout
    python3 build_partner_model.py --selftest                           # structure checks, no office suite needed
    python3 build_partner_model.py --selftest --recalc                  # plus a LibreOffice recalculation, where installed

Three deal types:
  referral  we send users to the partner and earn a commission (a rate on order value, a fixed fee per
            new customer, or both)
  widget    the partner's product is embedded in ours and we earn a share of the partner's revenue or margin
            on the volume through the widget
  resale    we buy from the partner and sell under our price: cost, markup, price, margin, with a Pricing tab

Tabs, in this order: Deal at a glance, Inputs, Scenarios, Model, Pricing (resale only), Actuals, Notes.

Every driver is typed once, on Inputs (yellow cells), with its source and its status: confirmed, to document
or assumed. Low and High are multipliers on Scenarios. Model, Pricing and the opening tab are formulas only:
no revenue number is typed anywhere. For a resale deal the markup is one cell, the named range Markup.

With no --inputs file the script writes placeholder values marked assumed, so the model computes and the
opening tab shows how many inputs are still assumed. They are placeholders, not market figures.

--inputs is a JSON object of input key (see --template) to {"value", "source", "status"}, with optional
"note" and "url". Rates are fractions: 0.02 for 2%. Two optional keys:
  "scenarios":   {"volume": {"low": 0.7, "high": 1.3, "why_low": "...", "why_high": "..."}, ...}
  "comparables": [{"offer", "price", "unit", "source", "url", "date_read", "status"}, ...]   (resale)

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
    from openpyxl.chart import LineChart, Reference
    from openpyxl.chart.marker import Marker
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
    from openpyxl.worksheet.hyperlink import Hyperlink
    from openpyxl.worksheet.properties import PageSetupProperties
except ImportError:  # pragma: no cover
    sys.stderr.write("build_partner_model.py needs openpyxl: pip install openpyxl\n")
    sys.exit(2)

VERSION = "1.0.0"

DEAL_TYPES = ("referral", "widget", "resale")
SCENARIOS = ("Low", "Base", "High")
STATUSES = ("confirmed", "to document", "assumed")
READINGS = ("on plan", "watch", "review")
NO_DATA = "no data yet"

TAB_DASH, TAB_INPUTS, TAB_SCEN, TAB_MODEL = "Deal at a glance", "Inputs", "Scenarios", "Model"
TAB_PRICING, TAB_ACTUALS, TAB_NOTES = "Pricing", "Actuals", "Notes"

# House look (standards/print-and-build.md, workbooks).
FONT_NAME, FONT_SIZE = "Arial", 10
C_TEXT, C_HEADER, C_BAND, C_INPUT, C_LINK = "000000", "E3E8EF", "F7F9FB", "FFF2CC", "1155CC"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
STATUS_TONE = {"confirmed": "green", "to document": "amber", "assumed": "red"}
READING_TONE = {"on plan": "green", "watch": "amber", "review": "red"}

FMT = {"count": "#,##0", "rate": "0.0%", "money": "#,##0.00", "int": "0", "num": "0.00"}
FMT_AMOUNT, FMT_PCT, FMT_DATE = "#,##0", "0.0%", "yyyy-mm-dd"

COMPARABLE_SLOTS = 12
PLACEHOLDER_NOTE = "Placeholder written by the script, not a real figure."
FORBIDDEN_FUNCTIONS = ("FILTER", "LET", "XLOOKUP", "XMATCH", "SEQUENCE", "UNIQUE", "SORT", "SORTBY",
                       "LAMBDA", "TEXTJOIN", "IFS", "SWITCH", "ARRAYFORMULA", "QUERY")


class ModelError(Exception):
    """A problem with the arguments or the inputs file, reported without a traceback."""


# --------------------------------------------------------------------------------------------------
# What each deal type needs
# --------------------------------------------------------------------------------------------------

def input_specs(deal_type, cur):
    """One dict per input: key, label, placeholder value, unit, kind, where it comes from, note."""
    ramp = [
        dict(key="ramp_start", label="Ramp: share of full volume in quarter 1", value=0.25, kind="rate",
             unit="% of full volume", origin="our launch plan",
             note="Volume grows in a straight line from this share to full volume."),
        dict(key="ramp_quarters", label="Ramp: quarter that reaches full volume", value=4, kind="int",
             unit="quarter number", origin="our launch plan",
             note="1 means full volume from the first quarter."),
    ]
    review = [
        dict(key="variance_watch", label="Variance read as on plan, up to", value=0.10, kind="rate",
             unit="% of the Base forecast", origin="Finance",
             note="House default. An actual inside this band reads on plan on Actuals."),
        dict(key="variance_review", label="Variance that triggers a review, beyond", value=0.25, kind="rate",
             unit="% of the Base forecast", origin="Finance",
             note="House default. Between the two bands the quarter reads watch, beyond this one review."),
    ]
    if deal_type == "referral":
        rows = [
            dict(key="users", label="Users reaching the offer per quarter", value=10000, kind="count",
                 unit="users per quarter", origin="our analytics",
                 note="Users who see the partner's offer in our product in one quarter, at full volume."),
            dict(key="conversion_rate", label="Conversion rate to an order", value=0.02, kind="rate",
                 unit="% of users reaching the offer", origin="the partner's own data",
                 note="Share of those users who become a customer of the partner. A first test of ours "
                      "replaces the partner's figure as soon as it exists."),
            dict(key="order_value", label="Average order value", value=100, kind="money",
                 unit=f"{cur} per order", origin="the partner's own data",
                 note="The base the commission applies to. Where the terms pay on the partner's net "
                      "revenue, enter the net value."),
            dict(key="commission_rate", label="Commission rate", value=0.10, kind="rate",
                 unit="% of order value", origin="the terms sheet",
                 note="Zero where the deal pays a fixed fee only."),
            dict(key="fee_per_conversion", label="Fixed fee per new customer", value=0, kind="money",
                 unit=f"{cur} per new customer", origin="the terms sheet",
                 note="Zero where the deal pays a commission only."),
            dict(key="repeat_rate", label="Repeat rate of orders", value=0.20, kind="rate",
                 unit="% of last quarter's orders", origin="the partner's own data",
                 note="Orders that come again the next quarter and still pay commission. Zero where "
                      "only the first order pays."),
        ]
    elif deal_type == "widget":
        rows = [
            dict(key="users", label="Users reaching the widget per quarter", value=10000, kind="count",
                 unit="users per quarter", origin="our analytics",
                 note="Users who see the embedded product in one quarter, at full volume."),
            dict(key="adoption_rate", label="Adoption rate of the widget", value=0.05, kind="rate",
                 unit="% of users reaching the widget", origin="our analytics",
                 note="Share of those users who start using the widget. The partner's figure for "
                      "comparable embeds until our own test exists."),
            dict(key="partner_revenue_per_user", label="Partner revenue per active user per quarter",
                 value=50, kind="money", unit=f"{cur} per user per quarter",
                 origin="the partner's own data",
                 note="What the partner earns from one active widget user in one quarter."),
            dict(key="revenue_share", label="Our share", value=0.20, kind="rate",
                 unit="% of the share base", origin="the terms sheet",
                 note="The rate the terms give us on the share base."),
            dict(key="share_base", label="Share base, as part of partner revenue", value=1.0, kind="rate",
                 unit="% of partner revenue", origin="the terms sheet",
                 note="100% where the share is on revenue. The partner's margin rate where the share "
                      "is on margin."),
            dict(key="churn_rate", label="Churn of active widget users", value=0.10, kind="rate",
                 unit="% of last quarter's active users", origin="the partner's own data",
                 note="Active users who stop using the widget each quarter."),
        ]
    else:
        rows = [
            dict(key="users", label="Users reaching the offer per quarter", value=10000, kind="count",
                 unit="users per quarter", origin="our analytics",
                 note="Users who see the resold offer in one quarter, at full volume."),
            dict(key="conversion_rate", label="Conversion rate to a purchase", value=0.02, kind="rate",
                 unit="% of users reaching the offer", origin="our analytics",
                 note="Share of those users who buy for the first time."),
            dict(key="units_per_buyer", label="Units per active buyer per quarter", value=1, kind="num",
                 unit="units per buyer per quarter", origin="our analytics",
                 note="Units one active buyer buys in one quarter."),
            dict(key="repeat_rate", label="Repeat rate of buyers", value=0.30, kind="rate",
                 unit="% of last quarter's active buyers", origin="our analytics",
                 note="Buyers who buy again the next quarter."),
            dict(key="unit_cost", label="Unit cost from the partner", value=10, kind="money",
                 unit=f"{cur} per unit", origin="the terms sheet",
                 note="What we pay the partner per unit, from the price list or the supply terms."),
            dict(key="markup", label="Markup on unit cost", value=0.40, kind="rate",
                 unit="% of unit cost", origin="our pricing decision",
                 note="The one cell to change (named range Markup). Our price, the margin and the "
                      "revenue follow. Set it after the pricing analysis."),
            dict(key="payment_cost_rate", label="Payment cost", value=0.03, kind="rate",
                 unit="% of our price", origin="our payment provider's terms",
                 note="Card and payment fees on what the customer pays."),
            dict(key="other_cost_per_unit", label="Other variable cost per unit", value=0.50, kind="money",
                 unit=f"{cur} per unit", origin="Finance",
                 note="Support, delivery, refunds and fraud, per unit sold."),
        ]
    return rows + ramp + review


def scenario_specs(deal_type):
    """The drivers that vary between Low, Base and High."""
    labels = {
        "referral": ("Volume: users reaching the offer", "Conversion rate to an order", "Average order value"),
        "widget": ("Volume: users reaching the widget", "Adoption rate of the widget",
                   "Partner revenue per active user"),
        "resale": ("Volume: users reaching the offer", "Conversion rate to a purchase",
                   "Units per active buyer"),
    }[deal_type]
    defaults = ((0.7, 1.3), (0.8, 1.2), (0.9, 1.1))
    out = []
    for key, label, (low, high) in zip(("volume", "conversion", "value"), labels, defaults):
        out.append(dict(
            key=key, label=label, low=low, high=high,
            why_low="Assumed range, placeholder. Replace with what would make it this low.",
            why_high="Assumed range, placeholder. Replace with what would make it this high."))
    return out


def model_lines(deal_type, cur):
    """The rows of one scenario on Model. `f` builds the formula of one quarter from a context."""
    def ramp(c):
        n, s = c.inp("ramp_quarters"), c.inp("ramp_start")
        return f"=IF({c.q}>={n},1,{s}+(1-{s})*({c.q}-1)/({n}-1))"

    def reach(c):
        return f"={c.inp('users')}*{c.mult('volume')}*{c.this('ramp')}"

    def chain(keep):
        def f(c):
            return f"={c.this('new')}" if c.first else f"={c.this('new')}+{c.prev('active')}*{keep(c)}"
        return f

    ramp_line = dict(key="ramp", label="Ramp", unit="% of full volume", agg=None, fmt="0%", f=ramp)
    if deal_type == "referral":
        return [
            ramp_line,
            dict(key="reach", label="Users reaching the offer", unit="users", agg="sum", fmt=FMT_AMOUNT, f=reach),
            dict(key="new", label="New customers", unit="customers", agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('reach')}*{c.inp('conversion_rate')}*{c.mult('conversion')}"),
            dict(key="active", label="Orders, new and repeat", unit="orders", agg="sum", fmt=FMT_AMOUNT,
                 f=chain(lambda c: c.inp("repeat_rate"))),
            dict(key="gross", label="Order value at the partner", unit=cur, agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('active')}*{c.inp('order_value')}*{c.mult('value')}"),
            dict(key="revenue", label="Revenue to us", unit=cur, agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('gross')}*{c.inp('commission_rate')}"
                             f"+{c.this('new')}*{c.inp('fee_per_conversion')}"),
        ]
    if deal_type == "widget":
        return [
            ramp_line,
            dict(key="reach", label="Users reaching the widget", unit="users", agg="sum", fmt=FMT_AMOUNT, f=reach),
            dict(key="new", label="New widget users", unit="users", agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('reach')}*{c.inp('adoption_rate')}*{c.mult('conversion')}"),
            dict(key="active", label="Active widget users", unit="users (year: average)", agg="avg",
                 fmt=FMT_AMOUNT, f=chain(lambda c: f"(1-{c.inp('churn_rate')})")),
            dict(key="gross", label="Partner revenue through the widget", unit=cur, agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('active')}*{c.inp('partner_revenue_per_user')}*{c.mult('value')}"),
            dict(key="base", label="Share base", unit=cur, agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('gross')}*{c.inp('share_base')}"),
            dict(key="revenue", label="Revenue to us", unit=cur, agg="sum", fmt=FMT_AMOUNT,
                 f=lambda c: f"={c.this('base')}*{c.inp('revenue_share')}"),
        ]
    return [
        ramp_line,
        dict(key="reach", label="Users reaching the offer", unit="users", agg="sum", fmt=FMT_AMOUNT, f=reach),
        dict(key="new", label="New buyers", unit="buyers", agg="sum", fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('reach')}*{c.inp('conversion_rate')}*{c.mult('conversion')}"),
        dict(key="active", label="Active buyers", unit="buyers (year: average)", agg="avg", fmt=FMT_AMOUNT,
             f=chain(lambda c: c.inp("repeat_rate"))),
        dict(key="units", label="Units sold", unit="units", agg="sum", fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('active')}*{c.inp('units_per_buyer')}*{c.mult('value')}"),
        dict(key="revenue", label="Revenue to us (our sales)", unit=cur, agg="sum", fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('units')}*OurPrice"),
        dict(key="cogs", label="Cost paid to the partner", unit=cur, agg="sum", fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('units')}*UnitCost"),
        dict(key="gross_margin", label="Gross margin", unit=cur, agg="sum", fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('revenue')}-{c.this('cogs')}"),
        dict(key="variable_costs", label="Payment and other variable costs", unit=cur, agg="sum",
             fmt=FMT_AMOUNT,
             f=lambda c: f"={c.this('revenue')}*{c.inp('payment_cost_rate')}"
                         f"+{c.this('units')}*{c.inp('other_cost_per_unit')}"),
        dict(key="contribution", label="Contribution after variable costs", unit=cur, agg="sum",
             fmt=FMT_AMOUNT, f=lambda c: f"={c.this('gross_margin')}-{c.this('variable_costs')}"),
    ]


VOLUME_LABEL = {"referral": "orders", "widget": "active widget users", "resale": "units sold"}
VOLUME_LINE = {"referral": "active", "widget": "active", "resale": "units"}


def default_comparables(cur):
    """Three placeholder rows so the Pricing formulas compute. Marked assumed: not market figures."""
    return [dict(offer=f"Comparable offer {n} (placeholder)", price=p, unit=f"{cur} per unit",
                 source="Placeholder. To read from the offer's own public price page.", url=None,
                 date_read=None, status="assumed")
            for n, p in (("A", 12.0), ("B", 15.0), ("C", 19.0))]


# --------------------------------------------------------------------------------------------------
# Arguments and inputs
# --------------------------------------------------------------------------------------------------

def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ModelError(f"{what}: the value must be a number, got {value!r}")
    return value


def _check_value(spec, value):
    what = f"input '{spec['key']}'"
    _number(value, what)
    if value < 0:
        raise ModelError(f"{what}: the value cannot be negative")
    if spec["kind"] == "rate" and spec["key"] != "markup" and value > 1:
        raise ModelError(f"{what}: a rate is a fraction between 0 and 1 (0.02 for 2%), got {value}")
    if spec["kind"] == "int" and (int(value) != value or value < 1):
        raise ModelError(f"{what}: a whole number of 1 or more is expected, got {value}")
    return int(value) if spec["kind"] == "int" else value


def _check_date(text, what):
    try:
        return dt.date.fromisoformat(str(text))
    except ValueError:
        raise ModelError(f"{what}: a date is written YYYY-MM-DD, got {text!r}")


def _check_url(url, what):
    if url in (None, ""):
        return None
    if not isinstance(url, str) or not re.match(r"^https?://\S+$", url):
        raise ModelError(f"{what}: a url starts with http:// or https://, got {url!r}")
    return url


def _check_status(status, source, what):
    if status is None:
        return "to document" if source else "assumed"
    if status not in STATUSES:
        raise ModelError(f"{what}: status is one of {', '.join(STATUSES)}, got {status!r}")
    if status != "assumed" and not source:
        raise ModelError(f"{what}: status '{status}' needs a source (who, channel, date or contract clause)")
    return status


def resolve_inputs(deal_type, cur, data=None):
    """Merge the inputs file over the placeholders. Returns (inputs, scenarios, comparables)."""
    specs = input_specs(deal_type, cur)
    scen = scenario_specs(deal_type)
    comps = default_comparables(cur) if deal_type == "resale" else []
    for s in specs:
        s.update(source=f"Placeholder. To get from {s['origin']}.", status="assumed", url=None)
    data = dict(data or {})
    if not isinstance(data, dict):
        raise ModelError("the inputs file must hold one JSON object")

    by_name = {}
    for s in specs:
        by_name[s["key"].lower()] = s
        by_name[s["label"].lower()] = s

    extra_scen = data.pop("scenarios", None)
    extra_comps = data.pop("comparables", None)
    for name, entry in data.items():
        spec = by_name.get(str(name).strip().lower())
        if spec is None:
            keys = ", ".join(s["key"] for s in specs)
            raise ModelError(f"unknown input '{name}' for a {deal_type} deal. Known inputs: {keys}, "
                             "plus 'scenarios'" + (" and 'comparables'" if deal_type == "resale" else ""))
        if not isinstance(entry, dict) or "value" not in entry:
            raise ModelError(f"input '{name}': expected an object with value, source and status")
        unknown = set(entry) - {"value", "source", "status", "note", "url"}
        if unknown:
            raise ModelError(f"input '{name}': unknown field(s) {', '.join(sorted(unknown))}")
        source = str(entry.get("source") or "").strip()
        spec["value"] = _check_value(spec, entry["value"])
        spec["status"] = _check_status(entry.get("status"), source, f"input '{name}'")
        if source:
            spec["source"] = source
        spec["url"] = _check_url(entry.get("url"), f"input '{name}'")
        if entry.get("note"):
            spec["note"] = str(entry["note"]).strip()

    values = {s["key"]: s["value"] for s in specs}
    if values["variance_watch"] > values["variance_review"]:
        raise ModelError("input 'variance_watch' cannot be larger than 'variance_review'")

    if extra_scen is not None:
        if not isinstance(extra_scen, dict):
            raise ModelError("'scenarios' must be an object of driver to {low, high, why_low, why_high}")
        by_driver = {d["key"]: d for d in scen}
        for name, entry in extra_scen.items():
            d = by_driver.get(str(name).strip().lower())
            if d is None or not isinstance(entry, dict):
                raise ModelError(f"scenarios: unknown driver '{name}'. Known drivers: {', '.join(by_driver)}")
            unknown = set(entry) - {"low", "high", "why_low", "why_high"}
            if unknown:
                raise ModelError(f"scenarios '{name}': unknown field(s) {', '.join(sorted(unknown))}")
            if "low" in entry:
                d["low"] = _number(entry["low"], f"scenarios '{name}' low")
            if "high" in entry:
                d["high"] = _number(entry["high"], f"scenarios '{name}' high")
            if not 0 <= d["low"] <= 1 <= d["high"]:
                raise ModelError(f"scenarios '{name}': Low is between 0 and 1, High is 1 or more (Base is 1)")
            for k in ("why_low", "why_high"):
                if entry.get(k):
                    d[k] = str(entry[k]).strip()

    if extra_comps is not None:
        if deal_type != "resale":
            raise ModelError("'comparables' belongs to a resale deal: the other types have no Pricing tab")
        if not isinstance(extra_comps, list) or len(extra_comps) > COMPARABLE_SLOTS:
            raise ModelError(f"'comparables' must be a list of at most {COMPARABLE_SLOTS} offers")
        comps = []
        for i, entry in enumerate(extra_comps, 1):
            what = f"comparables, offer {i}"
            if not isinstance(entry, dict) or not entry.get("offer") or "price" not in entry:
                raise ModelError(f"{what}: expected an object with offer, price, unit, source, date_read")
            unknown = set(entry) - {"offer", "price", "unit", "source", "url", "date_read", "status"}
            if unknown:
                raise ModelError(f"{what}: unknown field(s) {', '.join(sorted(unknown))}")
            source = str(entry.get("source") or "").strip()
            price = _number(entry["price"], what)
            if price < 0:
                raise ModelError(f"{what}: the price cannot be negative")
            status = _check_status(entry.get("status"), source, what)
            date_read = _check_date(entry["date_read"], what) if entry.get("date_read") else None
            if status == "confirmed" and date_read is None:
                raise ModelError(f"{what}: a confirmed market price needs the date it was read")
            comps.append(dict(offer=str(entry["offer"]).strip(), price=price,
                              unit=str(entry.get("unit") or f"{cur} per unit").strip(),
                              source=source or "Source missing.", url=_check_url(entry.get("url"), what),
                              date_read=date_read, status=status))
    return specs, scen, comps


def template(deal_type, cur):
    """The JSON an agent fills and passes back with --inputs."""
    specs, scen, comps = resolve_inputs(deal_type, cur)
    out = {s["key"]: {"value": s["value"], "source": "", "status": "assumed"} for s in specs}
    out["scenarios"] = {d["key"]: {"low": d["low"], "high": d["high"], "why_low": "", "why_high": ""}
                        for d in scen}
    if deal_type == "resale":
        out["comparables"] = [{"offer": "", "price": 0, "unit": f"{cur} per unit", "source": "", "url": "",
                               "date_read": "", "status": "assumed"}]
    return out


def quarter_labels(start, count):
    m = re.match(r"^(\d{4})-Q([1-4])$", start or "")
    if not m:
        raise ModelError(f"--start is written YYYY-Qn, for example 2027-Q1, got {start!r}")
    year, q = int(m.group(1)), int(m.group(2))
    out = []
    for _ in range(count):
        out.append(f"{year}-Q{q}")
        q += 1
        if q == 5:
            year, q = year + 1, 1
    return out


def year_spans(count):
    """[(label, first quarter index, last quarter index)] in model years of four quarters from the start."""
    out = []
    for k in range(math.ceil(count / 4)):
        a, b = 4 * k, min(4 * k + 3, count - 1)
        n = b - a + 1
        out.append((f"Year {k + 1}" if n == 4 else f"Year {k + 1} ({n} quarter{'s' if n > 1 else ''})", a, b))
    return out


# --------------------------------------------------------------------------------------------------
# The same model in plain Python, independent of the formulas (used by the checks)
# --------------------------------------------------------------------------------------------------

def reference_model(deal_type, values, mults, count):
    """{scenario: {line key: [value per quarter]}} computed without the workbook."""
    out = {}
    for scen in SCENARIOS:
        m = mults[scen]
        rows = {}

        def add(key, v):
            rows.setdefault(key, []).append(v)

        active = 0.0
        for q in range(1, count + 1):
            n, s = values["ramp_quarters"], values["ramp_start"]
            ramp = 1.0 if q >= n else s + (1 - s) * (q - 1) / (n - 1)
            reach = values["users"] * m["volume"] * ramp
            add("ramp", ramp)
            add("reach", reach)
            if deal_type == "referral":
                new = reach * values["conversion_rate"] * m["conversion"]
                active = new if q == 1 else new + active * values["repeat_rate"]
                gross = active * values["order_value"] * m["value"]
                add("new", new), add("active", active), add("gross", gross)
                add("revenue", gross * values["commission_rate"] + new * values["fee_per_conversion"])
            elif deal_type == "widget":
                new = reach * values["adoption_rate"] * m["conversion"]
                active = new if q == 1 else new + active * (1 - values["churn_rate"])
                gross = active * values["partner_revenue_per_user"] * m["value"]
                base = gross * values["share_base"]
                add("new", new), add("active", active), add("gross", gross), add("base", base)
                add("revenue", base * values["revenue_share"])
            else:
                new = reach * values["conversion_rate"] * m["conversion"]
                active = new if q == 1 else new + active * values["repeat_rate"]
                units = active * values["units_per_buyer"] * m["value"]
                price = values["unit_cost"] * (1 + values["markup"])
                revenue, cogs = units * price, units * values["unit_cost"]
                variable = revenue * values["payment_cost_rate"] + units * values["other_cost_per_unit"]
                add("new", new), add("active", active), add("units", units), add("revenue", revenue)
                add("cogs", cogs), add("gross_margin", revenue - cogs), add("variable_costs", variable)
                add("contribution", revenue - cogs - variable)
        out[scen] = rows
    return out


def multipliers(scen):
    return {"Low": {d["key"]: d["low"] for d in scen},
            "Base": {d["key"]: 1 for d in scen},
            "High": {d["key"]: d["high"] for d in scen}}


# --------------------------------------------------------------------------------------------------
# Cells and look
# --------------------------------------------------------------------------------------------------

def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, col, value=None, *, bold=False, fill=None, fmt=None, wrap=True, link=False,
        shrink=False, text=False, right=False):
    """Write one cell in the house look. `text=True` forces a string, so a leading = is never a formula.

    A cell with a number format, or `right=True`, is right aligned with a small indent, so a figure never
    touches the text of the next column.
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
                            horizontal="right" if right else None, indent=1 if right else 0)
    if fmt:
        c.number_format = fmt
    return c


def header(ws, row, col, labels, wrap=True, right=()):
    """A header row. `right` lists the positions (0 based) that sit over numbers."""
    for i, label in enumerate(labels):
        put(ws, row, col + i, label, bold=True, fill=C_HEADER, wrap=wrap, right=i in right)


def band(index):
    """Fill of data row `index` (0 based): white, then the soft band."""
    return C_BAND if index % 2 else None


def widths(ws, values):
    for i, w in enumerate(values, 1):
        ws.column_dimensions[L(i)].width = w


def chip_equal(ws, rng, text, tone):
    bg, fg = CHIPS[tone]
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{text}"'],
                                                  fill=_fill(bg), font=Font(color=fg)))


def chip_formula(ws, rng, formula, tone):
    bg, fg = CHIPS[tone]
    ws.conditional_formatting.add(rng, FormulaRule(formula=[formula], fill=_fill(bg), font=Font(color=fg),
                                                   stopIfTrue=True))


def status_chips(ws, rng):
    for text, tone in STATUS_TONE.items():
        chip_equal(ws, rng, text, tone)


def reading_chips(ws, rng):
    for text, tone in READING_TONE.items():
        chip_equal(ws, rng, text, tone)


def page(ws, one_page=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5


def link_formula(url, label):
    return '=HYPERLINK("{}","{}")'.format(url.replace('"', '""'), label.replace('"', '""'))


def q(sheet):
    """A sheet name as it is written in a formula."""
    return f"'{sheet}'" if " " in sheet else sheet


# --------------------------------------------------------------------------------------------------
# The tabs
# --------------------------------------------------------------------------------------------------

class Ctx:
    """What one Model formula may point at: Inputs, Scenarios and its own block."""

    def __init__(self, book, scen_index, rows, col, row):
        self.book, self.rows, self.col, self.row = book, rows, col, row
        self.scol = "BCD"[scen_index]
        self.first = col == book["q0"]

    def inp(self, key):
        return self.book["inp"][key]

    def mult(self, driver):
        return f"{TAB_SCEN}!${self.scol}${self.book['scen_row'][driver]}"

    def this(self, line):
        return f"{L(self.col)}{self.rows[line]}"

    def prev(self, line):
        return f"{L(self.col - 1)}{self.rows[line]}"

    @property
    def q(self):
        first = L(self.book["q0"])
        return f"COLUMNS(${first}{self.row}:{L(self.col)}{self.row})"


def write_inputs(ws, book, specs):
    header(ws, 1, 1, ["Input", "Value", "Unit", "Source", "Status", "Note", "Open no."], right=(1, 6))
    last = 1 + len(specs)
    for i, s in enumerate(specs):
        r, b = 2 + i, band(i)
        put(ws, r, 1, s["label"], fill=b)
        put(ws, r, 2, s["value"], fill=C_INPUT, fmt=FMT[s["kind"]])
        put(ws, r, 3, s["unit"], fill=b)
        if s["url"]:
            put(ws, r, 4, link_formula(s["url"], s["source"]), fill=b, link=True)
        else:
            put(ws, r, 4, s["source"], fill=b, text=True)
        put(ws, r, 5, s["status"], fill=b)
        put(ws, r, 6, s["note"], fill=b, text=True)
        put(ws, r, 7, f'=IF(OR(E{r}="assumed",E{r}="to document"),'
                      f'COUNTIF(E$2:E{r},"assumed")+COUNTIF(E$2:E{r},"to document"),"")', fill=b, fmt="0")
    status_chips(ws, f"E2:E{last}")
    dv = DataValidation(type="list", formula1='"{}"'.format(",".join(STATUSES)), allow_blank=False)
    dv.add(f"E2:E{last}")
    ws.add_data_validation(dv)
    widths(ws, [40, 13, 30, 44, 13, 60, 11])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{last}"
    page(ws)


def write_scenarios(ws, book, scen):
    header(ws, 1, 1, ["Driver", "Low", "Base", "High", "Why Low", "Why High"], right=(1, 2, 3))
    for i, d in enumerate(scen):
        r, b = 2 + i, band(i)
        put(ws, r, 1, d["label"], fill=b)
        put(ws, r, 2, d["low"], fill=C_INPUT, fmt="0.00")
        put(ws, r, 3, 1, fill=b, fmt="0.00")
        put(ws, r, 4, d["high"], fill=C_INPUT, fmt="0.00")
        put(ws, r, 5, d["why_low"], fill=b, text=True)
        put(ws, r, 6, d["why_high"], fill=b, text=True)
    last = 1 + len(scen)
    low = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", allow_blank=False)
    low.error, low.errorTitle = "Low is a multiplier between 0 and 1. Base is 1.", "Scenarios"
    low.add(f"B2:B{last}")
    high = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="1", allow_blank=False)
    high.error, high.errorTitle = "High is a multiplier of 1 or more. Base is 1.", "Scenarios"
    high.add(f"D2:D{last}")
    ws.add_data_validation(low)
    ws.add_data_validation(high)
    widths(ws, [38, 9, 9, 9, 66, 66])
    ws.freeze_panes = "A2"
    page(ws)


def write_model(ws, book, lines, quarters, years):
    q0, n = book["q0"], len(quarters)
    header(ws, 1, 1, ["Scenario", "Line", "Unit"] + quarters + [y[0] for y in years],
           right=range(3, 3 + n + len(years)))
    index = 0
    for si, scen in enumerate(SCENARIOS):
        rows = book["model_row"][scen]
        for line in lines:
            r, b = rows[line["key"]], band(index)
            index += 1
            put(ws, r, 1, scen, fill=b)
            put(ws, r, 2, line["label"], fill=b)
            put(ws, r, 3, line["unit"], fill=b)
            for i in range(n):
                col = q0 + i
                put(ws, r, col, line["f"](Ctx(book, si, rows, col, r)), fill=b, fmt=line["fmt"])
            for k, (_, a, z) in enumerate(years):
                rng = f"{L(q0 + a)}{r}:{L(q0 + z)}{r}"
                formula = {"sum": f"=SUM({rng})", "avg": f"=AVERAGE({rng})", None: None}[line["agg"]]
                put(ws, r, q0 + n + k, formula, fill=b, fmt=line["fmt"])
    last = 1 + len(SCENARIOS) * len(lines)
    widths(ws, [10, 34, 22] + [12] * n + [16] * len(years))
    ws.freeze_panes = f"{L(q0)}2"
    ws.auto_filter.ref = f"A1:{L(q0 + n + len(years) - 1)}{last}"
    page(ws)


def pricing_rows(cur):
    """(key, label, formula builder, unit, format, how it is computed). `c` maps key to its cell."""
    prices = f"$B$2:$B${1 + COMPARABLE_SLOTS}"
    status = f"$F$2:$F${1 + COMPARABLE_SLOTS}"
    per = f"{cur} per unit"

    def market(fn):
        return lambda c: f'=IF(COUNT({prices})=0,"{NO_DATA}",{fn}({prices}))'

    def against(key):
        return lambda c: f'=IF(ISNUMBER({c[key]}),IF({c[key]}=0,"",{c["price"]}/{c[key]}-1),"{NO_DATA}")'

    signed = '+0.0%;-0.0%;0.0%'
    return [
        ("cost", "Unit cost from the partner", lambda c: "=UnitCost", per, FMT["money"], "From Inputs."),
        ("markup", "Markup on unit cost", lambda c: "=Markup", "% of unit cost", FMT_PCT,
         "The one markup cell, on Inputs."),
        ("price", "Our price", lambda c: "=UnitCost*(1+Markup)", per, FMT["money"],
         "Unit cost x (1 + Markup)."),
        ("gm", "Gross margin per unit", lambda c: f"={c['price']}-{c['cost']}", per, FMT["money"],
         "Our price less unit cost."),
        ("gm_pct", "Gross margin, % of our price",
         lambda c: f'=IF({c["price"]}=0,"",{c["gm"]}/{c["price"]})', "% of our price", FMT_PCT,
         "Gross margin per unit over our price."),
        ("var", "Payment and other variable costs per unit", None, per, FMT["money"],
         "Our price x payment cost, plus the other variable cost per unit."),
        ("contrib", "Contribution per unit after variable costs",
         lambda c: f"={c['gm']}-{c['var']}", per, FMT["money"], "Gross margin less variable costs."),
        ("contrib_pct", "Contribution, % of our price",
         lambda c: f'=IF({c["price"]}=0,"",{c["contrib"]}/{c["price"]})', "% of our price", FMT_PCT,
         "Contribution per unit over our price."),
        ("count", "Comparable offers read", lambda c: f"=COUNT({prices})", "offers", "0",
         "Rows above with a price."),
        ("assumed", "Of which still assumed", lambda c: f'=COUNTIF({status},"assumed")', "offers", "0",
         "Rows above whose status is assumed."),
        ("low", "Market low", market("MIN"), per, FMT["money"], "Lowest price above."),
        ("median", "Market median", market("MEDIAN"), per, FMT["money"], "Median price above."),
        ("high", "Market high", market("MAX"), per, FMT["money"], "Highest price above."),
        ("vs_low", "Our price against the market low", against("low"), "above (+) or below (-)", signed,
         "Our price over the market low, less 1."),
        ("vs_median", "Our price against the market median", against("median"), "above (+) or below (-)",
         signed, "Our price over the market median, less 1."),
        ("vs_high", "Our price against the market high", against("high"), "above (+) or below (-)", signed,
         "Our price over the market high, less 1."),
    ]


def write_pricing(ws, book, comps, cur):
    header(ws, 1, 1, ["Offer", "Price", "Unit", "Source", "Date read", "Status"], right=(1,))
    last = 1 + COMPARABLE_SLOTS
    for i in range(COMPARABLE_SLOTS):
        r, b = 2 + i, band(i)
        c = comps[i] if i < len(comps) else None
        put(ws, r, 1, c and c["offer"], fill=b, text=True)
        put(ws, r, 2, c and c["price"], fill=C_INPUT, fmt=FMT["money"])
        put(ws, r, 3, c and c["unit"], fill=b, text=True)
        if c and c["url"]:
            put(ws, r, 4, link_formula(c["url"], c["source"]), fill=b, link=True)
        else:
            put(ws, r, 4, c and c["source"], fill=b, text=True)
        put(ws, r, 5, c and c["date_read"], fill=b, fmt=FMT_DATE)
        put(ws, r, 6, c and c["status"], fill=b)
    status_chips(ws, f"F2:F{last}")
    dv = DataValidation(type="list", formula1='"{}"'.format(",".join(STATUSES)), allow_blank=True)
    dv.add(f"F2:F{last}")
    ws.add_data_validation(dv)

    title = book["pricing_title"]
    put(ws, title, 1, "Our price against the market", bold=True, wrap=False)
    header(ws, title + 1, 1, ["Figure", "Value", "Unit", "How it is computed"], right=(1,))
    cells = book["pricing"]
    inp = book["inp"]
    for i, (key, label, f, unit, fmt, how) in enumerate(pricing_rows(cur)):
        r, b = title + 2 + i, band(i)
        formula = (f"={cells['price']}*{inp['payment_cost_rate']}+{inp['other_cost_per_unit']}"
                   if key == "var" else f(cells))
        put(ws, r, 1, label, fill=b)
        put(ws, r, 2, formula, fill=b, fmt=fmt, right=True)
        put(ws, r, 3, unit, fill=b)
        put(ws, r, 4, how, fill=b)
    widths(ws, [44, 13, 24, 52, 12, 13])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{last}"
    page(ws)


def write_actuals(ws, book, quarters, deal_type, cur):
    header(ws, 1, 1, ["Quarter", f"Volume ({VOLUME_LABEL[deal_type]})", f"Revenue to us ({cur})",
                      f"Payout due ({cur})", f"Payout received ({cur})", "Date received", "Days late",
                      f"Base forecast ({cur})", f"Variance ({cur})", "Variance %", "Reading", "Note"],
           right=(1, 2, 3, 4, 6, 7, 8, 9))
    inp = book["inp"]
    rev_row = book["model_row"]["Base"]["revenue"]
    for i, label in enumerate(quarters):
        r, b = 2 + i, band(i)
        put(ws, r, 1, label, fill=b)
        put(ws, r, 2, None, fill=b, fmt=FMT_AMOUNT)
        for col in (3, 4, 5):
            put(ws, r, col, None, fill=b, fmt=FMT["money"])
        put(ws, r, 6, None, fill=b, fmt=FMT_DATE)
        put(ws, r, 7, None, fill=b, fmt="0")
        put(ws, r, 8, f"={TAB_MODEL}!{L(book['q0'] + i)}{rev_row}", fill=b, fmt=FMT_AMOUNT)
        put(ws, r, 9, f'=IF(C{r}="","{NO_DATA}",C{r}-H{r})', fill=b, fmt=FMT_AMOUNT, right=True)
        put(ws, r, 10, f'=IF(C{r}="","",IF(H{r}=0,"",(C{r}-H{r})/H{r}))', fill=b,
            fmt='+0.0%;-0.0%;0.0%', right=True)
        put(ws, r, 11, f'=IF(ISNUMBER(J{r}),IF(ABS(J{r})<={inp["variance_watch"]},"on plan",'
                       f'IF(ABS(J{r})<={inp["variance_review"]},"watch","review")),"{NO_DATA}")', fill=b)
        put(ws, r, 12, None, fill=b)
    last = 1 + len(quarters)
    reading_chips(ws, f"K2:K{last}")
    chip_formula(ws, f"G2:G{last}", "AND(ISNUMBER($G2),$G2>30)", "red")
    chip_formula(ws, f"G2:G{last}", "AND(ISNUMBER($G2),$G2>0)", "amber")
    chip_formula(ws, f"G2:G{last}", "AND(ISNUMBER($G2),$G2<=0)", "green")
    widths(ws, [11, 17, 17, 15, 18, 15, 11, 17, 15, 12, 13, 44])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:L{last}"
    page(ws)


def notes_content(deal_type, cur, has_pricing):
    tabs = [
        (TAB_DASH, "The one page to read: where the deal stands, the key figures in Low, Base and High, "
                   "revenue by quarter, the model against actuals and the inputs still to confirm. "
                   "Every figure is a formula."),
        (TAB_INPUTS, "Every assumption, one row each, with its source and its status. The only tab where "
                     "a driver is typed. Column G numbers the open inputs for the opening tab: do not "
                     "type in it."),
        (TAB_SCEN, "Low and High multipliers on the drivers that vary, with the reason for each. Base is 1."),
        (TAB_MODEL, "Quarter by quarter and per scenario, from Inputs and Scenarios only. Filter the "
                    "Scenario column to read one case. A year is four quarters from the first one."),
    ]
    if has_pricing:
        tabs.append((TAB_PRICING, "Market prices of comparable offers, each with its source and the date "
                                  "it was read, then our price, our margin and our price against the "
                                  "market low, median and high."))
    tabs += [
        (TAB_ACTUALS, "What happened, typed each quarter: volume, revenue to us, payout due and received, "
                      "the date and the days late. The variance against Base is computed. A quarter with "
                      "no entry reads no data yet, never zero."),
        (TAB_NOTES, "This page: what each tab is for, the method, the colours, the version."),
    ]
    common = [
        ("Ramp", "From the share of full volume in quarter 1, in a straight line, to full volume in the "
                 "quarter set on Inputs."),
        ("Volume", "Users per quarter x ramp x the scenario multiplier."),
    ]
    if deal_type == "referral":
        method = common + [
            ("Orders", "New customers (users x conversion rate) plus last quarter's orders x repeat rate."),
            ("Revenue to us", "Orders x average order value x commission rate, plus new customers x the "
                              "fixed fee."),
        ]
        change = ("How to change the commission",
                  "Change the commission rate or the fixed fee on Inputs, with the clause of the terms "
                  "sheet as its source. Nothing else is typed.")
    elif deal_type == "widget":
        method = common + [
            ("Active users", "New widget users (users x adoption rate) plus last quarter's active users "
                             "less churn."),
            ("Revenue to us", "Active users x partner revenue per user x share base x our share."),
        ]
        change = ("How to change the revenue share",
                  "Change our share or the share base on Inputs, with the clause of the terms sheet as "
                  "its source. Nothing else is typed.")
    else:
        method = common + [
            ("Units sold", "Active buyers (new buyers plus last quarter's buyers x repeat rate) x units "
                           "per buyer."),
            ("Our price", "Unit cost x (1 + Markup), on Pricing."),
            ("Revenue to us", "Units sold x our price. Gross margin is revenue less the cost paid to the "
                              "partner; contribution is gross margin less payment and other variable costs."),
            ("Price and volume", "The model does not lower volume when the price rises. After a change of "
                                 "markup, review the conversion rate on Inputs against the market prices "
                                 "on Pricing."),
        ]
        change = ("How to change the markup",
                  "Change the one yellow cell Markup on unit cost on Inputs (named range Markup). Our "
                  "price, the margin, the revenue and the comparison with the market follow. Read "
                  "Pricing after each change.")
    method += [
        ("Scenarios", "Low and High multiply volume, conversion and value. A forecast is always read as "
                      "the three cases, never as one number."),
        ("Actuals", "Variance is actual less Base. Inside the first band of Inputs the quarter reads on "
                    "plan, between the two bands watch, beyond the second review."),
    ]
    if deal_type == "resale":
        method.append(("Payouts", "In a resale deal our customers pay us: the payout columns of Actuals "
                                  "stay empty unless the partner owes a rebate or a refund."))
    return tabs, method, change


def write_notes(ws, book, cfg, has_pricing):
    tabs, method, change = notes_content(cfg["type"], cfg["currency"], has_pricing)
    r = 1

    def block(title, head, rows, start):
        put(ws, start, 1, title, bold=True, wrap=False)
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
    r = block(change[0], ["Step", "What to do"], [("1", change[1])], r)

    start = r
    legend = [
        ("", "Yellow: a value you can change. Values on Inputs, multipliers on Scenarios, market prices "
             "on Pricing."),
        ("confirmed", "Green chip: confirmed by a named source. Also on plan, and a payout on time."),
        ("to document", "Amber chip: the source is known, the evidence is not filed yet. Also a variance "
                        "to watch, and a payout up to 30 days late."),
        ("assumed", "Red chip: an estimate nobody has confirmed. Also a variance that triggers a review, "
                    "and a payout more than 30 days late."),
        (TAB_INPUTS, "Blue and underlined: a link."),
        ("", "Grey-blue header and banded rows: layout only, no meaning."),
    ]
    r = block("Colour legend", ["Sample", "Meaning"], legend, r)
    ws.cell(row=start + 2, column=1).fill = _fill(C_INPUT)
    status_chips(ws, f"A{start + 3}:A{start + 5}")
    c = put(ws, start + 6, 1, TAB_INPUTS, fill=band(4), link=True)
    c.hyperlink = Hyperlink(ref=c.coordinate, location=f"{TAB_INPUTS}!A1", display=TAB_INPUTS)

    version = [
        ("Partner", cfg["partner"]),
        ("Deal type", cfg["type"].capitalize()),
        ("Currency", cfg["currency"]),
        ("Model date", cfg["date"].isoformat()),
        ("First quarter", cfg["quarters"][0]),
        ("Quarters", len(cfg["quarters"])),
        ("Built with", f"build_partner_model.py {VERSION}"),
        ("Assumptions checked by", "not yet"),
        ("Checked on", "not yet"),
    ]
    start = r
    block("Version", ["Field", "Value"], version, r)
    for i, (name, _) in enumerate(version):
        book["notes"][name] = f"{TAB_NOTES}!$B${start + 2 + i}"
        ws.cell(row=start + 2 + i, column=2).alignment = Alignment(vertical="top", wrap_text=True,
                                                                  horizontal="left")
    widths(ws, [30, 110])
    page(ws)


def chart_text(size=900, bold=False):
    return CharacterProperties(latin=DrawingFont(typeface=FONT_NAME), sz=size, b=bold, solidFill=C_TEXT)


def write_dashboard(ws, book, cfg, specs, lines):
    """The opening tab: blocks on a grid, a blank row and a blank column between them."""
    cur, deal_type, quarters, years = cfg["currency"], cfg["type"], cfg["quarters"], cfg["years"]
    n, q0 = len(quarters), book["q0"]
    mrow = book["model_row"]
    notes, n_inputs = book["notes"], len(specs)
    status_rng = f"{TAB_INPUTS}!$E$2:$E${1 + n_inputs}"
    blocks = []

    def model(scen, line, col):
        return f"{TAB_MODEL}!${L(col)}${mrow[scen][line]}"

    def ycol(k):
        return q0 + n + k

    # State line.
    state = (f'={notes["Deal type"]}&" deal with "&{notes["Partner"]}&", model dated "&{notes["Model date"]}'
             f'&": "&COUNTIF({status_rng},"assumed")&" of "&COUNTA({TAB_INPUTS}!$A$2:$A${1 + n_inputs})'
             f'&" inputs still assumed, "&COUNTIF({status_rng},"to document")&" to document."')
    if deal_type == "resale":
        state += (f'&" Market prices still assumed: "'
                  f'&COUNTIF({TAB_PRICING}!$F$2:$F${1 + COMPARABLE_SLOTS},"assumed")&"."')
    put(ws, 1, 1, state, bold=True, wrap=False)
    blocks.append(("State", 1, 1, 1, 9))

    # Key figures.
    def per_scenario(f):
        return [f(s) for s in SCENARIOS]

    def ratio(num, den):
        return f'=IF({den}=0,"",{num}/{den})'

    y1 = f"{L(q0)}{{r}}:{L(q0 + years[0][2])}{{r}}"
    figures = [(f"Year 1 revenue to us ({cur})",
                per_scenario(lambda s: "=" + model(s, "revenue", ycol(0))), FMT_AMOUNT, "y1")]
    if len(years) > 1:
        part = years[1][2] - years[1][1] + 1
        label = "Year 2 revenue to us" + ("" if part == 4 else f", {part} quarter{'s' if part > 1 else ''}")
        figures.append((f"{label} ({cur})", per_scenario(lambda s: "=" + model(s, "revenue", ycol(1))),
                        FMT_AMOUNT, "y2"))
    per_label = {"referral": f"Revenue to us per order, year 1 ({cur})",
                 "widget": f"Revenue per active user and quarter ({cur})",
                 "resale": f"Revenue per active buyer and quarter ({cur})"}[deal_type]
    figures.append((per_label, per_scenario(lambda s: ratio(
        model(s, "revenue", ycol(0)),
        f"SUM({TAB_MODEL}!{y1.format(r=mrow[s]['active'])})")), FMT["money"], "per"))
    if deal_type == "resale":
        figures += [
            ("Gross margin, % of our price", per_scenario(lambda s: ratio(
                model(s, "gross_margin", ycol(0)), model(s, "revenue", ycol(0)))), FMT_PCT, "gm_pct"),
            ("Markup on unit cost", per_scenario(lambda s: "=Markup"), FMT_PCT, "markup"),
            (f"Year 1 gross margin ({cur})",
             per_scenario(lambda s: "=" + model(s, "gross_margin", ycol(0))), FMT_AMOUNT, "y1_gm"),
            (f"Year 1 contribution ({cur})",
             per_scenario(lambda s: "=" + model(s, "contribution", ycol(0))), FMT_AMOUNT, "y1_contrib"),
        ]
    top = 3
    put(ws, top, 1, "Key figures", bold=True, wrap=False)
    header(ws, top + 1, 1, ["Figure", "Low", "Base", "High"], wrap=False, right=(1, 2, 3))
    for i, (label, formulas, fmt, key) in enumerate(figures):
        r, b = top + 2 + i, band(i)
        put(ws, r, 1, label, fill=b, wrap=False)
        for j, f in enumerate(formulas):
            put(ws, r, 2 + j, f, fill=b, fmt=fmt, wrap=False, right=True)
        book["dash"][key] = {s: f"{'BCD'[j]}{r}" for j, s in enumerate(SCENARIOS)}
    kf_end = top + 1 + len(figures)
    blocks.append(("Key figures", top, 1, kf_end, 4))

    # Revenue by quarter.
    rq = kf_end + 2
    put(ws, rq, 1, f"Revenue by quarter ({cur})", bold=True, wrap=False)
    header(ws, rq + 1, 1, ["Quarter", "Low", "Base", "High"], wrap=False, right=(1, 2, 3))
    for i in range(n):
        r, b = rq + 2 + i, band(i)
        put(ws, r, 1, f"={TAB_MODEL}!${L(q0 + i)}$1", fill=b, wrap=False)
        for j, s in enumerate(SCENARIOS):
            put(ws, r, 2 + j, "=" + model(s, "revenue", q0 + i), fill=b, fmt=FMT_AMOUNT, wrap=False)
    rq_end = rq + 1 + n
    book["dash"]["quarters"] = (rq + 2, rq_end)
    blocks.append(("Revenue by quarter", rq, 1, rq_end, 4))

    # Model against actuals.
    ma = rq_end + 2
    put(ws, ma, 1, f"Model against actuals ({cur})", bold=True, wrap=False)
    header(ws, ma + 1, 1, ["Quarter", "Base forecast", "Actual", "Variance", "Reading"], wrap=False,
           right=(1, 2, 3))
    for i in range(n):
        r, b, a = ma + 2 + i, band(i), 2 + i
        put(ws, r, 1, f"={TAB_ACTUALS}!$A${a}", fill=b, wrap=False)
        put(ws, r, 2, f"={TAB_ACTUALS}!$H${a}", fill=b, fmt=FMT_AMOUNT, wrap=False)
        put(ws, r, 3, f'=IF({TAB_ACTUALS}!$C${a}="","{NO_DATA}",{TAB_ACTUALS}!$C${a})', fill=b,
            fmt=FMT_AMOUNT, wrap=False, right=True)
        put(ws, r, 4, f'=IF({TAB_ACTUALS}!$C${a}="","",{TAB_ACTUALS}!$I${a})', fill=b, fmt=FMT_AMOUNT,
            wrap=False, right=True)
        put(ws, r, 5, f'=IF({TAB_ACTUALS}!$C${a}="","",{TAB_ACTUALS}!$K${a})', fill=b, wrap=False)
    ma_end = ma + 1 + n
    reading_chips(ws, f"E{ma + 2}:E{ma_end}")
    book["dash"]["actuals"] = (ma + 2, ma_end)
    blocks.append(("Model against actuals", ma, 1, ma_end, 5))

    # Next: the open inputs, in the order of Inputs.
    nx, col = ma, 7
    put(ws, nx, col, "Next: inputs to confirm", bold=True, wrap=False)
    header(ws, nx + 1, col, ["Open input", "Status", "Source so far"], wrap=False)
    order = f"{TAB_INPUTS}!$G$2:$G${1 + n_inputs}"
    for k in range(1, n_inputs + 1):
        r, b = nx + 1 + k, band(k - 1)

        def pick(column, empty='""'):
            return (f"=IFERROR(INDEX({TAB_INPUTS}!${column}$2:${column}${1 + n_inputs},"
                    f"MATCH({k},{order},0)),{empty})")

        put(ws, r, col, pick("A", '"All inputs confirmed"' if k == 1 else '""'), fill=b, shrink=True)
        put(ws, r, col + 1, pick("E"), fill=b, wrap=False)
        put(ws, r, col + 2, pick("D"), fill=b, shrink=True)
    nx_end = nx + 1 + n_inputs
    status_chips(ws, f"{L(col + 1)}{nx + 2}:{L(col + 1)}{nx_end}")
    book["dash"]["next"] = (nx + 2, nx_end)
    blocks.append(("Next", nx, col, nx_end, col + 2))

    # Chart beside the key figures and the revenue table.
    column_widths = [40, 15, 15, 15, 15, 3, 40, 13, 46]
    widths(ws, column_widths)
    row_pt = 15
    for r in range(1, max(ma_end, nx_end) + 1):
        ws.row_dimensions[r].height = row_pt
    chart = LineChart()
    chart.add_data(Reference(ws, min_col=2, max_col=4, min_row=rq + 1, max_row=rq_end),
                   titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=rq + 2, max_row=rq_end))
    chart.anchor = TwoCellAnchor(editAs="twoCell")       # from G{top} to the end of I{rq_end}
    chart.anchor._from = AnchorMarker(col=6, row=top - 1)
    chart.anchor.to = AnchorMarker(col=9, row=rq_end)
    title_run = RegularTextRun(rPr=chart_text(1000, True), t=f"Revenue to us by quarter ({cur})")
    chart.title = Title(tx=Text(rich=RichText(p=[Paragraph(
        pPr=ParagraphProperties(defRPr=chart_text(1000, True)), r=[title_run])])), overlay=False)
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = False
        axis.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                          endParaRPr=chart_text())])
    chart.y_axis.number_format = "#,##0"
    chart.legend.position = "b"
    chart.legend.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=chart_text()),
                                              endParaRPr=chart_text())])
    looks = (("9AA5B1", "dash", 19050), ("1F2933", None, 28575), ("52606D", "sysDot", 19050))
    for series, (colour, dash, width) in zip(chart.series, looks):
        series.graphicalProperties.line.solidFill = colour
        series.graphicalProperties.line.width = width
        if dash:
            series.graphicalProperties.line.dashStyle = dash
        series.marker = Marker(symbol="none")
        series.smooth = False
    ws.add_chart(chart)
    blocks.append(("Chart", top, 7, rq_end, 9))

    ws.sheet_view.showGridLines = False
    ws.print_options.gridLines = False
    page(ws, one_page=True)
    book["blocks"] = blocks


# --------------------------------------------------------------------------------------------------
# Build and save
# --------------------------------------------------------------------------------------------------

def build(cfg, data=None):
    """Return (workbook, book). `book` holds the addresses the checks read."""
    deal_type, cur = cfg["type"], cfg["currency"]
    specs, scen, comps = resolve_inputs(deal_type, cur, data)
    lines = model_lines(deal_type, cur)
    quarters = cfg["quarters"] = quarter_labels(cfg["start"], cfg["count"])
    years = cfg["years"] = year_spans(len(quarters))
    has_pricing = deal_type == "resale"

    book = dict(q0=4, inp={}, inp_row={}, scen_row={}, model_row={}, notes={}, dash={}, pricing={},
                specs=specs, scen=scen, comps=comps, lines=lines)
    for i, s in enumerate(specs):
        book["inp_row"][s["key"]] = 2 + i
        book["inp"][s["key"]] = f"{TAB_INPUTS}!$B${2 + i}"
    for i, d in enumerate(scen):
        book["scen_row"][d["key"]] = 2 + i
    for si, name in enumerate(SCENARIOS):
        book["model_row"][name] = {line["key"]: 2 + si * len(lines) + li for li, line in enumerate(lines)}
    if has_pricing:
        book["pricing_title"] = COMPARABLE_SLOTS + 3
        for i, row in enumerate(pricing_rows(cur)):
            book["pricing"][row[0]] = f"$B${book['pricing_title'] + 2 + i}"

    wb = Workbook()
    wb._fonts[0] = Font(name=FONT_NAME, size=FONT_SIZE, family=2, color=C_TEXT)  # the default cell font
    names = [TAB_DASH, TAB_INPUTS, TAB_SCEN, TAB_MODEL] + ([TAB_PRICING] if has_pricing else []) \
        + [TAB_ACTUALS, TAB_NOTES]
    sheets = {}
    for i, name in enumerate(names):
        sheets[name] = wb.active if i == 0 else wb.create_sheet()
        sheets[name].title = name

    def define(name, ref):
        wb.defined_names[name] = DefinedName(name, attr_text=ref)

    if has_pricing:
        define("Markup", book["inp"]["markup"])
        define("UnitCost", book["inp"]["unit_cost"])
        define("OurPrice", f"{TAB_PRICING}!{book['pricing']['price']}")

    write_inputs(sheets[TAB_INPUTS], book, specs)
    write_scenarios(sheets[TAB_SCEN], book, scen)
    write_model(sheets[TAB_MODEL], book, lines, quarters, years)
    if has_pricing:
        write_pricing(sheets[TAB_PRICING], book, comps, cur)
    write_actuals(sheets[TAB_ACTUALS], book, quarters, deal_type, cur)
    write_notes(sheets[TAB_NOTES], book, cfg, has_pricing)
    write_dashboard(sheets[TAB_DASH], book, cfg, specs, lines)

    stamp = dt.datetime.combine(cfg["date"], dt.time(0, 0))
    wb.properties.creator = "build_partner_model.py"
    wb.properties.title = f"Partner model: {cfg['partner']} ({deal_type})"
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


def make(deal_type, out, partner="Partner A", currency="CHF", start="2027-Q1", count=8, data=None,
         date=None, force=False):
    """Build one workbook on disk. Returns `book`, the addresses the checks read."""
    if deal_type not in DEAL_TYPES:
        raise ModelError(f"--type is one of {', '.join(DEAL_TYPES)}")
    if not 4 <= count <= 20:
        raise ModelError("--quarters is between 4 and 20")
    if not re.match(r"^[A-Za-z]{2,5}$", currency or ""):
        raise ModelError(f"--currency is a short code such as CHF, got {currency!r}")
    partner = (partner or "").strip()
    if not partner:
        raise ModelError("--partner cannot be empty")
    if not out.lower().endswith(".xlsx"):
        raise ModelError("--out must end in .xlsx")
    if os.path.exists(out) and not force:
        raise ModelError(f"{out} already exists. Pass --force to replace it: entries typed in it "
                         "(actuals, sources) would be lost.")
    cfg = dict(type=deal_type, partner=partner, currency=currency.upper(), start=start, count=count,
               date=date or dt.date.today())
    wb, book = build(cfg, data)
    folder = os.path.dirname(os.path.abspath(out))
    os.makedirs(folder, exist_ok=True)
    save(wb, out, dt.datetime.combine(cfg["date"], dt.time(0, 0)))
    book["cfg"] = cfg
    return book


# --------------------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------------------

REF = r"(?:(?:'[^']+'|[A-Za-z_]+)!)?\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?"
ERRORS = ("#REF!", "#NAME?", "#DIV/0!", "#VALUE!", "#N/A", "#NUM!", "#NULL!", "Err:")
SAMPLE_INPUTS = {
    "referral": {
        "users": {"value": 12000, "source": "Our analytics, product dashboard, export of 2026-12-01",
                  "status": "confirmed"},
        "commission_rate": {"value": 0.08, "source": "Terms sheet v3, clause 4.1", "status": "confirmed"},
        "order_value": {"value": 140, "source": "Partner A, account manager, call of 2026-12-03",
                        "status": "to document"},
        "scenarios": {"volume": {"low": 0.6, "high": 1.4, "why_low": "Placement below the fold.",
                                 "why_high": "Placement on the home screen."}},
    },
    "widget": {
        "revenue_share": {"value": 0.25, "source": "Terms sheet v2, clause 3.2", "status": "confirmed"},
        "share_base": {"value": 0.6, "source": "Terms sheet v2, clause 3.3", "status": "confirmed"},
    },
    "resale": {
        "unit_cost": {"value": 8, "source": "Partner A price list, clause 2.1", "status": "confirmed",
                      "url": "https://example.com/price-list"},
        "markup": {"value": 0.5, "source": "Pricing decision, founders, 2026-12-10", "status": "to document"},
        "comparables": [
            {"offer": "Offer A", "price": 11.0, "source": "Public price page of the offer",
             "url": "https://example.com/a", "date_read": "2026-12-10", "status": "confirmed"},
            {"offer": "Offer B", "price": 14.5, "source": "Public price page of the offer",
             "date_read": "2026-12-10", "status": "confirmed"},
        ],
    },
}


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


def _expected_tabs(deal_type):
    return [TAB_DASH, TAB_INPUTS, TAB_SCEN, TAB_MODEL] + ([TAB_PRICING] if deal_type == "resale" else []) \
        + [TAB_ACTUALS, TAB_NOTES]


def _aggregate(rows, key, a, b, how="sum"):
    part = rows[key][a:b + 1]
    return sum(part) / len(part) if how == "avg" else sum(part)


def check_structure(path, book, ck, tag):
    """What can be checked on the written file without an office suite."""
    deal_type = book["cfg"]["type"]
    wb = load_workbook(path)
    ck.ok(wb.sheetnames == _expected_tabs(deal_type), f"{tag}: tabs are {wb.sheetnames}")
    ck.ok((TAB_PRICING in wb.sheetnames) == (deal_type == "resale"), f"{tag}: Pricing only for resale")
    dash = wb[TAB_DASH]
    ck.ok(dash.sheet_view.showGridLines is False, f"{tag}: gridlines off on the opening tab")

    allowed_fills = {"", "000000", "FFFFFF", C_HEADER, C_BAND, C_INPUT}
    for ws in wb.worksheets:
        ck.ok(not ws.merged_cells.ranges, f"{tag}/{ws.title}: no merged cells")
        for row in ws.iter_rows():
            for c in row:
                where = f"{tag}/{ws.title}!{c.coordinate}"
                fill = _rgb(c.fill.fgColor) if c.fill is not None and c.fill.fill_type == "solid" else ""
                ck.ok(fill in allowed_fills, f"{where}: fill {fill} is outside the house look")
                if c.value is None:
                    continue
                ck.ok(c.font.name == FONT_NAME and c.font.sz == FONT_SIZE, f"{where}: font is not Arial 10")
                is_link = c.hyperlink is not None or (isinstance(c.value, str)
                                                      and c.value.startswith("=HYPERLINK("))
                colour = _rgb(c.font.color)
                ck.ok(colour == (C_LINK if is_link else C_TEXT), f"{where}: text colour {colour}")
                ck.ok(c.alignment.vertical == "top", f"{where}: not top aligned")
                if isinstance(c.value, str):
                    ck.ok("\u2014" not in c.value and "\u2013" not in c.value, f"{where}: a dash")
                    if c.value.startswith("=") and c.data_type == "f":
                        f = c.value
                        ck.ok(f.count("(") == f.count(")"), f"{where}: unbalanced formula")
                        for fn in FORBIDDEN_FUNCTIONS:
                            ck.ok(not re.search(rf"(?<![A-Z.]){fn}\(", f), f"{where}: uses {fn}")
                        for sheet in re.findall(r"(?:'([^']+)'|\b([A-Za-z_]+))!", f):
                            name = sheet[0] or sheet[1]
                            ck.ok(name in wb.sheetnames, f"{where}: points at a missing tab {name}")
        for rule_range in ws.conditional_formatting:
            for rule in rule_range.rules:
                bg = _rgb(rule.dxf.fill.fgColor) if rule.dxf and rule.dxf.fill else ""
                fg = _rgb(rule.dxf.font.color) if rule.dxf and rule.dxf.font else ""
                ck.ok((bg, fg) in CHIPS.values(), f"{tag}/{ws.title}: chip colours {bg} on {fg}")

    # Inputs.
    ws = wb[TAB_INPUTS]
    specs = book["specs"]
    ck.ok([c.value for c in ws[1]] == ["Input", "Value", "Unit", "Source", "Status", "Note", "Open no."],
          f"{tag}: Inputs header")
    ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref == f"A1:G{1 + len(specs)}",
          f"{tag}: Inputs frozen and filtered")
    ck.ok(ws.max_row == 1 + len(specs), f"{tag}: one row per input")
    for s in specs:
        r = book["inp_row"][s["key"]]
        cell = ws.cell(row=r, column=2)
        ck.ok(isinstance(cell.value, (int, float)) and cell.value == s["value"], f"{tag}: Inputs!B{r} value")
        ck.ok(_rgb(cell.fill.fgColor) == C_INPUT, f"{tag}: Inputs!B{r} is not yellow")
        ck.ok(ws.cell(row=r, column=5).value in STATUSES, f"{tag}: Inputs!E{r} status")
        ck.ok(bool(ws.cell(row=r, column=4).value), f"{tag}: Inputs!D{r} has no source")
    ck.ok(any(STATUSES[2] in str(r.formula) for rr in ws.conditional_formatting for r in rr.rules),
          f"{tag}: status chips on Inputs")

    # Scenarios: Base is 1, Low at most 1, High at least 1.
    ws = wb[TAB_SCEN]
    for d in book["scen"]:
        r = book["scen_row"][d["key"]]
        low, base, high = (ws.cell(row=r, column=c).value for c in (2, 3, 4))
        ck.ok(base == 1 and 0 <= low <= 1 <= high, f"{tag}: Scenarios row {r} is {low}, {base}, {high}")
        ck.ok(bool(ws.cell(row=r, column=5).value) and bool(ws.cell(row=r, column=6).value),
              f"{tag}: Scenarios row {r} has a reason for Low and High")

    # Model: formulas only, from Inputs, Scenarios and its own cells.
    ws = wb[TAB_MODEL]
    q0, n = book["q0"], book["cfg"]["count"]
    years = book["cfg"]["years"]
    ck.ok([c.value for c in ws[1]][3:3 + n] == book["cfg"]["quarters"], f"{tag}: Model quarters")
    ck.ok(ws.max_row == 1 + 3 * len(book["lines"]), f"{tag}: Model rows")
    for scen in SCENARIOS:
        for line in book["lines"]:
            r = book["model_row"][scen][line["key"]]
            ck.ok(ws.cell(row=r, column=1).value == scen, f"{tag}: Model!A{r} scenario")
            for col in range(q0, q0 + n + len(years)):
                v = ws.cell(row=r, column=col).value
                where = f"{tag}: Model!{L(col)}{r}"
                if col >= q0 + n and line["agg"] is None:
                    ck.ok(v is None, f"{where} should be empty")
                    continue
                ck.ok(isinstance(v, str) and v.startswith("="), f"{where} is not a formula: {v!r}")
                if not isinstance(v, str):
                    continue
                rest = re.sub(REF, " ", v)
                ck.ok(all(tok in ("0", "1") for tok in re.findall(r"\d+(?:\.\d+)?", rest)),
                      f"{where} holds a typed number: {v}")
                sheets = set(re.findall(r"([A-Za-z_]+)!", v))
                ck.ok(sheets <= {TAB_INPUTS, TAB_SCEN}, f"{where} reads {sheets}")
    # No typed number on the opening tab either.
    for row in dash.iter_rows():
        for c in row:
            ck.ok(not isinstance(c.value, (int, float)), f"{tag}: opening tab {c.coordinate} is typed")
    blocks = book["blocks"]
    for i, (na, r1, c1, r2, c2) in enumerate(blocks):
        for nb, s1, d1, s2, d2 in blocks[i + 1:]:
            apart = r2 + 1 < s1 or s2 + 1 < r1 or c2 + 1 < d1 or d2 + 1 < c1
            ck.ok(apart, f"{tag}: blocks {na} and {nb} overlap or touch")

    # Actuals.
    ws = wb[TAB_ACTUALS]
    ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref == f"A1:L{1 + n}", f"{tag}: Actuals frozen, filtered")
    for i in range(n):
        r = 2 + i
        ck.ok(all(ws.cell(row=r, column=c).value is None for c in range(2, 8)), f"{tag}: Actuals row {r} empty")
        for c in (9, 11):
            ck.ok(NO_DATA in str(ws.cell(row=r, column=c).value), f"{tag}: Actuals {L(c)}{r} reads no data yet")

    # Pricing and the markup.
    names = set(wb.defined_names.keys())
    if deal_type == "resale":
        ws = wb[TAB_PRICING]
        ck.ok([c.value for c in ws[1]] == ["Offer", "Price", "Unit", "Source", "Date read", "Status"],
              f"{tag}: Pricing header")
        ck.ok(ws.freeze_panes == "A2" and ws.auto_filter.ref == f"A1:F{1 + COMPARABLE_SLOTS}",
              f"{tag}: Pricing frozen and filtered")
        ck.ok({"Markup", "UnitCost", "OurPrice"} <= names, f"{tag}: names are {names}")
        ck.ok(wb.defined_names["Markup"].attr_text == book["inp"]["markup"], f"{tag}: Markup is one cell")
        price = ws[book["pricing"]["price"].replace("$", "")].value
        ck.ok(price == "=UnitCost*(1+Markup)", f"{tag}: our price is {price}")
        typed_markup = [c.coordinate for s in wb.worksheets for row in s.iter_rows() for c in row
                        if s.title != TAB_INPUTS and isinstance(c.value, float)
                        and c.value == wb[TAB_INPUTS].cell(row=book["inp_row"]["markup"], column=2).value]
        ck.ok(not typed_markup, f"{tag}: the markup is typed again in {typed_markup}")
        for i, comp in enumerate(book["comps"]):
            ck.ok(ws.cell(row=2 + i, column=6).value in STATUSES, f"{tag}: Pricing!F{2 + i} status")
    else:
        ck.ok("Markup" not in names, f"{tag}: no Markup name outside resale")

    # Notes.
    ws = wb[TAB_NOTES]
    text = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value is not None)
    for word in ("Tabs", "Method", "Colour legend", "Version", VERSION):
        ck.ok(word in text, f"{tag}: Notes misses {word}")

    # The same model in Python: Low <= Base <= High with these inputs.
    values = {s["key"]: s["value"] for s in specs}
    ref = reference_model(deal_type, values, multipliers(book["scen"]), n)
    for i in range(n):
        low, base, high = (ref[s]["revenue"][i] for s in SCENARIOS)
        ck.ok(low <= base <= high, f"{tag}: reference quarter {i + 1} is {low}, {base}, {high}")
    return ref


def check_chart(path, ck, tag):
    with zipfile.ZipFile(path) as z:
        charts = [n for n in z.namelist() if n.startswith("xl/charts/chart")]
        ck.ok(len(charts) == 1, f"{tag}: one chart, found {len(charts)}")
        if charts:
            xml = z.read(charts[0]).decode("utf8")
            ck.ok(xml.count("<ser>") == 3 and "lineChart" in xml, f"{tag}: a line chart of three series")
            ck.ok("Revenue to us by quarter" in xml, f"{tag}: chart title")
        styles = z.read("xl/styles.xml").decode("utf8")
        first_font = styles.split("<fonts", 1)[1].split("</font>", 1)[0]
        ck.ok('val="Arial"' in first_font, f"{tag}: default font is Arial")
        dated = [i.filename for i in z.infolist() if i.date_time != (1980, 1, 1, 0, 0, 0)]
        ck.ok(not dated, f"{tag}: archive dates are fixed")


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


def _no_errors(wb, ck, tag):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str):
                    ck.ok(not any(c.value.startswith(e) for e in ERRORS),
                          f"{tag}/{ws.title}!{c.coordinate}: {c.value}")


def check_values(path, book, ck, tag, work):
    """Recalculate with LibreOffice and compare with the same model computed in Python."""
    deal_type, n = book["cfg"]["type"], book["cfg"]["count"]
    years, q0 = book["cfg"]["years"], book["q0"]
    values = {s["key"]: s["value"] for s in book["specs"]}
    ref = reference_model(deal_type, values, multipliers(book["scen"]), n)
    wb = load_workbook(recalculate(path, os.path.join(work, "calc-" + tag)), data_only=True)
    _no_errors(wb, ck, tag)
    dash, model = wb[TAB_DASH], wb[TAB_MODEL]
    out = {}

    for line in book["lines"]:
        for scen in SCENARIOS:
            r = book["model_row"][scen][line["key"]]
            for i in range(n):
                ck.close(model.cell(row=r, column=q0 + i).value, ref[scen][line["key"]][i],
                         f"{tag}: Model {scen} {line['key']} quarter {i + 1}")
            for k, (_, a, z) in enumerate(years):
                if line["agg"]:
                    ck.close(model.cell(row=r, column=q0 + n + k).value,
                             _aggregate(ref[scen], line["key"], a, z, line["agg"]),
                             f"{tag}: Model {scen} {line['key']} year {k + 1}")
    y1 = {s: dash[book["dash"]["y1"][s]].value for s in SCENARIOS}
    for scen in SCENARIOS:
        ck.close(y1[scen], _aggregate(ref[scen], "revenue", 0, 3), f"{tag}: year 1 revenue, {scen}")
    ck.ok(all(isinstance(v, (int, float)) for v in y1.values()) and y1["Low"] <= y1["Base"] <= y1["High"],
          f"{tag}: year 1 Low <= Base <= High, got {y1}")
    out["y1"] = y1
    if "y2" in book["dash"]:
        y2 = {s: dash[book["dash"]["y2"][s]].value for s in SCENARIOS}
        for scen in SCENARIOS:
            ck.close(y2[scen], _aggregate(ref[scen], "revenue", years[1][1], years[1][2]),
                     f"{tag}: year 2 revenue, {scen}")
        ck.ok(y2["Low"] <= y2["Base"] <= y2["High"], f"{tag}: year 2 Low <= Base <= High, got {y2}")
        out["y2"] = y2
    for scen in SCENARIOS:
        ck.close(dash[book["dash"]["per"][scen]].value,
                 _aggregate(ref[scen], "revenue", 0, 3) / _aggregate(ref[scen], "active", 0, 3),
                 f"{tag}: revenue per unit of volume, {scen}")
    first, last = book["dash"]["quarters"]
    for i, r in enumerate(range(first, last + 1)):
        low, base, high = (dash.cell(row=r, column=c).value for c in (2, 3, 4))
        ck.ok(dash.cell(row=r, column=1).value == book["cfg"]["quarters"][i], f"{tag}: quarter label row {r}")
        ck.ok(low <= base <= high, f"{tag}: quarter {i + 1} Low <= Base <= High, got {low}, {base}, {high}")
        ck.close(base, ref["Base"]["revenue"][i], f"{tag}: opening tab Base, quarter {i + 1}")

    assumed = sum(1 for s in book["specs"] if s["status"] == "assumed")
    documented = sum(1 for s in book["specs"] if s["status"] == "to document")
    state = dash["A1"].value or ""
    ck.ok(f"{assumed} of {len(book['specs'])} inputs still assumed" in state
          and f"{documented} to document" in state
          and book["cfg"]["partner"] in state, f"{tag}: state line reads {state!r}")
    out["state"] = state
    first, last = book["dash"]["next"]
    open_inputs = [s["label"] for s in book["specs"] if s["status"] != "confirmed"]
    listed = [dash.cell(row=r, column=7).value for r in range(first, last + 1)]
    listed = [v for v in listed if v]
    ck.ok(listed == (open_inputs or ["All inputs confirmed"]), f"{tag}: Next lists {listed}")
    first, last = book["dash"]["actuals"]
    for r in range(first, last + 1):
        ck.ok(dash.cell(row=r, column=3).value == NO_DATA, f"{tag}: opening tab actual row {r}")
        ck.ok(dash.cell(row=r, column=4).value in (None, ""), f"{tag}: opening tab variance row {r}")
    actuals = wb[TAB_ACTUALS]
    for i in range(n):
        ck.ok(actuals.cell(row=2 + i, column=9).value == NO_DATA
              and actuals.cell(row=2 + i, column=11).value == NO_DATA, f"{tag}: Actuals row {2 + i}")
        ck.close(actuals.cell(row=2 + i, column=8).value, ref["Base"]["revenue"][i],
                 f"{tag}: Actuals base forecast, quarter {i + 1}")

    if deal_type == "resale":
        pricing = wb[TAB_PRICING]
        cell = {k: pricing[v.replace("$", "")].value for k, v in book["pricing"].items()}
        cost, markup = values["unit_cost"], values["markup"]
        price = cost * (1 + markup)
        ck.close(cell["price"], price, f"{tag}: our price")
        ck.close(cell["gm"], price - cost, f"{tag}: gross margin per unit")
        ck.close(cell["gm_pct"], markup / (1 + markup), f"{tag}: gross margin percent")
        variable = price * values["payment_cost_rate"] + values["other_cost_per_unit"]
        ck.close(cell["contrib"], price - cost - variable, f"{tag}: contribution per unit")
        prices = sorted(c["price"] for c in book["comps"])
        median = (prices[len(prices) // 2] + prices[(len(prices) - 1) // 2]) / 2
        ck.close(cell["low"], prices[0], f"{tag}: market low")
        ck.close(cell["median"], median, f"{tag}: market median")
        ck.close(cell["high"], prices[-1], f"{tag}: market high")
        ck.close(cell["vs_median"], price / median - 1, f"{tag}: our price against the median")
        for scen in SCENARIOS:
            ck.close(dash[book["dash"]["gm_pct"][scen]].value, markup / (1 + markup),
                     f"{tag}: opening tab gross margin percent, {scen}")
            ck.close(dash[book["dash"]["markup"][scen]].value, markup, f"{tag}: opening tab markup, {scen}")
        out.update(price=cell["price"], gm_pct=cell["gm_pct"], markup=markup, cost=cost)

        # Change the one markup cell and recalculate: the price and the revenue must follow.
        edited = load_workbook(path)
        new_markup = markup + 0.25
        edited[TAB_INPUTS].cell(row=book["inp_row"]["markup"], column=2).value = new_markup
        changed = os.path.join(work, f"markup-{tag}.xlsx")
        edited.save(changed)
        wb2 = load_workbook(recalculate(changed, os.path.join(work, "calc-markup-" + tag)), data_only=True)
        _no_errors(wb2, ck, tag + " (markup changed)")
        new_price = wb2[TAB_PRICING][book["pricing"]["price"].replace("$", "")].value
        ck.close(new_price, cost * (1 + new_markup), f"{tag}: price after changing Markup")
        ck.ok(new_price != cell["price"], f"{tag}: changing Markup changes the price")
        values2 = dict(values, markup=new_markup)
        ref2 = reference_model(deal_type, values2, multipliers(book["scen"]), n)
        ck.close(wb2[TAB_DASH][book["dash"]["y1"]["Base"]].value, _aggregate(ref2["Base"], "revenue", 0, 3),
                 f"{tag}: year 1 Base after changing Markup")
        out.update(new_markup=new_markup, new_price=new_price)

    # Type one actual and recalculate: the variance and the reading must follow.
    edited = load_workbook(path)
    base_q1 = ref["Base"]["revenue"][0]
    edited[TAB_ACTUALS]["C2"].value = round(base_q1 * 0.8, 2)
    edited[TAB_ACTUALS]["C3"].value = round(ref["Base"]["revenue"][1] * 1.05, 2)
    changed = os.path.join(work, f"actuals-{tag}.xlsx")
    edited.save(changed)
    wb3 = load_workbook(recalculate(changed, os.path.join(work, "calc-actuals-" + tag)), data_only=True)
    _no_errors(wb3, ck, tag + " (actuals typed)")
    a3, d3 = wb3[TAB_ACTUALS], wb3[TAB_DASH]
    ck.close(a3["I2"].value, round(base_q1 * 0.8, 2) - base_q1, f"{tag}: variance of quarter 1")
    ck.ok(a3["K2"].value == "watch" and a3["K3"].value == "on plan" and a3["K4"].value == NO_DATA,
          f"{tag}: readings are {a3['K2'].value}, {a3['K3'].value}, {a3['K4'].value}")
    first = book["dash"]["actuals"][0]
    ck.close(d3.cell(row=first, column=3).value, round(base_q1 * 0.8, 2), f"{tag}: opening tab actual")
    ck.ok(d3.cell(row=first, column=5).value == "watch" and d3.cell(row=first + 2, column=3).value == NO_DATA,
          f"{tag}: opening tab reading")
    return out


def selftest(with_recalc=False, keep=None):
    ck = Checks()
    work = keep or tempfile.mkdtemp(prefix="partner-model-selftest-")
    os.makedirs(work, exist_ok=True)
    date = dt.date(2027, 1, 4)
    report = []
    if with_recalc and not find_office():
        print("LibreOffice is not installed: the recalculation is skipped, structure checks only.")
        with_recalc = False
    try:
        for deal_type in DEAL_TYPES:
            for variant, data, count in (("placeholders", None, 8), ("inputs", SAMPLE_INPUTS[deal_type], 6)):
                tag = f"{deal_type}-{variant}"
                path = os.path.join(work, f"{tag}.xlsx")
                book = make(deal_type, path, data=json.loads(json.dumps(data)) if data else None,
                            date=date, count=count, force=True)
                ref = check_structure(path, book, ck, tag)
                check_chart(path, ck, tag)
                statuses = [s["status"] for s in book["specs"]]
                if data is None:
                    ck.ok(set(statuses) == {"assumed"}, f"{tag}: every placeholder is assumed")
                    ck.ok(all(c["status"] == "assumed" for c in book["comps"]), f"{tag}: comparables assumed")
                else:
                    filled = [k for k in data if k not in ("scenarios", "comparables")]
                    ck.ok(statuses.count("assumed") == len(statuses) - len(filled), f"{tag}: inputs filled")
                line = f"{tag}: year 1 Base {sum(ref['Base']['revenue'][:4]):,.2f} (reference)"
                if with_recalc:
                    got = check_values(path, book, ck, tag, work)
                    line = (f"{tag}: year 1 Low {got['y1']['Low']:,.2f}, Base {got['y1']['Base']:,.2f}, "
                            f"High {got['y1']['High']:,.2f} (LibreOffice), "
                            f"Base {sum(ref['Base']['revenue'][:4]):,.2f} (Python)")
                    if deal_type == "resale":
                        line += (f"; price {got['price']:.2f} at markup {got['markup']:.0%}, "
                                 f"{got['new_price']:.2f} at {got['new_markup']:.0%}, "
                                 f"gross margin {got['gm_pct']:.2%}")
                report.append(line)

        # Same arguments, same bytes. An existing file is not replaced without --force.
        a, b = os.path.join(work, "same-a.xlsx"), os.path.join(work, "same-b.xlsx")
        make("resale", a, date=date, force=True)
        make("resale", b, date=date, force=True)
        digest = [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (a, b)]
        ck.ok(digest[0] == digest[1], "two builds with the same arguments differ")
        try:
            make("resale", a, date=date)
            ck.ok(False, "an existing file was replaced without --force")
        except ModelError:
            ck.ok(True, "")
        for bad in ({"users": {"value": -1}}, {"nope": {"value": 1}}, {"conversion_rate": {"value": 2}},
                    {"users": {"value": 5, "status": "confirmed"}}, {"users": {"value": True}}):
            try:
                resolve_inputs("referral", "CHF", bad)
                ck.ok(False, f"bad inputs accepted: {bad}")
            except ModelError:
                ck.ok(True, "")
        four = make("widget", os.path.join(work, "four.xlsx"), date=date, count=4, force=True)
        ck.ok("y2" not in four["dash"], "a four quarter model has no year 2 row")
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
        prog="build_partner_model.py",
        description="Build the revenue model workbook of one partner deal: Deal at a glance, Inputs, "
                    "Scenarios, Model, Pricing (resale only), Actuals, Notes. Every driver is typed once "
                    "on Inputs with its source and status; everything else is a formula.",
        epilog="With no --inputs the values are placeholders marked assumed. The same arguments and "
               "the same --date give the same file.")
    p.add_argument("--type", choices=DEAL_TYPES, help="the deal type")
    p.add_argument("--out", metavar="PATH.xlsx", help="the workbook to write")
    p.add_argument("--partner", default="Partner A", help='the partner\'s name (default "Partner A")')
    p.add_argument("--currency", default="CHF", help="currency code of every amount (default CHF)")
    p.add_argument("--start", default="2027-Q1", metavar="YYYY-Qn", help="first quarter (default 2027-Q1)")
    p.add_argument("--quarters", type=int, default=8, metavar="N", help="quarters to model, 4 to 20 (default 8)")
    p.add_argument("--inputs", metavar="FILE.json",
                   help='JSON of input key to {"value", "source", "status"}; see --template')
    p.add_argument("--date", metavar="YYYY-MM-DD", help="model date written in the workbook (default today)")
    p.add_argument("--force", action="store_true", help="replace --out if it exists")
    p.add_argument("--template", action="store_true",
                   help="print the JSON of inputs for --type, to fill and pass back with --inputs")
    p.add_argument("--selftest", action="store_true",
                   help="build every type in a temporary folder and check the written structure")
    p.add_argument("--recalc", action="store_true",
                   help="with --selftest: also recalculate with LibreOffice and check the values")
    p.add_argument("--keep", metavar="DIR", help="with --selftest: keep the built files in DIR")
    p.add_argument("--version", action="version", version=f"build_partner_model.py {VERSION}")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.selftest:
            return selftest(with_recalc=args.recalc, keep=args.keep)
        if not args.type:
            p.error("--type is required")
        if args.template:
            json.dump(template(args.type, args.currency.upper()), sys.stdout, indent=2)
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
        date = _check_date(args.date, "--date") if args.date else None
        book = make(args.type, args.out, partner=args.partner, currency=args.currency, start=args.start,
                    count=args.quarters, data=data, date=date, force=args.force)
        specs = book["specs"]
        assumed = sum(1 for s in specs if s["status"] == "assumed")
        print(f"wrote {args.out}: {args.type} deal with {book['cfg']['partner']}, "
              f"{len(book['cfg']['quarters'])} quarters from {book['cfg']['quarters'][0]}, "
              f"{assumed} of {len(specs)} inputs still assumed")
        return 0
    except ModelError as exc:
        sys.stderr.write(f"build_partner_model.py: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
