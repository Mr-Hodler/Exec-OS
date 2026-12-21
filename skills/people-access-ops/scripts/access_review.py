#!/usr/bin/env python3
"""The access review: a people list against the accounts a directory holds.

    python3 access_review.py --people people-access-register.xlsx --directory export.csv --system Directory
    python3 access_review.py --people people.csv --directory export.json --map directory-map.json
    python3 access_review.py ... --domains company-a.example      # an account outside them is a guest
    python3 access_review.py ... --rows review-rows.json           # rows for build_access_register.py --update
    python3 access_review.py --print-map                           # the default map, to copy and edit
    python3 access_review.py --selftest

It reads two files and prints. It signs in nowhere and changes no account, group, licence or
permission: the fixes it prints are for the administrator.

--people is the register (tabs People, Matrix, Exceptions and the days on Notes are read) or a CSV
with the columns person, email, role, type, start, last_day. --directory is the export of one system,
CSV or JSON, with whatever column names that system uses: the map says which column is the account,
the person or email, the status, the last sign-in, multi-factor on or off, admin, groups and type,
and which words mean active, on, admin, guest, shared and service. A status, multi-factor or admin
value the map does not know stops the run, so nothing is guessed. A column the export does not have
is a check not run, and the output says so.

Findings, by severity:
  high    a person who left with an active account; an administrator without multi-factor sign-in;
          an administrator account with no person; admin where the matrix gives less
  medium  an account with no person; no multi-factor sign-in; access the matrix does not give;
          a shared account with no owner; a guest who is admin or unused; an exception expired or
          with no end date
  low     a guest; a shared account with its owner; a service account; an account not used for the
          period or never used
  info    each administrator; access covered by a live exception

Exit code: 0 no high finding, 1 at least one high finding, 2 the files or the map could not be read.
Standard library, plus openpyxl only when --people is a workbook. The same inputs and the same
--as-of give the same output.
"""

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import shutil
import sys
import tempfile

VERSION = "1.0.0"
SEVERITIES = ("high", "medium", "low", "info")
INACTIVE_DAYS = 90

