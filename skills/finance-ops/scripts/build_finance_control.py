#!/usr/bin/env python3
"""Build the finance control workbook of one company or group.

    python3 build_finance_control.py --template                         # the JSON to fill, on stdout
    python3 build_finance_control.py --data control.json --check        # validate, print the counted lines
    python3 build_finance_control.py --data control.json --out finance-control.xlsx
    python3 build_finance_control.py --data control.json --summary      # the figures of the one-page cost report, as Markdown
    python3 build_finance_control.py --add finance-control.xlsx --data rows.json          # the plan
    python3 build_finance_control.py --add finance-control.xlsx --data rows.json --write  # append the rows
    python3 build_finance_control.py --sample --out demo.xlsx
    python3 build_finance_control.py --selftest            # structure and figures, no office suite needed
    python3 build_finance_control.py --selftest --recalc   # plus a LibreOffice recalculation compared with the figures

Tabs, in this order: Costs at a glance, Decisions, Register, Budget vs actual, Cash by month, Actuals,
Claims, Notes.

The workbook is built once. After that rows are appended in place with --add, in the typed columns
only, and the file is never rebuilt: people may have edited it. Every amount in the reporting currency,
every status word, every count and the whole opening tab are formulas: no total is typed anywhere.
The same figures are computed here in Python (--check, --summary), so a recalculated workbook can be
compared with them (--selftest --recalc).

The model (--template): "company", "year", "as_of" (a fixed date, or empty for today), "currency",
"parameters" (tax_rate, reserve, optional_in_budget, variance_pct, variance_amount, renewal_days,
plan_ceiling), "rates" (currency, rate, source, date), the lists that shape the opening tab
("companies", "departments", "owners", "payment_methods") and one list of rows per tab: "register",
"actuals", "claims", "decisions". Dates are YYYY-MM-DD. An item of the register is its key: a payment
or a claim names it exactly, or names none.

Refused in any cell: a card number, a bank account number (IBAN), a password or a key. A payment method
is a label ("company card ending 1234"), never the number. A long number is refused only when its check
digit makes it a valid card number: an invoice number that happens to be one is written with its prefix. The script moves no money and reads no bank:
it writes a workbook from rows a person or an export gave it.

Standard library plus openpyxl. Formulas use functions that Excel, Google Sheets and LibreOffice all
have. The script refuses to overwrite an existing file unless --force.
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.formatting.rule import CellIsRule, FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as L
    from openpyxl.workbook.defined_name import DefinedName
    from openpyxl.worksheet.datavalidation import DataValidation
except ImportError:                                           # pragma: no cover
    sys.exit("openpyxl is needed: pip install openpyxl")

sys.dont_write_bytecode = True

GLANCE, DECISIONS, REGISTER, BVA, CASH, ACTUALS, CLAIMS, NOTES = TABS = [
    "Costs at a glance", "Decisions", "Register", "Budget vs actual", "Cash by month", "Actuals", "Claims", "Notes"]
FONT, SIZE, C_TEXT, C_HEADER, C_BAND = "Arial", 10, "000000", "E3E8EF", "F7F9FB"
CHIPS = {"green": ("D9EAD3", "274E13"), "amber": ("FCE8B2", "7F6000"), "red": ("F4CCCC", "990000")}
FMT_MONEY, FMT_DATE, FMT_PCT, FMT_INT = "#,##0.00", "yyyy-mm-dd", "0%", "0"

STATUSES = ["Active", "To activate", "Evaluating", "Possible", "Excluded", "Cancelled"]
TYPES = ["Base", "Optional"]
PERIODS = ["Month", "Year", "Once"]
YES_NO = ["Yes", "No"]
CLAIM_STATUSES = ["Draft", "Submitted", "Approved", "Paid", "Refused"]
DECISION_STATUSES = ["Open", "Decided"]
TONE = {"Active": "green", "To activate": "amber", "Evaluating": "amber", "Cancelled": "red", "Past": "red", "Due": "amber",
        "Later": "green", "Over": "red", "Under": "amber", "On budget": "green", "Matched": "green", "Unmatched": "amber",
        "Unknown item": "red", "Submitted": "amber", "Approved": "amber", "Paid": "green", "Refused": "red", "Open": "amber",
        "Decided": "green", "Late": "red", "Soon": "amber", "No date": "amber"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# key, header, width, kind. kind: text, list:<name>, money, num, int, date, f (a formula, never typed)
COLS = {
    REGISTER: [
        ("item", "Item", 30, "text"), ("supplier", "Supplier", 18, "text"), ("company", "Company", 16, "text"),
        ("department", "Department", 20, "text"), ("category", "Category", 16, "text"), ("owner", "Owner", 14, "text"),
        ("type", "Type", 10, TYPES), ("status", "Status", 12, STATUSES), ("qty", "Quantity", 9, "num"),
        ("price", "Unit price", 11, "money"), ("currency", "Currency", 9, "text"), ("tax_in_price", "Tax in price", 10, YES_NO),
        ("per", "Per", 8, PERIODS), ("annual", "Cost per year", 13, "f"), ("in_budget", "In budget", 13, "f"),
        ("paid_until", "Paid until", 11, "date"), ("paid_this_year", "Already paid for this year", 14, "money"),
        ("to_pay", "Still to pay this year", 13, "f"), ("renews_on", "Renews on", 11, "date"), ("notice_days", "Notice days", 8, "int"),
        ("auto_renewal", "Automatic renewal", 10, YES_NO), ("renewal", "Renewal", 9, "f"), ("decide_by", "Decide by", 11, "f"),
        ("pay_month", "Pay month", 7, "f"), ("payment_method", "Payment method", 22, "text"), ("paid_by", "Paid by", 14, "text"),
        ("source", "Price read from", 24, "text"), ("last_checked", "Last checked", 11, "date"),
        ("variance_reason", "Variance reason", 28, "text"), ("note", "Note", 30, "text")],
    ACTUALS: [
        ("date", "Date", 11, "date"), ("payee", "Payee", 24, "text"), ("amount", "Amount", 12, "money"), ("currency", "Currency", 9, "text"),
        ("in_currency", "In reporting currency", 14, "f"), ("item", "Item", 30, "text"), ("match", "Match", 12, "f"),
        ("department", "Department", 20, "f"), ("company", "Company", 16, "f"), ("month", "Month", 7, "f"),
        ("payment_method", "Payment method", 22, "text"), ("source", "Read from", 22, "text"), ("note", "Note", 30, "text")],
    CLAIMS: [
        ("claim", "Claim", 12, "text"), ("person", "Person", 16, "text"), ("date", "Date", 11, "date"), ("what", "What", 30, "text"),
        ("amount", "Amount", 12, "money"), ("currency", "Currency", 9, "text"), ("in_currency", "In reporting currency", 14, "f"),
        ("item", "Item", 30, "text"), ("receipt", "Receipt", 24, "text"), ("status", "Status", 11, CLAIM_STATUSES),
        ("paid_on", "Paid on", 11, "date"), ("note", "Note", 30, "text")],
    DECISIONS: [
        ("what", "To decide", 50, "text"), ("owner", "Owner", 16, "text"), ("by", "Decide by", 11, "date"),
        ("status", "Status", 10, DECISION_STATUSES), ("decision", "Decision", 40, "text"), ("decided_on", "Decided on", 11, "date"),
        ("when", "When", 9, "f")],
}
ROWS = {REGISTER: 300, ACTUALS: 1500, CLAIMS: 300, DECISIONS: 100}
MODEL_KEY = {REGISTER: "register", ACTUALS: "actuals", CLAIMS: "claims", DECISIONS: "decisions"}
NEED = {REGISTER: ("item", "status", "qty", "price", "currency", "per"), ACTUALS: ("date", "payee", "amount", "currency"),
        CLAIMS: ("claim", "person", "date", "what", "amount", "currency", "status"), DECISIONS: ("what", "status")}
PARAMS = {"tax_rate": 0.0, "reserve": 0.05, "optional_in_budget": "No", "variance_pct": 0.10, "variance_amount": 100,
          "renewal_days": 60, "plan_ceiling": ""}
TOP_KEYS = {"company", "year", "as_of", "currency", "parameters", "rates", "companies", "departments", "owners", "payment_methods",
            "register", "actuals", "claims", "decisions"}

SECRET = re.compile(r"(?i)\b(pass(word|wd|phrase)?|pwd|secret|token|api[ _-]?key|pin)\b\s*[:=]\s*\S{4,}")
DIGITS = re.compile(r"(?<![\w.])(?:\d[ -]?){12,18}\d(?![\w.])")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b")


class ControlError(Exception):
    pass


# ---------------------------------------------------------------------------------------------- the model

def luhn(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def iban_ok(text: str) -> bool:
    s = text.replace(" ", "")
    if not 15 <= len(s) <= 34:
        return False
    moved = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in moved)) % 97 == 1


def forbidden(value) -> str:
    """What a cell must never hold, as a word; '' when it is clean."""
    if not isinstance(value, str):
        return ""
    if SECRET.search(value):
        return "a password or a key"
    for hit in DIGITS.findall(value):
        digits = re.sub(r"\D", "", hit)
        if 13 <= len(digits) <= 19 and luhn(digits):
            return "a card number"
    for hit in IBAN.findall(value):
        if iban_ok(hit):
            return "a bank account number"
    return ""


def is_date(v) -> bool:
    try:
        return isinstance(v, str) and bool(dt.date.fromisoformat(v)) and len(v) == 10
    except ValueError:
        return False


def day(v):
    return dt.date.fromisoformat(v) if v else None


def number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validate(m) -> list:
    P = []
    if not isinstance(m, dict):
        return ["the model must be an object"]

    def scan(v, where):                                     # every text of the model, wherever it sits
        if isinstance(v, dict):
            for k, x in v.items():
                scan(x, f"{where}.{k}" if where else str(k))
        elif isinstance(v, list):
            for i, x in enumerate(v):
                scan(x, f"{where}[{i}]")
        elif forbidden(v) and not re.match(r"(register|actuals|claims|decisions)\[", where):
            P.append(f"{where}: holds {forbidden(v)}: it never enters the workbook")
    scan(m, "")
    for k in sorted(set(m) - TOP_KEYS):
        P.append(f"model: '{k}' is not a key of the model")
    if not m.get("company") or not isinstance(m.get("company"), str):
        P.append("model: no company")
    if not isinstance(m.get("year"), int) or not 2000 <= m["year"] <= 2100:
        P.append("model: year is a whole number, the budget year")
    if m.get("as_of") and not is_date(m["as_of"]):
        P.append("model: as_of is a date as YYYY-MM-DD, or empty for today")
    cur = m.get("currency")
    if not isinstance(cur, str) or not re.fullmatch(r"[A-Z]{3}", cur):
        P.append("model: currency is the three-letter code of the reporting currency")
    par = m.get("parameters", {})
    if not isinstance(par, dict):
        P.append("model: parameters must be an object")
        par = {}
    for k in sorted(set(par) - set(PARAMS)):
        P.append(f"parameters: '{k}' is not a parameter")
    for k in ("tax_rate", "reserve", "variance_pct"):
        if k in par and not (number(par[k]) and 0 <= par[k] <= 1):
            P.append(f"parameters: {k} is a share between 0 and 1")
    for k in ("variance_amount", "renewal_days"):
        if k in par and not (number(par[k]) and par[k] >= 0):
            P.append(f"parameters: {k} is a number, 0 or more")
    if par.get("optional_in_budget", "No") not in YES_NO:
        P.append("parameters: optional_in_budget is Yes or No")
    if par.get("plan_ceiling", "") != "" and not (number(par["plan_ceiling"]) and par["plan_ceiling"] >= 0):
        P.append("parameters: plan_ceiling is the amount the plan allows for the year, or empty")
    rates = {}
    for i, r in enumerate(m.get("rates", []) if isinstance(m.get("rates", []), list) else []):
        w = f"rates[{i}]"
        if not isinstance(r, dict) or not re.fullmatch(r"[A-Z]{3}", str(r.get("currency", ""))) or not (number(r.get("rate")) and r["rate"] > 0):
            P.append(f"{w}: a currency code and a rate above 0")
            continue
        if not r.get("source") or not is_date(r.get("date")):
            P.append(f"{w}: a rate carries where it was read and the date")
        rates[r["currency"]] = r["rate"]
    for key in ("companies", "departments", "owners", "payment_methods"):
        v = m.get(key, [])
        if not isinstance(v, list) or any(not isinstance(x, str) or not x for x in v) or len(set(v)) != len(v):
            P.append(f"model: {key} is a list of names, each once")
    items = set()
    for tab, key in MODEL_KEY.items():
        rows_ = m.get(key, [])
        if not isinstance(rows_, list):
            P.append(f"model: {key} must be a list")
            continue
        if len(rows_) > ROWS[tab]:
            P.append(f"model: {key} holds {len(rows_)} rows, the workbook is built for {ROWS[tab]}")
        kinds = {k: kind for k, _, _, kind in COLS[tab]}
        for i, x in enumerate(rows_):
            w = f"{key}[{i}]"
            if not isinstance(x, dict):
                P.append(f"{w}: not an object")
                continue
            for k in sorted(set(x) - set(kinds)):
                P.append(f"{w}: '{k}' is not a column of {tab}")
            for k in NEED[tab]:
                if x.get(k) in (None, ""):
                    P.append(f"{w}: no {k}")
            for k, v in x.items():
                kind = kinds.get(k)
                if kind == "f":
                    P.append(f"{w}: {k} is computed by the workbook, never typed")
                elif v in (None, ""):
                    continue
                elif isinstance(kind, list) and v not in kind:
                    P.append(f"{w}: {k} must be one of: {', '.join(kind)}")
                elif kind == "date" and not is_date(v):
                    P.append(f"{w}: {k} is a date as YYYY-MM-DD")
                elif kind in ("money", "num") and not (number(v) and (v >= 0 or tab == ACTUALS)):
                    P.append(f"{w}: {k} is a number" + ("" if tab == ACTUALS else ", 0 or more"))
                elif kind == "int" and not (isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 730):
                    P.append(f"{w}: {k} is a whole number of days")
                elif kind == "text":
                    bad = forbidden(v) if isinstance(v, str) else "a value that is not text"
                    if bad:
                        P.append(f"{w}: {k} holds {bad}: it never enters the workbook. A payment method is a label, never the number")
                    elif len(v) > 300 or "\n" in v:
                        P.append(f"{w}: {k} is one plain line, 300 characters at most")
            c = x.get("currency")
            if c and c != cur and c not in rates:
                P.append(f"{w}: no rate for {c}: add it under rates, with its source and date")
            if tab == REGISTER and isinstance(x.get("item"), str):
                if x["item"].lower() in items:
                    P.append(f"{w}: the item '{x['item'][:60]}' is listed twice: an item is the key of the register")
                items.add(x["item"].lower())
    for key in ("actuals", "claims"):
        for i, x in enumerate(m.get(key, []) if isinstance(m.get(key), list) else []):
            if isinstance(x, dict) and x.get("item") and str(x["item"]).lower() not in items:
                P.append(f"{key}[{i}]: the item '{str(x['item'])[:60]}' is not in the register: name it exactly, or leave it empty")
    return P


def compute(m: dict) -> dict:
    """The figures of the opening tab, computed the way the formulas compute them."""
    par = {**PARAMS, **m.get("parameters", {})}
    cur, year = m["currency"], m["year"]
    as_of = day(m.get("as_of")) or dt.date.today()
    fx = {r["currency"]: r["rate"] for r in m.get("rates", [])}
    elapsed = 12 if as_of.year > year else 0 if as_of.year < year else as_of.month

    def rate(c):
        return 1 if c == cur else fx.get(c, 0)

    paid_by_item, unmatched, paid_total, by_month = {}, 0.0, 0.0, [0.0] * 12
    names = {x["item"].lower() for x in m.get("register", [])}
    for a in m.get("actuals", []):
        d = day(a["date"])
        if d.year != year:
            continue
        v = a["amount"] * rate(a["currency"])
        paid_total += v
        by_month[d.month - 1] += v
        if a.get("item") and a["item"].lower() in names:
            paid_by_item[a["item"].lower()] = paid_by_item.get(a["item"].lower(), 0) + v
        else:
            unmatched += v
    lines, planned_month = [], [0.0] * 12
    for x in m.get("register", []):
        annual = x["qty"] * x["price"] * rate(x["currency"]) * (1 + par["tax_rate"] if x.get("tax_in_price") == "No" else 1) * (12 if x["per"] == "Month" else 1)
        out = x["status"] in ("Excluded", "Cancelled") or (x.get("type") == "Optional" and par["optional_in_budget"] != "Yes")
        in_budget = 0 if out else annual
        to_pay = max(in_budget - (x.get("paid_this_year") or 0), 0)
        renews = day(x.get("renews_on"))
        pay_month = renews.month if renews else 1
        if x["per"] == "Month":
            to_date = to_pay * elapsed / 12
            for k in range(12):
                planned_month[k] += to_pay / 12
        else:
            to_date = to_pay if pay_month <= elapsed else 0
            planned_month[pay_month - 1] += to_pay
        paid = paid_by_item.get(x["item"].lower(), 0)
        var = paid - to_date
        flag = ("Over" if var > par["variance_amount"] and var > to_date * par["variance_pct"] else
                "Under" if -var > par["variance_amount"] and -var > to_date * par["variance_pct"] else "On budget")
        renewal = ""
        if renews and x["status"] not in ("Cancelled", "Excluded"):
            renewal = "Past" if renews < as_of else "Due" if (renews - as_of).days <= par["renewal_days"] else "Later"
        lines.append({**x, "annual": annual, "in_budget": in_budget, "to_pay": to_pay, "to_date": to_date, "paid": paid, "variance": var,
                      "flag": flag, "renewal": renewal, "estimate": paid + max(to_pay - to_date, 0)})
    base = sum(x["in_budget"] for x in lines)
    active = sum(x["annual"] for x in lines if x["status"] == "Active")
    claims = m.get("claims", [])
    return {
        "as_of": as_of.isoformat(), "months_elapsed": elapsed, "lines": lines,
        "budget": base * (1 + par["reserve"]), "reserve": base * par["reserve"],
        "room": "" if par["plan_ceiling"] == "" else par["plan_ceiling"] - base * (1 + par["reserve"]),
        "active_year": active, "active_month": active / 12,
        "already_paid": sum(x.get("paid_this_year") or 0 for x in lines), "to_pay": sum(x["to_pay"] for x in lines),
        "paid_to_date": paid_total, "planned_to_date": sum(x["to_date"] for x in lines),
        "variance_to_date": paid_total - sum(x["to_date"] for x in lines),
        "estimate": sum(x["estimate"] for x in lines) + unmatched, "unmatched": unmatched,
        "planned_by_month": planned_month, "paid_by_month": by_month,
        "renewals": sum(1 for x in lines if x["renewal"] in ("Due", "Past")),
        "over": sum(1 for x in lines if x["flag"] == "Over"),
        "no_reason": sum(1 for x in lines if x["flag"] in ("Over", "Under") and not x.get("variance_reason")),
        "unmatched_rows": sum(1 for a in m.get("actuals", []) if not a.get("item") or a["item"].lower() not in names),
        "no_owner": sum(1 for x in lines if not x.get("owner")),
        "no_method": sum(1 for x in lines if x["status"] == "Active" and not x.get("payment_method")),
        "paid_by_person": sum(1 for x in lines if x["status"] == "Active" and x.get("paid_by") not in (None, "", "Company")),
        "claims_open": sum(1 for c in claims if c["status"] in ("Submitted", "Approved")),
        "claims_open_amount": sum(c["amount"] * rate(c["currency"]) for c in claims if c["status"] in ("Submitted", "Approved")),
        "decisions_open": sum(1 for d in m.get("decisions", []) if d["status"] == "Open"),
    }


def money(v) -> str:
    return f"{v:,.2f}".replace(",", "'") if number(v) else str(v)


def counted_lines(m: dict) -> list:
    f = compute(m)
    return [
        f"finance control: costs {len(f['lines'])} (active {sum(1 for x in f['lines'] if x['status'] == 'Active')}), payments {len(m.get('actuals', []))} "
        f"(matched to no cost {f['unmatched_rows']}), claims {len(m.get('claims', []))} (to settle {f['claims_open']}), open decisions {f['decisions_open']}",
        f"finance control figures, {m['currency']}, state at {f['as_of']}: budget with reserve {money(f['budget'])}, active per month "
        f"{money(f['active_month'])}, already paid {money(f['already_paid'])}, still to pay {money(f['to_pay'])}, paid to date "
        f"{money(f['paid_to_date'])}, planned to date {money(f['planned_to_date'])}, latest estimate {money(f['estimate'])}",
        f"finance control attention: renewals due or past {f['renewals']}, over budget {f['over']}, variances with no reason {f['no_reason']}, "
        f"costs with no owner {f['no_owner']}, with no payment method {f['no_method']}, paid by a person {f['paid_by_person']}",
    ]


def summary(m: dict) -> str:
    f, cur = compute(m), m["currency"]
    out = [f"# {m['company']}: costs and budget {m['year']}, state at {f['as_of']}", "",
           f"Amounts in {cur}, as paid. Computed from the model; the workbook shows the same figures by formula.", "",
           "| | |", "|---|---:|",
           f"| Budget of the year, with reserve | {money(f['budget'])} |", f"| Active costs today, per year | {money(f['active_year'])} |",
           f"| Active costs today, per month | {money(f['active_month'])} |", f"| Already paid for this year | {money(f['already_paid'])} |",
           f"| Still to pay this year | {money(f['to_pay'])} |", f"| Still to pay, per month over the year | {money(f['to_pay'] / 12)} |",
           f"| Paid to date | {money(f['paid_to_date'])} |",
           f"| Planned to date | {money(f['planned_to_date'])} |", f"| Variance to date | {money(f['variance_to_date'])} |",
           f"| Latest estimate, cash this year | {money(f['estimate'])} |"]
    if f["room"] != "":
        out.append(f"| Room under the ceiling of the plan | {money(f['room'])} |")
    due = [x for x in f["lines"] if x["renewal"] in ("Due", "Past")]
    if due:
        out += ["", "## Renewals due or past", "", "| Item | Renews on | Notice days | Cost per year | Automatic renewal |", "|---|---|---:|---:|---|"]
        out += [f"| {x['item']} | {x['renews_on']} | {x.get('notice_days', '')} | {money(x['annual'])} | {x.get('auto_renewal', '')} |"
                for x in sorted(due, key=lambda x: x["renews_on"])]
    off = [x for x in f["lines"] if x["flag"] in ("Over", "Under")]
    if off:
        out += ["", "## Off budget to date", "", "| Item | Planned to date | Paid to date | Variance | Reason |", "|---|---:|---:|---:|---|"]
        out += [f"| {x['item']} | {money(x['to_date'])} | {money(x['paid'])} | {money(x['variance'])} | {x.get('variance_reason') or 'to explain'} |" for x in off]
    out += ["", *("- " + line for line in counted_lines(m)), ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- the workbook

def _fill(colour):
    return PatternFill("solid", start_color=colour, end_color=colour)


def put(ws, row, col, value=None, *, bold=False, fill=None, fmt=None, size=SIZE, right=False):
    c = ws.cell(row=row, column=col)
    if value is not None:
        c.value = value
    c.font = Font(name=FONT, size=size, bold=bold, color=C_TEXT)
    if fill:
        c.fill = _fill(fill)
    c.alignment = Alignment(vertical="top", wrap_text=False, horizontal="right" if right else None)
    if fmt:
        c.number_format = fmt
    return c


def chips(ws, rng, words):
    for word in words:
        if word in TONE:
            bg, fg = CHIPS[TONE[word]]
            ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{word}"'], fill=_fill(bg), font=Font(color=fg)))


def name(wb, label, ref):
    wb.defined_names[label] = DefinedName(label, attr_text=ref)


def col(tab, key) -> str:
    return L([k for k, _, _, _ in COLS[tab]].index(key) + 1)


def rng(tab, key, absolute=True) -> str:
    c, n = col(tab, key), ROWS[tab] + 1
    return f"'{tab}'!${c}$2:${c}${n}" if absolute else f"{c}2:{c}{n}"


def formula(tab, key, r) -> str:
    """The formula of a computed column, on row r."""
    me = lambda k: f"{col(tab, k)}{r}"
    fx = lambda c: f'IF({c}=Currency,1,IFERROR(VLOOKUP({c},FxTable,2,FALSE),0))'
    reg = lambda k: rng(REGISTER, k)
    if tab == REGISTER:
        a = me("item")
        return {
            "annual": f'=IF({a}="","",{me("qty")}*{me("price")}*{fx(me("currency"))}*IF({me("tax_in_price")}="No",1+TaxRate,1)*IF({me("per")}="Month",12,1))',
            "in_budget": f'=IF({a}="","",IF(OR({me("status")}="Excluded",{me("status")}="Cancelled",AND({me("type")}="Optional",OptionalInBudget<>"Yes")),0,{me("annual")}))',
            "to_pay": f'=IF({a}="","",MAX({me("in_budget")}-{me("paid_this_year")},0))',
            "renewal": f'=IF(OR({a}="",{me("renews_on")}="",{me("status")}="Cancelled",{me("status")}="Excluded"),"",IF({me("renews_on")}<AsOf,"Past",IF({me("renews_on")}-AsOf<=RenewalDays,"Due","Later")))',
            "decide_by": f'=IF(OR({a}="",{me("renews_on")}=""),"",{me("renews_on")}-{me("notice_days")})',
            "pay_month": f'=IF({a}="","",IF({me("renews_on")}="",1,MONTH({me("renews_on")})))',
        }[key]
    if tab == ACTUALS:
        a = me("date")
        look = lambda k: f'=IF(OR({a}="",{me("match")}<>"Matched"),"",INDEX({reg(k)},MATCH({me("item")},{reg("item")},0)))'
        return {
            "in_currency": f'=IF({a}="","",{me("amount")}*{fx(me("currency"))})',
            "match": f'=IF({a}="","",IF({me("item")}="","Unmatched",IF(COUNTIF({reg("item")},{me("item")})>0,"Matched","Unknown item")))',
            "department": look("department"), "company": look("company"),
            "month": f'=IF({a}="","",IF(YEAR({a})=Year,MONTH({a}),0))',
        }[key]
    if tab == CLAIMS:
        return f'=IF({me("claim")}="","",{me("amount")}*{fx(me("currency"))})'
    if tab == DECISIONS:
        return (f'=IF(OR({me("what")}="",{me("status")}="Decided"),"",IF({me("by")}="","No date",IF({me("by")}<AsOf,"Late",'
                f'IF({me("by")}-AsOf<=14,"Soon","Later"))))')
    raise KeyError(key)


def list_tab(wb, tab, rows_):
    ws = wb.create_sheet(tab)
    cols, n = COLS[tab], ROWS[tab]
    for i, (key, head, width, kind) in enumerate(cols, 1):
        put(ws, 1, i, head, bold=True, fill=C_HEADER)
        ws.column_dimensions[L(i)].width = width
        span = f"{L(i)}2:{L(i)}{n + 1}"
        if isinstance(kind, list):
            dv = DataValidation(type="list", formula1='"' + ",".join(kind) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(span)
            chips(ws, span, kind)
        elif kind == "f":
            chips(ws, span, TONE)
    ws.conditional_formatting.add(f"A2:{L(len(cols))}{n + 1}", FormulaRule(formula=['AND($A2<>"",MOD(ROW(),2)=1)'], fill=_fill(C_BAND)))
    for k in range(n):
        r, x = k + 2, rows_[k] if k < len(rows_) else {}
        for i, (key, _, _, kind) in enumerate(cols, 1):
            if kind == "f":
                fmt = FMT_DATE if key == "decide_by" else FMT_INT if key in ("pay_month", "month") else FMT_MONEY
                put(ws, r, i, formula(tab, key, r), fmt=fmt)
            else:
                v = x.get(key)
                if kind == "date":
                    put(ws, r, i, day(v) if v else None, fmt=FMT_DATE)
                elif kind in ("money", "num"):
                    put(ws, r, i, v if v not in (None, "") else None, fmt=FMT_MONEY if kind == "money" else "0.##")
                elif kind == "int":
                    put(ws, r, i, v if v not in (None, "") else None, fmt=FMT_INT)
                else:
                    put(ws, r, i, v if v not in (None, "") else None)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{L(len(cols))}{n + 1}"
    return ws


def bva_tab(wb):
    ws = wb.create_sheet(BVA)
    heads = [("Item", 30), ("Department", 20), ("Owner", 14), ("Status", 12), ("To pay this year", 14), ("Planned to date", 14),
             ("Paid to date", 14), ("Variance", 12), ("Variance %", 10), ("Check", 11), ("Reason", 30), ("Latest estimate", 14)]
    for i, (h, w) in enumerate(heads, 1):
        put(ws, 1, i, h, bold=True, fill=C_HEADER)
        ws.column_dimensions[L(i)].width = w
    n = ROWS[REGISTER]
    act = lambda k: rng(ACTUALS, k)
    for k in range(n):
        r = k + 2
        R = lambda key: f"'{REGISTER}'!{col(REGISTER, key)}{r}"
        live = f'$A{r}=""'
        put(ws, r, 1, f'=IF({R("item")}="","",{R("item")})')
        put(ws, r, 2, f'=IF({live},"",{R("department")}&"")')
        put(ws, r, 3, f'=IF({live},"",{R("owner")}&"")')
        put(ws, r, 4, f'=IF({live},"",{R("status")}&"")')
        put(ws, r, 5, f'=IF({live},"",{R("to_pay")})', fmt=FMT_MONEY)
        put(ws, r, 6, f'=IF({live},"",IF({R("per")}="Month",E{r}*MonthsElapsed/12,IF({R("pay_month")}<=MonthsElapsed,E{r},0)))', fmt=FMT_MONEY)
        put(ws, r, 7, f'=IF({live},"",SUMIFS({act("in_currency")},{act("item")},$A{r},{act("month")},">0"))', fmt=FMT_MONEY)
        put(ws, r, 8, f'=IF({live},"",G{r}-F{r})', fmt=FMT_MONEY)
        put(ws, r, 9, f'=IF(OR({live},F{r}=0),"",H{r}/F{r})', fmt=FMT_PCT)
        put(ws, r, 10, f'=IF({live},"",IF(AND(H{r}>VarianceAmount,H{r}>F{r}*VariancePct),"Over",IF(AND(-H{r}>VarianceAmount,-H{r}>F{r}*VariancePct),"Under","On budget")))')
        put(ws, r, 11, f'=IF({live},"",{R("variance_reason")}&"")')
        put(ws, r, 12, f'=IF({live},"",G{r}+MAX(E{r}-F{r},0))', fmt=FMT_MONEY)
    chips(ws, f"D2:D{n + 1}", STATUSES)
    chips(ws, f"J2:J{n + 1}", ["Over", "Under", "On budget"])
    ws.conditional_formatting.add(f"A2:L{n + 1}", FormulaRule(formula=['AND($A2<>"",MOD(ROW(),2)=1)'], fill=_fill(C_BAND)))
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:L{n + 1}"


def cash_tab(wb):
    ws = wb.create_sheet(CASH)
    heads = [("Month", 8), ("Name", 12), ("Planned", 14), ("Paid", 14), ("Difference", 14), ("Planned, running total", 18), ("Paid, running total", 18)]
    for i, (h, w) in enumerate(heads, 1):
        put(ws, 1, i, h, bold=True, fill=C_HEADER)
        ws.column_dimensions[L(i)].width = w
    per, to_pay, pay_month = (rng(REGISTER, k) for k in ("per", "to_pay", "pay_month"))
    for k, label in enumerate(MONTHS):
        r = k + 2
        put(ws, r, 1, k + 1, fmt=FMT_INT)
        put(ws, r, 2, label, fill=C_BAND if k % 2 else None)
        put(ws, r, 3, f'=SUMPRODUCT(({per}="Month")*1,{to_pay})/12+SUMPRODUCT(({per}<>"Month")*({pay_month}=A{r}),{to_pay})', fmt=FMT_MONEY)
        put(ws, r, 4, f'=SUMIFS({rng(ACTUALS, "in_currency")},{rng(ACTUALS, "month")},A{r})', fmt=FMT_MONEY)
        put(ws, r, 5, f"=D{r}-C{r}", fmt=FMT_MONEY)
        put(ws, r, 6, f"=SUM(C$2:C{r})", fmt=FMT_MONEY)
        put(ws, r, 7, f"=SUM(D$2:D{r})", fmt=FMT_MONEY)
    ws.freeze_panes = "A2"


def notes_tab(wb, m):
    ws = wb.create_sheet(NOTES)
    par = {**PARAMS, **m.get("parameters", {})}
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width, ws.column_dimensions["C"].width, ws.column_dimensions["D"].width = 34, 18, 70, 12
    for i, h in enumerate(["Value", "Is", "What it does"], 1):
        put(ws, 1, i, h, bold=True, fill=C_HEADER)
    as_of = day(m.get("as_of"))
    values = [
        ("Company", m["company"], "The company or group this workbook is about.", "Company", None),
        ("Year", m["year"], "The budget year. Payments of another year are listed and not counted.", "Year", FMT_INT),
        ("As of", as_of if as_of else "=TODAY()", "Today, unless a fixed date is typed here: it freezes the workbook on that day.", "AsOf", FMT_DATE),
        ("Reporting currency", m["currency"], "Every total is in this currency.", "Currency", None),
        ("Tax rate", par["tax_rate"], "Added to a price whose row says Tax in price: No.", "TaxRate", "0.0%"),
        ("Reserve", par["reserve"], "Added on top of the budget for what nobody listed.", "Reserve", FMT_PCT),
        ("Optional costs in the budget", par["optional_in_budget"], "Yes counts rows of type Optional in the budget; No leaves them out.", "OptionalInBudget", None),
        ("Variance, share", par["variance_pct"], "A line is off budget when it differs by more than this share and more than the amount below.", "VariancePct", FMT_PCT),
        ("Variance, amount", par["variance_amount"], "See above. Both must be passed, so small lines do not raise noise.", "VarianceAmount", FMT_MONEY),
        ("Renewal warning, days", par["renewal_days"], "A renewal this close reads Due.", "RenewalDays", FMT_INT),
        ("Ceiling in the plan", par["plan_ceiling"] if par["plan_ceiling"] != "" else None,
         "What the financial plan allows for these costs this year. Empty when no plan sets one.", "PlanCeiling", FMT_MONEY),
        ("Months elapsed", '=IF(YEAR(AsOf)>Year,12,IF(YEAR(AsOf)<Year,0,MONTH(AsOf)))', "Computed from As of.", "MonthsElapsed", FMT_INT),
    ]
    for k, (label, value, what, label_name, fmt) in enumerate(values):
        r = k + 2
        put(ws, r, 1, label)
        put(ws, r, 2, value, fmt=fmt)
        put(ws, r, 3, what)
        name(wb, label_name, f"'{NOTES}'!$B${r}")
    top = len(values) + 3
    for i, h in enumerate(["Currency", "Rate to the reporting currency", "Read from", "On"], 1):
        put(ws, top, i, h, bold=True, fill=C_HEADER)
    for k in range(12):
        r, x = top + 1 + k, (m.get("rates", []) + [{}] * 12)[k]
        put(ws, r, 1, x.get("currency"))
        put(ws, r, 2, x.get("rate"), fmt="0.0000")
        put(ws, r, 3, x.get("source"))
        put(ws, r, 4, day(x.get("date")) if x.get("date") else None, fmt=FMT_DATE)
    name(wb, "FxTable", f"'{NOTES}'!$A${top + 1}:$B${top + 12}")
    legend = top + 15
    put(ws, legend, 1, "How to read this workbook", bold=True, fill=C_HEADER)
    put(ws, legend, 2, None, fill=C_HEADER)
    put(ws, legend, 3, None, fill=C_HEADER)
    for k, text in enumerate([
        "Register: one row per cost that comes back (a subscription, a licence, a fee, rent, a service). The item is the key: a payment names it exactly.",
        "Cost per year counts twelve months for a monthly price. In budget leaves out Excluded, Cancelled and, unless the parameter says Yes, Optional rows.",
        "Already paid for this year is what was paid in advance before the year began; Still to pay this year is the rest. The comparison with payments is on cash.",
        "Budget vs actual: planned to date is the share of Still to pay that should have left by now; a yearly price counts in its pay month.",
        "Renewal: Past means the date has gone by and the row was not updated; Due means within the warning days. Decide by is the renewal less the notice.",
        "Actuals: one row per payment, as paid. Unmatched means it names no cost of the register; Unknown item means it names one that is not there.",
        "Nothing here is the company's books: amounts are read from invoices and exports, and the accounts stay with whoever keeps them.",
    ]):
        put(ws, legend + 1 + k, 1, text)
    return ws


def glance_tab(wb, m):
    ws = wb[GLANCE]
    for c, w in zip("ABCDEFGHIJ", (34, 15, 15, 15, 3, 34, 15, 15, 15, 3)):
        ws.column_dimensions[c].width = w
    put(ws, 1, 1, '=Company&": costs and budget "&Year&", state at "&TEXT(AsOf,"yyyy-mm-dd")&", "&Currency', bold=True, size=14)
    R = lambda k: rng(REGISTER, k)
    A = lambda k: rng(ACTUALS, k)
    n = ROWS[REGISTER] + 1
    bva = lambda c: f"'{BVA}'!${c}$2:${c}${n}"

    def block(top, left, title, rows_, heads=("",), fmt=FMT_MONEY):
        put(ws, top, left, title, bold=True, fill=C_HEADER)
        for i in range(1, max(len(r) for r in rows_) if rows_ else 2):
            put(ws, top, left + i, heads[i - 1] if i - 1 < len(heads) else "", bold=True, fill=C_HEADER, right=True)
        for k, row in enumerate(rows_):
            put(ws, top + 1 + k, left, row[0], fill=C_BAND if k % 2 else None)
            for i, v in enumerate(row[1:], 1):
                put(ws, top + 1 + k, left + i, v, fmt=fmt, fill=C_BAND if k % 2 else None)
        return top + len(rows_) + 2

    attention = [
        ("Renewals due or past", f'=COUNTIF({R("renewal")},"Due")+COUNTIF({R("renewal")},"Past")'),
        ("Lines over budget", f'=COUNTIF({bva("J")},"Over")'),
        ("Variances with no reason", f'=COUNTIFS({bva("J")},"Over",{bva("K")},"")+COUNTIFS({bva("J")},"Under",{bva("K")},"")'),
        ("Payments matched to no cost", f'=COUNTIF({A("match")},"Unmatched")+COUNTIF({A("match")},"Unknown item")'),
        ("Costs with no owner", f'=COUNTIFS({R("item")},"<>",{R("owner")},"")'),
        ("Active costs with no payment method", f'=COUNTIFS({R("status")},"Active",{R("payment_method")},"")'),
        ("Active costs paid by a person", f'=COUNTIFS({R("status")},"Active",{R("paid_by")},"<>Company",{R("paid_by")},"<>")'),
        ("Claims to settle", f'=COUNTIF({rng(CLAIMS, "status")},"Submitted")+COUNTIF({rng(CLAIMS, "status")},"Approved")'),
        ("Open decisions", f'=COUNTIF({rng(DECISIONS, "status")},"Open")'),
        ("Costs in a currency with no rate", f'=SUMPRODUCT(({R("currency")}<>"")*({R("currency")}<>Currency)*ISNA(MATCH({R("currency")},INDEX(FxTable,0,1),0)))'),
    ]
    end_a = block(3, 1, "Needs a decision", attention, fmt=FMT_INT)
    ws.conditional_formatting.add(f"B4:B{end_a - 2}", CellIsRule(operator="greaterThan", formula=["0"], fill=_fill(CHIPS["amber"][0]),
                                                                 font=Font(color=CHIPS["amber"][1])))
    year = [
        ("Budget of the year, with reserve", f'=SUM({R("in_budget")})*(1+Reserve)'),
        ("of which reserve", f'=SUM({R("in_budget")})*Reserve'),
        ("Ceiling in the plan", '=IF(PlanCeiling="","not set",PlanCeiling)'),
        ("Room under the ceiling", '=IF(PlanCeiling="","",PlanCeiling-G4)'),
        ("Active costs today, per year", f'=SUMIFS({R("annual")},{R("status")},"Active")'),
        ("Active costs today, per month", "=G8/12"),
        ("Already paid for this year", f'=SUM({R("paid_this_year")})'),
        ("Still to pay this year", f'=SUM({R("to_pay")})'),
        ("Paid to date", f'=SUMIFS({A("in_currency")},{A("month")},">0")'),
        ("Planned to date", f'=SUM({bva("F")})'),
        ("Variance to date", "=G12-G13"),
        ("Latest estimate, cash this year", f'=SUM({bva("L")})+SUMIFS({A("in_currency")},{A("match")},"Unmatched",{A("month")},">0")'
                                            f'+SUMIFS({A("in_currency")},{A("match")},"Unknown item",{A("month")},">0")'),
    ]
    end_b = block(3, 6, "The year", year)
    ws.conditional_formatting.add("G7", CellIsRule(operator="lessThan", formula=["0"], fill=_fill(CHIPS["red"][0]), font=Font(color=CHIPS["red"][1])))
    top = max(end_a, end_b)

    def by(title, key, names, left, top_):
        paid = key in ("department", "company", "payment_method")   # a payment carries these; its owner is the owner of its cost
        rows_ = []
        for k, x in enumerate(names):
            me = f"${L(left)}{top_ + 1 + k}"
            row = [x, f'=SUMIFS({R("in_budget")},{R(key)},{me})', f'=SUMIFS({R("annual")},{R(key)},{me},{R("status")},"Active")']
            rows_.append(row + ([f'=SUMIFS({A("in_currency")},{A(key)},{me},{A("month")},">0")'] if paid else []))
        first, last = top_ + 1, top_ + len(names)
        rest = lambda total, c: f"={total}-SUM({L(left + c)}{first}:{L(left + c)}{last})" if names else f"={total}"
        row = ["Other or not set", rest(f'SUM({R("in_budget")})', 1), rest(f'SUMIFS({R("annual")},{R("status")},"Active")', 2)]
        rows_.append(row + ([rest(f'SUMIFS({A("in_currency")},{A("month")},">0")', 3)] if paid else []))
        return block(top_, left, title, rows_, heads=("In budget", "Active today", "Paid to date")[:3 if paid else 2])

    e1 = by("By department", "department", m.get("departments", []), 1, top)
    e2 = by("By company", "company", m.get("companies", []), 6, top)
    top = max(e1, e2)
    e1 = by("By owner", "owner", m.get("owners", []), 1, top)
    e2 = by("By payment method", "payment_method", m.get("payment_methods", []), 6, top)
    top = max(e1, e2)
    status_rows = [(s, f'=COUNTIF({R("status")},A{top + 1 + k})', f'=SUMIFS({R("annual")},{R("status")},A{top + 1 + k})') for k, s in enumerate(STATUSES)]
    block(top, 1, "By status", status_rows, heads=("Costs", "Cost per year"))
    for k in range(len(STATUSES)):
        ws.cell(row=top + 1 + k, column=2).number_format = FMT_INT
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"
    landscape(ws)


def landscape(ws):
    """Printed, a tab is one page wide."""
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def build(m: dict) -> Workbook:
    problems = validate(m)
    if problems:
        raise ControlError("the model is refused:\n  " + "\n  ".join(problems))
    wb = Workbook()
    wb.active.title = GLANCE
    list_tab(wb, DECISIONS, m.get("decisions", []))
    list_tab(wb, REGISTER, m.get("register", []))
    bva_tab(wb)
    cash_tab(wb)
    list_tab(wb, ACTUALS, m.get("actuals", []))
    list_tab(wb, CLAIMS, m.get("claims", []))
    notes_tab(wb, m)
    glance_tab(wb, m)
    for tab in (DECISIONS, REGISTER, BVA, CASH, ACTUALS, CLAIMS):
        landscape(wb[tab])
    stamp = dt.datetime.combine(day(m.get("as_of")) or dt.date(m["year"], 1, 1), dt.time())
    wb.properties.creator, wb.properties.lastModifiedBy, wb.properties.title = "", "", f"{m['company']}: finance control {m['year']}"
    wb.properties.created = wb.properties.modified = stamp
    return wb


def add_rows(path: str, data: dict, write: bool) -> list:
    """Append rows to an existing workbook, in the typed columns only. Returns the plan."""
    wb = load_workbook(path)
    missing = [t for t in TABS if t not in wb.sheetnames]
    if missing:
        raise ControlError(f"{path} is not a finance control workbook: no tab {missing[0]}")
    for k in sorted(set(data) - set(MODEL_KEY.values())):
        raise ControlError(f"--add takes rows for: {', '.join(MODEL_KEY.values())}; not '{k}'")
    reg = wb[REGISTER]
    items = {str(reg.cell(row=r, column=1).value).lower() for r in range(2, ROWS[REGISTER] + 2) if reg.cell(row=r, column=1).value not in (None, "")}
    notes = wb[NOTES]
    cur = notes["B5"].value
    rates = {str(notes.cell(row=r, column=1).value) for r in range(2, notes.max_row + 1) if notes.cell(row=r, column=2).value not in (None, "")}
    plan, problems = [], []
    new_items = {str(x.get("item", "")).lower() for x in data.get("register", []) if isinstance(x, dict)}
    for tab, key in MODEL_KEY.items():
        rows_ = data.get(key, [])
        if not rows_:
            continue
        ws = wb[tab]
        kinds = {k: kind for k, _, _, kind in COLS[tab]}
        free = next((r for r in range(2, ROWS[tab] + 2) if ws.cell(row=r, column=1).value in (None, "")), None)
        for i, x in enumerate(rows_):
            w = f"{key}[{i}]"
            fake = {"company": "x", "year": 2000, "currency": cur, "rates": [{"currency": c, "rate": 1, "source": "workbook", "date": "2000-01-01"} for c in rates if re.fullmatch(r"[A-Z]{3}", c)],
                    key: [x]}
            if tab in (ACTUALS, CLAIMS) and isinstance(x, dict) and x.get("item"):
                fake["register"] = [{"item": x["item"], "status": "Active", "qty": 1, "price": 0, "currency": cur, "per": "Year"}] \
                    if str(x["item"]).lower() in items | new_items else []
            problems += [p.replace(f"{key}[0]", w) for p in validate(fake)]
            if tab == REGISTER and isinstance(x, dict) and str(x.get("item", "")).lower() in items:
                problems.append(f"{w}: the item '{str(x.get('item'))[:60]}' is already in the register: change its row there")
            if free is None or free > ROWS[tab] + 1:
                problems.append(f"{w}: {tab} has no empty row left")
                continue
            plan.append(f"{tab}, row {free}: " + ", ".join(f"{k} {x[k]}" for k in list(x)[:4] if isinstance(x, dict)))
            if write and not problems:
                for c, (k, _, _, kind) in enumerate(COLS[tab], 1):
                    if kind == "f" or x.get(k) in (None, ""):
                        continue
                    cell = ws.cell(row=free, column=c)
                    cell.value = day(x[k]) if kind == "date" else x[k]
            free += 1
    if problems:
        raise ControlError("the rows are refused, nothing was written:\n  " + "\n  ".join(problems))
    if write:
        wb.save(path)
    return plan


# ---------------------------------------------------------------------------------------------- sample, template, self-test

def template() -> dict:
    return {"company": "", "year": dt.date.today().year, "as_of": "", "currency": "CHF",
            "parameters": dict(PARAMS), "rates": [{"currency": "USD", "rate": 0, "source": "", "date": ""}],
            "companies": [], "departments": [], "owners": [], "payment_methods": [],
            "register": [{k: "" for k, _, _, kind in COLS[REGISTER] if kind != "f"}],
            "actuals": [{k: "" for k, _, _, kind in COLS[ACTUALS] if kind != "f"}],
            "claims": [{k: "" for k, _, _, kind in COLS[CLAIMS] if kind != "f"}],
            "decisions": [{k: "" for k, _, _, kind in COLS[DECISIONS] if kind != "f"}]}


def sample() -> dict:
    """A made-up group. No real company, supplier, person or price."""
    reg = lambda **x: {"company": "Company A", "type": "Base", "status": "Active", "qty": 1, "currency": "CHF", "tax_in_price": "Yes",
                       "paid_by": "Company", "payment_method": "Company card ending 0000", **x}
    return {
        "company": "Example Group", "year": 2027, "as_of": "2027-03-31", "currency": "CHF",
        "parameters": {"tax_rate": 0.08, "reserve": 0.05, "optional_in_budget": "No", "variance_pct": 0.10, "variance_amount": 50,
                       "renewal_days": 60, "plan_ceiling": 12000},
        "rates": [{"currency": "USD", "rate": 0.8, "source": "central bank reference rate", "date": "2027-01-04"}],
        "companies": ["Company A", "Company B"], "departments": ["Sales", "Engineering", "Administration"],
        "owners": ["Head of sales", "Head of engineering", "Office"],
        "payment_methods": ["Company card ending 0000", "Invoice"],
        "register": [
            reg(item="Mail and files, 5 seats", supplier="Supplier W", department="Administration", category="Workspace", owner="Office",
                qty=5, price=20, per="Month", source="price page, 2027-01-04", last_checked="2027-01-04"),
            reg(item="Code hosting, 2 seats", supplier="Supplier C", department="Engineering", category="Development", owner="Head of engineering",
                qty=2, price=5, currency="USD", per="Month", tax_in_price="No", source="invoice of January"),
            reg(item="Domain names", supplier="Supplier R", department="Engineering", category="Domains", owner="Head of engineering",
                price=240, per="Year", renews_on="2027-04-20", notice_days=30, auto_renewal="Yes", source="renewal notice"),
            reg(item="Design tool, team plan", supplier="Supplier D", department="Sales", category="Design", owner="Head of sales",
                price=900, per="Year", paid_until="2027-12-10", paid_this_year=900, renews_on="2027-12-10", notice_days=30, auto_renewal="Yes",
                paid_by="Head of sales", payment_method="", source="invoice of December 2026"),
            reg(item="Customer database", supplier="Supplier K", department="Sales", category="Sales tools", owner="Head of sales",
                status="To activate", qty=3, price=30, per="Month", source="offer of 2027-02-10"),
            reg(item="Security scanning", supplier="Supplier S", department="Engineering", category="Security", owner="",
                type="Optional", status="Evaluating", price=600, per="Year", company="Company B", source="price page, 2027-02-01"),
            reg(item="Old analytics", supplier="Supplier X", department="Sales", category="Analytics", owner="Head of sales",
                status="Cancelled", price=15, per="Month", source="invoice of 2026"),
        ],
        "actuals": [
            {"date": "2027-01-05", "payee": "Supplier W", "amount": 100, "currency": "CHF", "item": "Mail and files, 5 seats",
             "payment_method": "Company card ending 0000", "source": "card export, January"},
            {"date": "2027-02-05", "payee": "Supplier W", "amount": 100, "currency": "CHF", "item": "Mail and files, 5 seats",
             "payment_method": "Company card ending 0000", "source": "card export, February"},
            {"date": "2027-03-05", "payee": "Supplier W", "amount": 180, "currency": "CHF", "item": "Mail and files, 5 seats",
             "payment_method": "Company card ending 0000", "source": "card export, March", "note": "four seats added"},
            {"date": "2027-01-17", "payee": "Supplier C", "amount": 10.8, "currency": "USD", "item": "Code hosting, 2 seats",
             "payment_method": "Company card ending 0000", "source": "card export, January"},
            {"date": "2027-02-17", "payee": "Supplier C", "amount": 10.8, "currency": "USD", "item": "Code hosting, 2 seats",
             "payment_method": "Company card ending 0000", "source": "card export, February"},
            {"date": "2027-03-12", "payee": "Supplier Q", "amount": 49, "currency": "CHF", "payment_method": "Company card ending 0000",
             "source": "card export, March"},
            {"date": "2026-12-10", "payee": "Supplier D", "amount": 900, "currency": "CHF", "item": "Design tool, team plan",
             "payment_method": "", "source": "expense claim 1"},
        ],
        "claims": [
            {"claim": "Claim 1", "person": "Head of sales", "date": "2026-12-10", "what": "Design tool, team plan, one year", "amount": 900,
             "currency": "CHF", "item": "Design tool, team plan", "receipt": "invoice-design-2026-12.pdf", "status": "Paid", "paid_on": "2027-01-15"},
            {"claim": "Claim 2", "person": "Head of engineering", "date": "2027-03-02", "what": "Train to the customer workshop", "amount": 64,
             "currency": "CHF", "receipt": "ticket-2027-03-02.pdf", "status": "Submitted"},
        ],
        "decisions": [
            {"what": "Customer database: three seats or five", "owner": "Head of sales", "by": "2027-04-10", "status": "Open"},
            {"what": "Move the design tool to the company card", "owner": "Office", "by": "2027-03-15", "status": "Open"},
            {"what": "Cancel the old analytics", "owner": "Head of sales", "by": "2027-01-31", "status": "Decided", "decision": "Cancelled",
             "decided_on": "2027-01-20"},
        ],
    }


def recalculated(path: str, outdir: str) -> str:
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        raise ControlError("LibreOffice is not installed: soffice or libreoffice is not on the path")
    subprocess.run([office, "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", outdir, path],
                   check=True, capture_output=True, timeout=180, env={**os.environ, "HOME": outdir})
    return os.path.join(outdir, os.path.basename(path))


def selftest(recalc: bool) -> None:
    n = 0

    def ok(cond, what):
        nonlocal n
        if not cond:
            sys.exit(f"selftest FAILED: {what}")
        n += 1
        print(f"ok   {what}")

    def bad(change, needle, what):
        x = sample()
        change(x)
        ok(any(needle in p for p in validate(x)), f"refused: {what}")

    m = sample()
    ok(validate(m) == [], "the made-up model validates")
    f = compute(m)
    line = {x["item"]: x for x in f["lines"]}
    ok(abs(line["Mail and files, 5 seats"]["annual"] - 1200) < 1e-9 and abs(line["Code hosting, 2 seats"]["annual"] - 2 * 5 * 0.8 * 1.08 * 12) < 1e-9,
       "cost per year: twelve months, the rate of the currency, tax added where the price does not hold it")
    ok(line["Security scanning"]["in_budget"] == 0 and line["Old analytics"]["in_budget"] == 0 and line["Customer database"]["in_budget"] == 1080,
       "in budget: an optional row and a cancelled one are out, one to activate is in")
    ok(line["Design tool, team plan"]["to_pay"] == 0 and f["already_paid"] == 900, "a year paid in advance leaves nothing to pay this year")
    ok(f["months_elapsed"] == 3 and abs(line["Mail and files, 5 seats"]["to_date"] - 300) < 1e-9 and line["Domain names"]["to_date"] == 0,
       "planned to date: three twelfths of a monthly price; a yearly price counts from its pay month")
    ok(line["Mail and files, 5 seats"]["flag"] == "Over" and line["Customer database"]["flag"] == "Under" and line["Code hosting, 2 seats"]["flag"] == "On budget",
       "off budget needs both thresholds: 80 over on 300 is Over, 270 unpaid is Under, a few cents are nothing")
    ok(f["renewals"] == 1 and line["Domain names"]["renewal"] == "Due" and line["Design tool, team plan"]["renewal"] == "Later",
       "a renewal 20 days away is due; one in December is later")
    ok(abs(f["paid_to_date"] - (380 + 2 * 10.8 * 0.8 + 49)) < 1e-9 and f["unmatched_rows"] == 1 and abs(f["unmatched"] - 49) < 1e-9,
       "paid to date counts the year only, in the reporting currency; one payment names no cost")
    ok(f["no_owner"] == 1 and f["no_method"] == 1 and f["paid_by_person"] == 1 and f["claims_open"] == 1 and f["decisions_open"] == 2 and f["no_reason"] == 2,
       "attention: no owner, no payment method, paid by a person, a claim to settle, open decisions, variances to explain")
    ok(abs(f["budget"] - (1200 + 103.68 + 240 + 900 + 1080) * 1.05) < 1e-6 and abs(f["room"] - (12000 - f["budget"])) < 1e-9,
       "budget with reserve, and the room under the ceiling of the plan")
    ok(abs(sum(f["planned_by_month"]) - f["to_pay"]) < 1e-6 and abs(f["planned_by_month"][3] - (f["planned_by_month"][0] + 240)) < 1e-6,
       "cash by month adds up to what is still to pay; the domains fall in April")

    bad(lambda x: x["register"][0].update(payment_method="4111 1111 1111 1111"), "a card number", "a card number as payment method")
    bad(lambda x: x["register"][0].update(note="pay to CH93 0076 2011 6238 5295 7"), "a bank account number", "a bank account number in a note")
    bad(lambda x: x["actuals"][0].update(note="password: hunter2hunter2"), "a password or a key", "a password in a note")
    ok(forbidden("invoice 2027-000123456789") == "" and forbidden("order 1234567890123456") == "", "a long number that does not check as a card number is accepted")
    bad(lambda x: x["payment_methods"].append("4111 1111 1111 1111"), "a card number", "a card number in the list of payment methods")
    bad(lambda x: x["register"][0].update(status="Live"), "status must be one of", "a status outside the list")
    bad(lambda x: x["register"].append(dict(x["register"][0])), "listed twice", "the same item twice")
    bad(lambda x: x["register"][1].update(currency="EUR"), "no rate for EUR", "a currency with no rate")
    bad(lambda x: x["actuals"][0].update(item="Mail and files"), "is not in the register", "a payment that names a cost that is not there")
    bad(lambda x: x["register"][0].update(annual=5), "computed by the workbook", "a computed column typed by hand")
    bad(lambda x: x["rates"][0].pop("source"), "where it was read", "a rate with no source")
    bad(lambda x: x["parameters"].update(reserve=5), "a share between 0 and 1", "a reserve of 500 percent")

    wb = build(m)
    ok(wb.sheetnames == TABS and wb.sheetnames[0] == GLANCE, "eight tabs in order, opening on Costs at a glance")
    g = wb[GLANCE]
    typed = [c.coordinate for row in g.iter_rows() for c in row if number(c.value)]
    ok(not typed, f"no number is typed on the opening tab: every figure is a formula {typed[:3]}")
    reg = wb[REGISTER]
    ok(all(str(reg.cell(row=ROWS[REGISTER] + 1, column=i).value or "").startswith("=") == (kind == "f") for i, (_, _, _, kind) in enumerate(COLS[REGISTER], 1)),
       "formulas wait on every row of the register, in the computed columns only")
    ok({"Company", "Year", "AsOf", "Currency", "TaxRate", "Reserve", "OptionalInBudget", "VariancePct", "VarianceAmount", "RenewalDays", "PlanCeiling",
        "MonthsElapsed", "FxTable"} <= set(wb.defined_names), "named values on Notes")
    fills = {c.fill.start_color.rgb[-6:] for ws in wb for row in ws.iter_rows(max_row=60) for c in row if c.fill and c.fill.fill_type == "solid"}
    ok(fills <= {C_HEADER, C_BAND}, f"static fills are the header and the band only: {fills}")
    ok(all(ws.freeze_panes for ws in wb if ws.title != NOTES) and all(wb[t].auto_filter.ref for t in (REGISTER, ACTUALS, CLAIMS, DECISIONS, BVA)),
       "headers frozen, list tabs filtered")
    text = json.dumps(m) + summary(m) + __doc__ + " ".join(str(c.value) for ws in wb for row in ws.iter_rows(max_row=40) for c in row if isinstance(c.value, str))
    ok("\u2014" not in text and "\u2013" not in text, "no em dash and no en dash in the model, the summary or the workbook")
    ok("Renewals due or past" in summary(m) and "Domain names" in summary(m) and "to explain" in summary(m), "the summary lists the renewals and what is off budget")

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "finance-control.xlsx")
        wb.save(path)
        rows_ = {"actuals": [{"date": "2027-04-05", "payee": "Supplier W", "amount": 180, "currency": "CHF", "item": "Mail and files, 5 seats"}],
                 "register": [{"item": "Backup", "status": "To activate", "qty": 1, "price": 10, "currency": "CHF", "per": "Month"}]}
        plan = add_rows(path, rows_, write=False)
        ok(len(plan) == 2 and load_workbook(path)[ACTUALS].cell(row=9, column=1).value is None, "--add without --write shows the plan and writes nothing")
        add_rows(path, rows_, write=True)
        again = load_workbook(path)
        ok(again[ACTUALS].cell(row=9, column=2).value == "Supplier W" and again[REGISTER].cell(row=9, column=1).value == "Backup"
           and str(again[REGISTER].cell(row=9, column=col_index(REGISTER, "annual")).value).startswith("="),
           "--add --write appends in the first empty row, and the formulas of that row stay")
        for rows_bad, needle, what in (
                ({"actuals": [{"date": "2027-04-05", "payee": "x", "amount": 1, "currency": "CHF", "item": "No such cost"}]}, "is not in the register", "a payment for an unknown cost"),
                ({"register": [{"item": "Backup", "status": "Active", "qty": 1, "price": 1, "currency": "CHF", "per": "Month"}]}, "already in the register", "an item already there"),
                ({"actuals": [{"date": "2027-04-05", "payee": "x", "amount": 1, "currency": "CHF", "note": "4111111111111111"}]}, "a card number", "a card number")):
            try:
                add_rows(path, rows_bad, write=True)
                ok(False, f"--add refused: {what}")
            except ControlError as e:
                ok(needle in str(e), f"--add refused: {what}")
        if recalc:
            wb2 = build(m)
            p2 = os.path.join(tmp, "recalc-in.xlsx")
            wb2.save(p2)
            out = os.path.join(tmp, "out")
            os.mkdir(out)
            calc = load_workbook(recalculated(p2, out), data_only=True)
            gl = calc[GLANCE]
            got = {gl.cell(row=r, column=c).value: gl.cell(row=r, column=c + 1).value for r in range(3, 20) for c in (1, 6)}
            want = {"Renewals due or past": f["renewals"], "Lines over budget": f["over"], "Variances with no reason": f["no_reason"],
                    "Payments matched to no cost": f["unmatched_rows"], "Costs with no owner": f["no_owner"],
                    "Active costs with no payment method": f["no_method"], "Active costs paid by a person": f["paid_by_person"],
                    "Claims to settle": f["claims_open"], "Open decisions": f["decisions_open"], "Costs in a currency with no rate": 0,
                    "Budget of the year, with reserve": f["budget"], "Room under the ceiling": f["room"], "Active costs today, per month": f["active_month"],
                    "Already paid for this year": f["already_paid"], "Still to pay this year": f["to_pay"], "Paid to date": f["paid_to_date"],
                    "Planned to date": f["planned_to_date"], "Variance to date": f["variance_to_date"], "Latest estimate, cash this year": f["estimate"]}
            wrong = {k: (got.get(k), v) for k, v in want.items() if not number(got.get(k)) or abs(got[k] - v) > 0.005}
            ok(not wrong, f"recalculated by LibreOffice, the opening tab shows the figures computed here {wrong}")
            cash = calc[CASH]
            ok(all(abs((cash.cell(row=k + 2, column=3).value or 0) - f["planned_by_month"][k]) < 0.005 and
                   abs((cash.cell(row=k + 2, column=4).value or 0) - f["paid_by_month"][k]) < 0.005 for k in range(12)),
               "recalculated, cash by month matches month by month")
            errors = [f"{ws.title}!{c.coordinate}" for ws in calc for row in ws.iter_rows(max_row=40) for c in row if isinstance(c.value, str) and c.value.startswith("#")]
            ok(not errors, f"no formula error in the first rows of any tab {errors[:3]}")
    print(f"selftest: {n} checks passed" + ("" if recalc else " (add --recalc to compare with a LibreOffice recalculation)"))


def col_index(tab, key) -> int:
    return [k for k, _, _, _ in COLS[tab]].index(key) + 1


# ---------------------------------------------------------------------------------------------- command line

def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Build the finance control workbook of one company or group.")
    ap.add_argument("--data", help="the model, or with --add the rows to append, as JSON")
    ap.add_argument("--out", help="the workbook to write")
    ap.add_argument("--check", action="store_true", help="validate the model and print the counted lines")
    ap.add_argument("--summary", action="store_true", help="print the figures of the one-page cost report as Markdown")
    ap.add_argument("--add", metavar="WORKBOOK", help="append the rows of --data to an existing workbook; the plan, unless --write")
    ap.add_argument("--write", action="store_true", help="with --add: write the rows")
    ap.add_argument("--template", action="store_true", help="print the JSON to fill")
    ap.add_argument("--sample", action="store_true", help="use the made-up model")
    ap.add_argument("--force", action="store_true", help="overwrite an existing workbook")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--recalc", action="store_true", help="with --selftest: recalculate with LibreOffice and compare")
    a = ap.parse_args(argv)
    try:
        if a.selftest:
            return selftest(a.recalc)
        if a.template:
            print(json.dumps(template(), indent=2))
            return
        if a.sample:
            m = sample()
        elif a.data:
            with open(a.data, encoding="utf-8") as fh:
                m = json.load(fh)
        else:
            ap.error("give --data, --sample, --template or --selftest")
        if a.add:
            plan = add_rows(a.add, m, a.write)
            print("\n".join(plan))
            print(f"{'written' if a.write else 'plan only, nothing written (add --write)'}: {len(plan)} rows")
            return
        problems = validate(m)
        if problems:
            raise ControlError("the model is refused:\n  " + "\n  ".join(problems))
        if a.summary:
            print(summary(m))
        if a.check or not (a.out or a.summary):
            print("\n".join(counted_lines(m)))
        if a.out:
            if os.path.exists(a.out) and not a.force:
                raise ControlError(f"{a.out} exists: rows are added with --add, the file is never rebuilt. Use --force to replace it")
            build(m).save(a.out)
            print(f"ok   {a.out}: {len(m.get('register', []))} costs, {len(m.get('actuals', []))} payments, {len(m.get('claims', []))} claims")
    except ControlError as e:
        sys.exit(str(e))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read the input: {e}")


if __name__ == "__main__":
    main()