DEFAULT_MAP = {
    "columns": {
        "account": ["account", "username", "user name", "login", "sign-in name", "user"],
        "email": ["email", "mail", "e-mail", "email address", "primary email"],
        "person": ["person", "name", "display name", "full name"],
        "status": ["status", "state", "account status", "enabled", "active"],
        "last_sign_in": ["last sign-in", "last sign in", "last login", "last activity", "last seen"],
        "mfa": ["mfa", "multi-factor", "second factor", "two-factor", "2fa", "two-step"],
        "admin": ["admin", "is admin", "administrator", "role"],
        "groups": ["groups", "member of", "teams"],
        "type": ["type", "kind", "account type", "user type"],
    },
    "active": ["active", "enabled", "true", "yes", "1"],
    "inactive": ["inactive", "disabled", "suspended", "blocked", "deleted", "archived", "false", "no", "0"],
    "mfa_on": ["on", "enabled", "enforced", "enrolled", "true", "yes", "1"],
    "mfa_off": ["off", "disabled", "not enrolled", "none", "false", "no", "0"],
    "admin_yes": ["admin", "administrator", "owner", "true", "yes", "1"],
    "admin_no": ["user", "member", "standard", "false", "no", "0"],
    "admin_groups": [],
    "types": {"guest": ["guest", "external"], "shared": ["shared", "functional", "generic"],
              "service": ["service", "bot", "application", "integration"]},
    "never": ["never", "-", "n/a", "none"],
    "groups_separator": ";",
    "date_formats": ["%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                     "%d.%m.%Y", "%d/%m/%Y"],
    "domains": [],
}
PEOPLE_COLUMNS = {"person": ["person", "name"], "email": ["email", "mail"], "role": ["role"],
                  "type": ["type"], "start": ["start", "start date"],
                  "last_day": ["last day", "last_day", "last working day", "end"]}
FIX = {
    "leaver": "disable sign-in today, then ownership, shared secrets and sessions in the offboarding order",
    "no-person": "name the person or the owner; with none, disable sign-in and remove after the retention period",
    "no-mfa": "enrol a second factor; until then no admin rights",
    "beyond-matrix": "reduce to the matrix, or record an exception with an owner and an end date",
    "shared": "name an owner, list who holds the secret, rotate it when one of them leaves",
    "service": "name an owner and what it is for; rotate its key on the owner's leaving",
    "guest": "confirm the sponsor inside the company and an end date, or remove",
    "unused": "ask the person; if not needed, remove the access and release the licence",
    "exception-expired": "close it and remove the access, or renew it with a new end date and its owner's go",
    "exception-no-end": "set an end date and an owner, or remove the access",
    "admin": "confirm each administrator is still needed, and that a second one exists",
    "exception": "nothing now: it ends on its date",
}
ORDER = list(FIX)


class ReviewError(Exception):
    """A problem with the arguments, the files or the map, reported without a traceback."""


def norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def low(value):
    return str(value).strip().lower() if value is not None else ""


def to_text(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ";".join(to_text(v) for v in value)
    return "" if value is None else str(value).strip()


def parse_day(text, formats, what):
    """A date from an export, or None when empty. A time zone suffix and fractions are dropped."""
    raw = to_text(text)
    if not raw:
        return None
    cut = re.sub(r"(\.\d+)?(Z|[+-]\d{2}:?\d{2})?$", "", raw)
    for fmt in formats:
        for candidate in (raw, cut):
            try:
                return dt.datetime.strptime(candidate, fmt).date()
            except ValueError:
                pass
    raise ReviewError(f"{what}: '{raw}' is not a date the map knows. Add its format to date_formats.")


def load_map(path):
    cfg = json.loads(json.dumps(DEFAULT_MAP))
    if not path:
        return cfg
    with open(path, encoding="utf8") as fh:
        user = json.load(fh)
    if not isinstance(user, dict) or set(user) - set(cfg):
        raise ReviewError(f"{path}: unknown keys {sorted(set(user) - set(cfg))}. See --print-map.")
    for key, value in user.items():
        if isinstance(cfg[key], dict):
            if not isinstance(value, dict) or set(value) - set(cfg[key]):
                raise ReviewError(f"{path}: '{key}' takes only {sorted(cfg[key])}")
            cfg[key].update(value)
        elif key == "date_formats":      # the export's own formats first, then the usual ones
            cfg[key] = list(value) + [f for f in cfg[key] if f not in value]
        else:
            cfg[key] = value
    return cfg


# --------------------------------------------------------------------------------------------------
# Reading the two files
# --------------------------------------------------------------------------------------------------

def read_table(path):
    """Rows of a CSV or a JSON export as dicts of text. In JSON a dotted column name reads inside."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        text = fh.read()
    if path.lower().endswith(".json"):
        data = json.loads(text)
        if isinstance(data, dict):
            lists = [v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)]
            if len(lists) != 1:
                raise ReviewError(f"{path}: expected a list of accounts, or an object holding one list")
            data = lists[0]
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            raise ReviewError(f"{path}: expected a list of accounts")

        def flat(obj, prefix=""):
            out = {}
            for key, value in obj.items():
                if isinstance(value, dict):
                    out.update(flat(value, f"{prefix}{key}."))
                else:
                    out[f"{prefix}{key}"] = to_text(value)
            return out
        return [flat(row) for row in data]
    first = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first.count)
    return [{k: to_text(v) for k, v in row.items() if k is not None}
            for row in csv.DictReader(io.StringIO(text), delimiter=delimiter)]


def pick_columns(rows, aliases, path):
    """Which header of the file holds each field: the first alias that matches a header."""
    headers = list(dict.fromkeys(h for row in rows for h in row))
    by_norm = {norm(h): h for h in reversed(headers)}
    return {field: next((by_norm[norm(n)] for n in names if norm(n) in by_norm), None)
            for field, names in aliases.items()}


def read_people_csv(path, formats):
    rows = read_table(path)
    cols = pick_columns(rows, PEOPLE_COLUMNS, path)
    if not cols["person"] or not cols["email"]:
        raise ReviewError(f"{path}: the people list needs the columns person and email")
    people = []
    for row in rows:
        get = lambda field: row.get(cols[field], "") if cols[field] else ""
        if get("person"):
            people.append({"person": get("person"), "emails": split_emails(get("email")), "role": get("role"),
                           "type": get("type"), "last_day": parse_day(get("last_day"), formats, "last day")})
    return {"people": people, "matrix": None, "exceptions": None, "inactive_days": None, "owners": {}}


def split_emails(text):
    return [e for e in (low(x) for x in re.split(r"[;,\s]+", text or "")) if e]


def read_register(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ReviewError("reading the register needs openpyxl: pip install openpyxl")
    wb = load_workbook(path, data_only=False)

    def table(tab, wanted):
        if tab not in wb.sheetnames:
            raise ReviewError(f"{path}: no tab named {tab}")
        ws = wb[tab]
        head = {norm(c.value): i for i, c in enumerate(ws[1]) if c.value}
        missing = [w for w in wanted if norm(w) not in head]
        if missing:
            raise ReviewError(f"{path}, {tab}: no column named {missing[0]}")
        out = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            item = {w: row[head[norm(w)]] for w in wanted}
            if any(v not in (None, "") for v in item.values()):
                out.append(item)
        return out

    day = lambda v: v.date() if isinstance(v, dt.datetime) else v if isinstance(v, dt.date) else None
    people = [{"person": to_text(r["Person"]), "emails": split_emails(to_text(r["Email"])),
               "role": to_text(r["Role"]), "type": to_text(r["Type"]), "last_day": day(r["Last day"])}
              for r in table("People", ("Person", "Email", "Type", "Role", "Last day")) if r["Person"]]
    matrix = {(low(r["Role"]), low(r["System"])): low(r["Level"])
              for r in table("Matrix", ("Role", "System", "Level")) if r["Role"]}
    exceptions = [{"exception": to_text(r["Exception"]), "person": to_text(r["Person"]),
                   "system": to_text(r["System"]), "end": day(r["End"]), "closed": day(r["Closed"])}
                  for r in table("Exceptions", ("Exception", "Person", "System", "End", "Closed"))
                  if r["Exception"]]
    owners = {(low(r["System"]), low(r["Account"])): (to_text(r["Person"]), low(r["Type"]))
              for r in table("Access", ("Person", "System", "Account", "Type")) if r["Account"]}
    days = None
    if "Notes" in wb.sheetnames:
        for row in wb["Notes"].iter_rows(min_row=2, max_col=3, values_only=True):
            if row[1] == "Unused after (days)" and isinstance(row[2], int):
                days = row[2]
    return {"people": people, "matrix": matrix, "exceptions": exceptions, "inactive_days": days,
            "owners": owners}


def read_directory(path, cfg):
    rows = read_table(path)
    if not rows:
        raise ReviewError(f"{path}: no account in the export")
    cols = pick_columns(rows, cfg["columns"], path)
    if not cols["account"] and not cols["email"]:
        raise ReviewError(f"{path}: no account column found. Headers: {sorted(rows[0])}. "
                          "Name it in the map, under columns, account.")
    words = {key: {low(w) for w in cfg[key]} for key in
             ("active", "inactive", "mfa_on", "mfa_off", "admin_yes", "admin_no", "never")}
    types = {low(w): kind for kind, names in cfg["types"].items() for w in names}
    admin_groups = {low(g) for g in cfg["admin_groups"]}
    domains = {low(d).lstrip("@") for d in cfg["domains"]}
    accounts, unknown = [], {}

    def word(field, value, yes, no, n):
        if value == "":
            return None
        if value in words[yes]:
            return True
        if value in words[no]:
            return False
        unknown.setdefault(field, set()).add(value)
        return None

    for n, row in enumerate(rows, 2):
        get = lambda field: row.get(cols[field], "") if cols[field] else ""
        email = low(get("email")) or (low(get("account")) if "@" in get("account") else "")
        name = get("account") or get("email")
        if not name:
            continue
        groups = [g.strip() for g in get("groups").split(cfg["groups_separator"]) if g.strip()]
        active = word("status", low(get("status")), "active", "inactive", n)
        admin = word("admin", low(get("admin")), "admin_yes", "admin_no", n)
        kind = types.get(low(get("type")), "person")
        if kind == "person" and domains and "@" in email and email.split("@")[1] not in domains:
            kind = "guest"
        seen = low(get("last_sign_in"))
        accounts.append({
            "account": name, "email": email, "person": get("person"),
            "active": True if active is None else active,
            "mfa": word("mfa", low(get("mfa")), "mfa_on", "mfa_off", n),
            "admin": bool(admin) or any(low(g) in admin_groups for g in groups),
            "groups": groups, "type": kind,
            "last_sign_in": None if seen in words["never"] else
            parse_day(get("last_sign_in"), cfg["date_formats"], f"{path}, row {n}, last sign-in")})
    if unknown:
        field, values = sorted(unknown.items())[0]
        yes, no = {"status": ("active", "inactive"), "mfa": ("mfa_on", "mfa_off"),
                   "admin": ("admin_yes", "admin_no")}[field]
        raise ReviewError(f"{path}: column '{cols[field]}' holds {sorted(values)}, which the map does not "
                          f"know. Add each to {yes} or {no}.")
    return accounts, cols


# --------------------------------------------------------------------------------------------------
# The review
# --------------------------------------------------------------------------------------------------

def review(source, accounts, cols, system=None, as_of=None, inactive_days=None):
    as_of = as_of or dt.date.today()
    days = inactive_days or source["inactive_days"] or INACTIVE_DAYS
    people = source["people"]
    by_email = {e: p for p in people for e in p["emails"]}
    by_name = {low(p["person"]): p for p in people}
    left = lambda p: p["last_day"] is not None and p["last_day"] < as_of
    matrix, exceptions = source["matrix"], source["exceptions"]
    not_checked = []
    for field, what in (("status", "which accounts are active (all read as active)"),
                        ("mfa", "multi-factor sign-in"), ("admin", "administrators"),
                        ("last_sign_in", "accounts not used for the period"),
                        ("type", "shared, service and guest accounts by type")):
        if not cols.get(field):
            not_checked.append(f"{what}: no column in the export")
    with_matrix = bool(matrix) and bool(system) and any(s == low(system) for _, s in matrix)
    if not with_matrix:
        not_checked.append("access beyond the matrix: " + (
            "the people list is not the register" if matrix is None else
            "no --system given" if not system else f"the Matrix has no row for {system}"))
    if exceptions is None:
        not_checked.append("exceptions: the people list is not the register")
    live_exc = {(low(e["person"]), low(e["system"])) for e in exceptions or []
                if not e["closed"] and e["end"] and e["end"] >= as_of}
    findings = []

    def add(code, severity, acc, person, what):
        findings.append({"code": code, "severity": severity, "account": acc["account"] if acc else "",
                         "person": person or "", "what": what, "fix": FIX[code]})

    for acc in accounts:
        # The register's Access tab names the owner of a shared, service or guest account, and its type
        # where the export has no type column.
        noted, noted_type = source["owners"].get((low(system), low(acc["account"])), ("", ""))
        if acc["type"] == "person" and noted_type in ("shared", "service", "guest"):
            acc["type"] = noted_type
        owner = (by_email.get(acc["email"]) or by_email.get(low(acc["account"]))
                 or by_name.get(low(acc["person"])) or by_name.get(low(noted)))
        acc["owner"] = owner["person"] if owner else ""
        if not acc["active"]:
            continue
        name = acc["owner"]
        if acc["type"] == "guest":
            idle = cols.get("last_sign_in") and (acc["last_sign_in"] is None
                                                 or (as_of - acc["last_sign_in"]).days > days)
            add("guest", "medium" if acc["admin"] or idle else "low", acc, name,
                "an outside collaborator" + (", admin" if acc["admin"] else "") + (", not used" if idle else ""))
        elif acc["type"] in ("shared", "service"):
            add(acc["type"], "medium" if acc["type"] == "shared" and not name else "low", acc, name,
                f"a {acc['type']} account" + (", with its owner" if name else ", no owner on the people list"))
            if not name and acc["admin"]:
                add("no-person", "high", acc, "", "an administrator account with no person")
        elif not owner:
            add("no-person", "high" if acc["admin"] else "medium", acc, "",
                "an administrator account with no person" if acc["admin"] else
                "no person on the people list has this account")
        elif left(owner):
            add("leaver", "high", acc, name, f"left on {owner['last_day']}, "
                f"{(as_of - owner['last_day']).days} days ago, the account is still active")
        elif with_matrix:
            want = matrix.get((low(owner["role"]), low(system)), "none")
            has = "admin" if acc["admin"] else "user"
            if {"user": 1, "admin": 2}[has] > {"none": 0, "user": 1, "admin": 2}.get(want, 0):
                if (low(name), low(system)) in live_exc:
                    add("exception", "info", acc, name, f"{has}; the matrix gives {want}; covered by a live exception")
                else:
                    add("beyond-matrix", "high" if has == "admin" else "medium", acc, name,
                        f"{has}; the matrix gives the role {owner['role'] or '(none)'}: {want}")
        if acc["mfa"] is False and acc["type"] != "service":
            add("no-mfa", "high" if acc["admin"] else "medium", acc, name,
                "an administrator without multi-factor sign-in" if acc["admin"] else
                "no multi-factor sign-in")
        if acc["admin"]:
            add("admin", "info", acc, name, "administrator")
        if cols.get("last_sign_in") and acc["type"] != "guest":
            if acc["last_sign_in"] is None:
                add("unused", "medium" if acc["admin"] else "low", acc, name, "never signed in")
            elif (as_of - acc["last_sign_in"]).days > days:
                add("unused", "medium" if acc["admin"] else "low", acc, name,
                    f"last sign-in {acc['last_sign_in']}, {(as_of - acc['last_sign_in']).days} days ago")
    for e in exceptions or []:
        if e["closed"] or (system and low(e["system"]) != low(system)):
            continue
        if not e["end"]:
            add("exception-no-end", "medium", None, e["person"], f"exception '{e['exception']}' has no end date")
        elif e["end"] < as_of:
            add("exception-expired", "medium", None, e["person"],
                f"exception '{e['exception']}' ended on {e['end']}")
    findings.sort(key=lambda f: (SEVERITIES.index(f["severity"]), ORDER.index(f["code"]), f["account"], f["what"]))
    active = [a for a in accounts if a["active"]]
    return {
        "system": system or "", "as_of": as_of.isoformat(), "unused_after_days": days,
        "accounts": len(accounts), "active": len(active),
        "people": len(people), "left": sum(1 for p in people if left(p)),
        "mfa": {"on": sum(1 for a in active if a["mfa"] is True),
                "off": sum(1 for a in active if a["mfa"] is False),
                "not known": sum(1 for a in active if a["mfa"] is None)},
        "administrators": sum(1 for a in active if a["admin"]),
        "not_checked": not_checked, "findings": findings,
        "counts": {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES},
    }


def render(result, people_path, directory_path):
    out = [f"Access review · system: {result['system'] or 'not named'} · as of {result['as_of']} · "
           f"unused after {result['unused_after_days']} days",
           f"read: {result['accounts']} accounts ({result['active']} active) from "
           f"{os.path.basename(directory_path)} · people: {result['people']} ({result['left']} left) from "
           f"{os.path.basename(people_path)}",
           f"multi-factor sign-in: on {result['mfa']['on']} · off {result['mfa']['off']} · not known "
           f"{result['mfa']['not known']} · administrators: {result['administrators']}"]
    out += [f"not checked: {line}" for line in result["not_checked"]]
    for severity in SEVERITIES:
        rows = [f for f in result["findings"] if f["severity"] == severity]
        if not rows:
            continue
        out.append("")
        out.append(f"{severity.upper()} ({len(rows)})")
        for f in rows:
            who = " · ".join(x for x in (f["account"], f["person"]) if x)
            out.append(f"  {f['code']} · {who} · {f['what']}")
            out.append(f"      fix: {f['fix']}")
    c = result["counts"]
    out.append("")
    out.append(f"findings: high {c['high']} · medium {c['medium']} · low {c['low']} · info {c['info']}")
    out.append("accounts, groups, licences or permissions changed by this script: 0")
    return "\n".join(out)


def register_rows(result, accounts, system):
    """Rows for build_access_register.py --update: what was read, and one step per fix to make."""
    if not system:
        raise ReviewError("--rows needs --system: a register row is one account in one system")
    access = []
    for a in accounts:
        if not a["active"]:
            continue
        row = {"system": system, "account": a["account"], "type": a["type"],
               "level": "admin" if a["admin"] else "user", "groups": ", ".join(a["groups"]),
               "mfa": "n/a" if a["type"] == "service" else
               {True: "on", False: "off", None: "not known"}[a["mfa"]],
               "last_sign_in": a["last_sign_in"].isoformat() if a["last_sign_in"] else "",
               "last_read": result["as_of"]}
        if a["owner"]:
            row["person"] = a["owner"]
        access.append(row)
    steps = [{"person": f["person"], "flow": "review", "phase": "review",
              "step": f"Review {result['as_of']}: {f['code']}" + (f", {f['account']}" if f["account"] else
                                                                 f", {f['what']}"),
              "system": system, "change": f["fix"], "status": "to do"}
             for f in result["findings"] if f["severity"] in ("high", "medium")]
    return {"access": access, "steps": steps}


def run(people, directory, map_path=None, system=None, as_of=None, inactive_days=None, domains=None):
    cfg = load_map(map_path)
    if domains:
        cfg["domains"] = list(cfg["domains"]) + domains
    for path in (people, directory):
        if not os.path.exists(path):
            raise ReviewError(f"{path} does not exist")
    source = (read_register(people) if people.lower().endswith((".xlsx", ".xlsm"))
              else read_people_csv(people, cfg["date_formats"]))
    if not source["people"]:
        raise ReviewError(f"{people}: no person on the people list")
    accounts, cols = read_directory(directory, cfg)
    return review(source, accounts, cols, system, as_of, inactive_days), accounts


# --------------------------------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------------------------------

def selftest(keep=None):
    passed, failed = 0, []

    def ok(cond, what):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failed.append(what)

    work = keep or tempfile.mkdtemp(prefix="access-review-")
    os.makedirs(work, exist_ok=True)
    path = lambda name: os.path.join(work, name)

    def write(name, text):
        with open(path(name), "w", encoding="utf8") as fh:
            fh.write(text)
        return path(name)

    as_of = dt.date(2027, 1, 15)
    people = write("people.csv", "Person,Email,Role,Type,Start,Last day\n"
                   "Person A,a@company-a.example,Engineer,employee,2025-03-01,\n"
                   "Person B,b@company-a.example,Finance lead,employee,2024-06-01,\n"
                   "Person E,e@company-a.example,Sales,employee,2025-01-10,2026-12-31\n"
                   "Person H,h@company-a.example; ops@company-a.example,Operations lead,employee,2023-01-01,\n")
    # An export with its own column names and words, read through a map.
    export = write("export.csv", "\n".join((
        "Sign-in name;Display name;Account state;Last activity;Second step;Rights;Member of;Kind",
        "a@company-a.example;Person A;Enabled;14.01.2027;Yes;Standard;staff|engineering;Member",
        "b@company-a.example;Person B;Enabled;12.01.2027;No;Standard;staff|finance;Member",
        "e@company-a.example;Person E;Enabled;30.12.2026;Yes;Standard;staff|sales;Member",
        "h@company-a.example;Person H;Enabled;14.01.2027;No;Super;staff|administrators;Member",
        "old-admin@company-a.example;;Enabled;01.03.2026;Yes;Super;administrators;Member",
        "temp@company-a.example;;Enabled;Never;Yes;Standard;;Member",
        "info@company-a.example;;Enabled;14.01.2027;Yes;Standard;staff;Mailbox",
        "build-bot;;Enabled;14.01.2027;;Standard;;Robot",
        "designer@studio-b.example;;Enabled;01.08.2026;Yes;Standard;;Member",
        "f@company-a.example;Person F;Suspended;28.11.2026;Yes;Standard;;Member")) + "\n")
    mapping = write("map.json", json.dumps({
        "columns": {"account": ["Sign-in name"], "person": ["Display name"], "status": ["Account state"],
                    "mfa": ["Second step"], "admin": ["Rights"], "type": ["Kind"]},
        "admin_yes": ["super"], "admin_no": ["standard"],
        "types": {"shared": ["mailbox"], "service": ["robot"]},
        "groups_separator": "|", "date_formats": ["%d.%m.%Y"], "domains": ["company-a.example"]}))
    result, accounts = run(people, export, mapping, "Directory", as_of)
    got = {(f["code"], f["severity"], f["account"]) for f in result["findings"]}
    expected = {
        ("leaver", "high", "e@company-a.example"), ("no-mfa", "high", "h@company-a.example"),
        ("no-person", "high", "old-admin@company-a.example"), ("no-mfa", "medium", "b@company-a.example"),
        ("no-person", "medium", "temp@company-a.example"), ("shared", "medium", "info@company-a.example"),
        ("guest", "medium", "designer@studio-b.example"), ("service", "low", "build-bot"),
        ("unused", "medium", "old-admin@company-a.example"), ("unused", "low", "temp@company-a.example"),
        ("admin", "info", "h@company-a.example"), ("admin", "info", "old-admin@company-a.example")}
    ok(got == expected, f"CSV with a map: missing {sorted(expected - got)}, extra {sorted(got - expected)}")
    ok(result["accounts"] == 10 and result["active"] == 9 and result["left"] == 1, "accounts and people counted")
    ok(result["mfa"] == {"on": 6, "off": 2, "not known": 1}, f"multi-factor counts {result['mfa']}")
    ok(any(line.startswith("access beyond the matrix") for line in result["not_checked"]),
       "a CSV people list: the matrix check is reported as not run")
    text = render(result, people, export)
    ok("HIGH (3)" in text and "fix: disable sign-in today" in text and "changed by this script: 0" in text,
       "the printed review has severities, fixes and the zero")
    ok("\u2014" not in text and "\u2013" not in text, "no dash in the output")
    ok(main(["--people", people, "--directory", export, "--map", mapping, "--as-of", "2027-01-15",
             "--json"], quiet=True) == 1, "exit 1 when a finding is high")

    # A JSON export with nested fields and booleans, and no last sign-in or type column.
    export_json = write("export.json", json.dumps({"total": 3, "users": [
        {"login": "person-a", "profile": {"email": "a@company-a.example"}, "enabled": True, "mfa": True,
         "admin": False, "groups": ["developers"]},
        {"login": "person-h", "profile": {"email": "ops@company-a.example"}, "enabled": True, "mfa": True,
         "admin": True, "groups": ["owners"]},
        {"login": "person-e", "profile": {"email": "e@company-a.example"}, "enabled": False, "mfa": False,
         "admin": False, "groups": []}]}))
    map_json = write("map-json.json", json.dumps({"columns": {"email": ["profile.email"]}}))
    clean, _ = run(people, export_json, map_json, "Code hosting", as_of)
    ok(clean["counts"] == {"high": 0, "medium": 0, "low": 0, "info": 1}, f"a clean case: {clean['counts']}")
    ok(len(clean["not_checked"]) == 4, f"columns the export lacks are reported: {clean['not_checked']}")
    ok(main(["--people", people, "--directory", export_json, "--map", map_json, "--as-of", "2027-01-15"],
            quiet=True) == 0, "exit 0 on the clean case")

    # A value the map does not know stops the run.
    odd = write("odd.csv", "account,status\na@company-a.example,Pending\n")
    try:
        run(people, odd, None, None, as_of)
        ok(False, "an unknown status was guessed")
    except ReviewError as err:
        ok("pending" in str(err) and "active or inactive" in str(err), f"unknown status: {err}")
    for name, text_ in (("nocol.csv", "foo,bar\n1,2\n"), ("empty.csv", "account\n")):
        try:
            run(people, write(name, text_), None, None, as_of)
            ok(False, f"{name} accepted")
        except ReviewError:
            ok(True, "")
    ok(main(["--people", people, "--directory", odd], quiet=True) == 2, "exit 2 when a file cannot be read")

    # Against the register: the matrix and the exceptions are read from it.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import build_access_register as register
    except ImportError:
        register = None
    if register is None:
        failed.append("build_access_register.py is not beside this script: the register case was not run")
    else:
        book = path("people-access-register.xlsx")
        register.make(book, data=register.sample(), rows=40, as_of="2027-01-15", date="2027-01-15", force=True)
        chat = write("chat.csv", "\n".join((
            "account,name,status,last login,mfa,admin,type",
            "a@company-a.example,Person A,active,2027-01-14,on,no,",
            "b@company-a.example,Person B,active,2027-01-14,on,yes,",
            "g@company-a.example,Person G,active,2027-01-14,on,no,",
            "e@company-a.example,Person E,disabled,2026-12-30,on,no,")) + "\n")
        res, accs = run(book, chat, None, "Chat", as_of)
        got = {(f["code"], f["severity"], f["account"] or f["what"]) for f in res["findings"]}
        want = {("beyond-matrix", "high", "b@company-a.example"), ("admin", "info", "b@company-a.example"),
                ("exception-expired", "medium", "exception 'Chat admin during the migration' ended on 2026-12-01")}
        ok(got == want, f"register, Chat: missing {sorted(want - got)}, extra {sorted(got - want)}")
        ok(res["unused_after_days"] == 90 and not res["not_checked"], "days read from Notes, every check run")
        records = write("records.csv", "account,status,last login,mfa,admin\n"
                        "d@company-a.example,active,2027-01-08,on,no\n"
                        "e@company-a.example,active,2026-12-30,on,no\n"
                        "h@company-a.example,active,2027-01-14,on,no\n")
        res2, accs2 = run(book, records, None, "Customer records", as_of)
        got = {(f["code"], f["severity"], f["account"]) for f in res2["findings"]}
        want = {("exception", "info", "d@company-a.example"), ("leaver", "high", "e@company-a.example"),
                ("beyond-matrix", "medium", "h@company-a.example")}
        ok(got == want, f"register, Customer records: missing {sorted(want - got)}, extra {sorted(got - want)}")
        rows = register_rows(res2, accs2, "Customer records")
        ok(len(rows["access"]) == 3 and len(rows["steps"]) == 2, "rows for the register: three accounts, two fixes")
        plan = register.update(book, rows)
        ok(any(p[2] == "new row" for p in plan) and any(p[2] == "Last read" for p in plan),
           f"the rows fit the register's --update: {len(plan)} changes planned")
        out = path("rows.json")
        code = main(["--people", book, "--directory", records, "--system", "Customer records",
                     "--as-of", "2027-01-15", "--rows", out], quiet=True)
        again = main(["--people", book, "--directory", records, "--system", "Customer records",
                      "--as-of", "2027-01-15", "--rows", out], quiet=True)
        ok(code == 1 and again == 2 and json.load(open(out)) == rows,
           "--rows writes the file once and refuses to overwrite it")
        try:
            register_rows(res, accs, None)
            ok(False, "--rows without --system accepted")
        except ReviewError:
            ok(True, "")
        mail, _ = run(book, write("mail.csv", "account,status\ninfo@company-a.example,active\n"), None,
                      "Mail and files", as_of)
        got = {(f["code"], f["severity"], f["person"]) for f in mail["findings"]}
        ok(got == {("shared", "low", "Person H"), ("exception-no-end", "medium", "Person A")},
           f"register, Mail and files: owner and type of a shared account read from Access: {sorted(got)}")
    shown = (result, clean) + ((res, res2, mail) if register else ())
    codes = sorted({f["code"] for r in shown for f in r["findings"]}, key=ORDER.index)
    ok(not register or codes == ORDER, f"every kind of finding is produced at least once: {codes}")
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print("findings shown by the fixtures: " + ", ".join(codes))
    print(f"clean case: {clean['counts']['high']} high, {clean['counts']['medium']} medium, "
          f"{clean['counts']['low']} low, exit 0")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    for line in failed:
        print("  FAILED:", line)
    return not failed


def parser():
    p = argparse.ArgumentParser(description="The access review: people against a directory export.")
    p.add_argument("--people", help="the register (xlsx) or a CSV: person, email, role, type, start, last_day")
    p.add_argument("--directory", help="the export of one system, CSV or JSON")
    p.add_argument("--map", help="a JSON file naming the export's columns and words (see --print-map)")
    p.add_argument("--system", help="the system the export comes from, as named on the register's Systems tab")
    p.add_argument("--as-of", help="the date of the review, YYYY-MM-DD (default: today)")
    p.add_argument("--inactive-days", type=int, help="an account idle for longer reads unused "
                   "(default: the value on the register's Notes, else 90)")
    p.add_argument("--domains", help="the company's mail domains, comma separated: an account outside is a guest")
    p.add_argument("--json", action="store_true", help="print the result as JSON")
    p.add_argument("--rows", metavar="FILE", help="also write the rows for build_access_register.py --update")
    p.add_argument("--force", action="store_true", help="with --rows: replace an existing file")
    p.add_argument("--print-map", action="store_true", help="print the default map")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--keep", help="with --selftest: keep the fixtures in this folder")
    return p


def main(argv=None, quiet=False):
    args = parser().parse_args(argv)
    say = (lambda *a, **k: None) if quiet else print
    try:
        if args.selftest:
            return 0 if selftest(args.keep) else 1
        if args.print_map:
            say(json.dumps(DEFAULT_MAP, indent=2))
            return 0
        if not args.people or not args.directory:
            raise ReviewError("--people and --directory are required")
        if args.rows and os.path.exists(args.rows) and not args.force:
            raise ReviewError(f"{args.rows} exists. Use --force to replace it.")
        as_of = dt.datetime.strptime(args.as_of, "%Y-%m-%d").date() if args.as_of else None
        domains = [d.strip() for d in args.domains.split(",") if d.strip()] if args.domains else None
        result, accounts = run(args.people, args.directory, args.map, args.system, as_of,
                               args.inactive_days, domains)
        if args.rows:
            rows = register_rows(result, accounts, args.system)
            with open(args.rows, "w", encoding="utf8") as fh:
                json.dump(rows, fh, indent=2)
        say(json.dumps(result, indent=2) if args.json else render(result, args.people, args.directory))
        if args.rows:
            say(f"rows written: {args.rows} ({len(rows['access'])} accounts, {len(rows['steps'])} steps)")
        return 1 if result["counts"]["high"] else 0
    except (ReviewError, ValueError, OSError) as err:
        if not quiet:
            sys.stderr.write(f"error: {err}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
