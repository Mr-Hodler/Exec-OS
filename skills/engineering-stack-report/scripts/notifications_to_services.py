#!/usr/bin/env python3
"""Group the metadata of service notifications into service candidates, for the stack map.

    python3 notifications_to_services.py rows.json --lang en,it --own example.com
    python3 notifications_to_services.py rows.json --lang en --out ~/internal/work/candidates.json
    python3 notifications_to_services.py --domain mail.provider-a.test ns1.provider-b.test   # the registrable domain of a host, and its name in the hints
    python3 notifications_to_services.py --selftest

Input: a JSON list of rows, one per notification listed in a mailbox the owner named for this run. A row holds
metadata only:

    {"sender": "Billing <billing@mail.provider-a.test>", "to": "ops@example.com", "subject": "Your invoice", "date": "2026-11-03"}

`sender` is an address, a host, or a display name and an address; `to` is one address; `date` is a day, or a day
and a time, and nothing after it; `mailbox` (a label such as "mailbox 1") is optional; `list` and `bulk` are
optional flags, true when the message carried a list header or a bulk or automatic header (the flag, never the
header). Nothing else is accepted, and every field is capped: a row that carries a body, a snippet or any other
field is refused, and so is a field too long, or broken over lines, to be what it says. The bodies were never
opened; this script makes sure none arrives here by mistake, in any field.

What it does. It takes the sender's registrable domain as the identity of the service: it names no vendor. It
guesses the kind of each notification (welcome, invoice, renewal, security, sign-in) from words of the subject in
the languages given with --lang. It drops, and counts: every row about a code, a one-time link or a password
reset; every reply and forward (a conversation, not a notification); every row whose subject holds no
notification word; every row sent from the company's own domains (--own, matched on the full domain given and
what lies under it, never on a shared ending); every row sent from an IP address. A notice that a password or a
sign-in setting was changed is a security notice: it is kept as sender, recipient and date, like every other row.

A sender becomes a candidate only on more than one notification, or on one from a machine-like sender: a local
part such as no-reply, billing or notifications with no display name of a person, or a row flagged `list` or
`bulk`. A single notification from any other sender is a hint, printed apart: it may be a person writing "welcome
back". The address an account was opened under is taken only from rows of machine-like senders.

What it never does. It never prints or stores a subject. It makes no network request. A candidate is not a
service in use: seen only in mail, it stays a candidate until the owner confirms it (level `notified`).

The registrable domain is worked out without a public suffix list, which this skill does not ship: the last two
labels, or the last three where the last but one is a generic second level under a two-letter ending. It is a
heuristic: a name under an ending of several labels that the heuristic does not know is cut too short, and two
firms may then show as one. The table, the --domain output and the JSON all say so. A hints file
(provider-hints.json beside the rows, or --hints FILE; the shipped one holds two made-up examples) may give a
domain a name and a kind, and list more endings under `suffixes`. An IP address is not a domain.

The rows and the candidates hold addresses: both are working files, kept outside every repository and deleted
once the candidates are in the stack model. This script refuses to read or write them inside a repository: by
the markers on disk, and by asking git itself (`rev-parse`, one question, when git is present), which also
sees a repository named only by GIT_DIR. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

PROVIDER_KINDS = ["registrar", "name service and edge", "hosting and compute", "data stores", "code host", "content system",
                  "monitoring", "workspace and mail", "payments", "analytics", "AI and automation", "design", "other"]
ROW_KEYS = {"sender", "to", "subject", "date", "mailbox", "list", "bulk"}
TEXT_KEYS = ("sender", "to", "subject", "date", "mailbox")
FLAG_KEYS = ("list", "bulk")
BODY_KEYS = {"body", "snippet", "text", "html", "content", "preview", "message", "headers", "raw", "excerpt", "attachments", "payload"}
MAX_SUBJECT = 300
# Every field is capped: a body cannot ride in the name of a mailbox, in a display name, in a recipient or behind a date.
LIMITS = {"sender": 254, "to": 254, "subject": MAX_SUBJECT, "date": 35, "mailbox": 80}
MAX_NAME = 80                                               # the display name of a sender or a recipient
MAX_ROWS = 20000
KINDS = ["sign-in", "security", "invoice", "renewal", "welcome"]            # the order in which a subject is tried
HOST = re.compile(r"(?=.{1,253}$)[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+")
ADDRESS = re.compile(r"[^@\s<>]{1,64}@([A-Za-z0-9.-]{1,190})")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
WHEN = re.compile(r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d{1,9})?)?\s?(?:Z|[+-]\d{2}:?\d{2})?)?")
PARTY = re.compile(r'\s*(?:"([^"<>]*)"|([^"<>@]*?))\s*<\s*([^<>\s]+)\s*>\s*')
INVISIBLE = ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp")
# A reply or a forward is a conversation between people, whatever words its subject holds.
REPLY = re.compile(r"\s*(?:re|fw|fwd|aw|wg|tr|rv|rif|r|i|sv|vs|antw|odp|enc)\s*(?:\[\d+\])?\s*:", re.I)
# Local parts only a machine writes from; and ones a machine usually writes from, unless a person's name stands before them.
MACHINE = re.compile(r"(?:no[-_.]?reply|do[-_.]?not[-_.]?reply|mailer(?:[-_.]daemon)?|postmaster|bounces?|notifications?|notify|notices?|alerts?"
                     r"|automated|auto|system|robot|bot)(?:[-+._].*|\d*)", re.I)
MACHINE_UNLESS_NAMED = re.compile(r"(?:billing|invoices?|receipts?|payments?|accounts?|accounting|security|orders?|subscriptions?|renewals?|news(?:letter)?"
                                  r"|updates?|welcome|onboarding|service|status)(?:[-+._].*|\d*)", re.I)
NOT_A_PERSON = {"team", "billing", "support", "service", "services", "notifications", "notification", "security", "account", "accounts", "payments",
                "sales", "info", "news", "cloud", "mail", "app", "apps", "labs", "group", "the", "your", "no", "reply", "noreply", "alerts",
                "inc", "ltd", "llc", "gmbh", "ag", "sa", "srl", "spa", "bv", "oy", "ab", "provider", "system", "admin", "help", "desk", "from"}
HEURISTIC = ("the registrable domain is a heuristic: no public suffix list is used. A name under an ending of several labels that the "
             "heuristic does not know is cut too short, and two firms may show as one: extend `suffixes` in the hints file")
VCS_MARKERS = (".git", ".hg", ".svn", ".jj", ".bzr", "_darcs", ".pijul", ".fslckout")
GENERIC_SECOND = {"co", "com", "net", "org", "gov", "edu", "ac", "or", "ne", "go", "gob", "nom", "ltd", "plc", "gv", "mil", "sch", "school",
                  "info", "biz", "gouv", "asso", "priv", "firm", "store", "web", "nhs", "police", "res", "gen", "ind", "adv", "art", "blog"}

# Words of a subject line, by language. Plain words: no vendor, no product.
WORDS = {
    "en": {
        "drop": ["password reset", "reset your password", "one-time", "verification code", "your code", "login code", "sign-in link", "magic link",
                 "security code", "passcode"],
        "sign-in": ["new sign-in", "new sign in", "new login", "new device", "signed in", "logged in", "sign-in from", "login from"],
        "security": ["security alert", "security notice", "suspicious", "unusual activity", "password changed", "password was changed", "two-factor",
                     "security"],
        "invoice": ["invoice", "receipt", "payment received", "payment confirmation", "your payment", "billing statement", "order confirmation"],
        "renewal": ["renew", "expire", "expiring", "expiration", "expiry", "subscription", "trial ends", "trial is ending"],
        "welcome": ["welcome", "verify your email", "confirm your email", "confirm your account", "activate your account", "thanks for signing up",
                    "account has been created", "get started"],
    },
    "it": {
        "drop": ["reimposta la password", "reimpostazione della password", "codice di verifica", "il tuo codice", "codice di accesso", "link di accesso",
                 "codice di sicurezza", "monouso"],
        "sign-in": ["nuovo accesso", "nuovo dispositivo", "accesso effettuato", "accesso da"],
        "security": ["avviso di sicurezza", "attività sospetta", "attività insolita", "password modificata", "sicurezza"],
        "invoice": ["fattura", "ricevuta", "pagamento ricevuto", "conferma di pagamento", "conferma d'ordine", "addebito"],
        "renewal": ["rinnovo", "rinnova", "scadenza", "scade", "abbonamento", "periodo di prova"],
        "welcome": ["benvenuto", "benvenuta", "conferma il tuo indirizzo", "conferma la tua email", "verifica il tuo indirizzo", "attiva il tuo account",
                    "account creato"],
    },
    "de": {
        "drop": ["passwort zurücksetzen", "bestätigungscode", "dein code", "ihr code", "anmeldecode", "anmeldelink", "einmal"],
        "sign-in": ["neue anmeldung", "neues gerät", "anmeldung von"],
        "security": ["sicherheitswarnung", "sicherheitshinweis", "verdächtige", "passwort geändert", "sicherheit"],
        "invoice": ["rechnung", "quittung", "zahlungsbestätigung", "zahlung erhalten"],
        "renewal": ["verlängerung", "läuft ab", "ablauf", "abonnement", "testzeitraum"],
        "welcome": ["willkommen", "bestätige deine e-mail", "bestätigen sie ihre e-mail", "konto aktivieren"],
    },
    "fr": {
        "drop": ["réinitialisation du mot de passe", "réinitialisez votre mot de passe", "code de vérification", "votre code", "lien de connexion",
                 "usage unique"],
        "sign-in": ["nouvelle connexion", "nouvel appareil", "connexion depuis"],
        "security": ["alerte de sécurité", "activité suspecte", "mot de passe modifié", "sécurité"],
        "invoice": ["facture", "reçu", "paiement reçu", "confirmation de paiement"],
        "renewal": ["renouvellement", "expire", "expiration", "abonnement", "période d'essai"],
        "welcome": ["bienvenue", "confirmez votre adresse", "vérifiez votre adresse", "activez votre compte"],
    },
    "es": {
        "drop": ["restablecer la contraseña", "restablece tu contraseña", "código de verificación", "tu código", "enlace de acceso", "un solo uso"],
        "sign-in": ["nuevo inicio de sesión", "nuevo dispositivo", "inicio de sesión desde"],
        "security": ["alerta de seguridad", "actividad sospechosa", "contraseña cambiada", "seguridad"],
        "invoice": ["factura", "recibo", "pago recibido", "confirmación de pago"],
        "renewal": ["renovación", "vence", "caduca", "suscripción", "periodo de prueba"],
        "welcome": ["bienvenido", "bienvenida", "confirma tu correo", "verifica tu correo", "activa tu cuenta"],
    },
}


def safe(s, n: int = 160) -> str:
    """A string made harmless for a terminal: nothing invisible, a bounded length."""
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "\u2026"


def in_vcs_tree(path: Path) -> bool:
    p = path.resolve()
    for d in [p.parent, *p.parent.parents]:
        if any((d / mk).exists() for mk in VCS_MARKERS) or ((d / "HEAD").is_file() and (d / "objects").is_dir() and (d / "refs").is_dir()):
            return True
    return False


def git_says_inside(folder: Path, run=None) -> bool:
    """Ask git itself whether a folder is inside a work tree or a git directory. It honours GIT_DIR and
    GIT_WORK_TREE, which no marker on disk shows. One question (rev-parse), nothing else is run; where git is not
    installed there is no answer, and the markers on disk decide alone."""
    exe = shutil.which("git") if run is None else "git"
    if exe is None:
        return False
    d = folder
    while not d.is_dir():
        if d.parent == d:
            return False
        d = d.parent
    try:
        r = (run or subprocess.run)([exe, "--no-optional-locks", "-c", "core.fsmonitor=", "-c", "core.hooksPath=" + os.devnull, "rev-parse",
                                     "--is-inside-work-tree", "--is-inside-git-dir"], cwd=str(d), capture_output=True, text=True, timeout=10,
                                    stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and "true" in str(r.stdout).split()


def inside_repository(path: Path, run=None) -> bool:
    """Inside a repository by a marker on disk, or by git's own word for the folder the file sits in."""
    return in_vcs_tree(path) or git_says_inside(path.resolve().parent, run)


def is_ip(host: str) -> bool:
    """An IP address, plain or as an address literal: not a domain, and no service is named by it."""
    h = host.strip().strip("[]").lower()
    return h.startswith("ipv6:") or ":" in h or bool(re.fullmatch(r"[0-9.]+", h)) or h.rsplit(".", 1)[-1].isdigit()


def registrable(host: str, suffixes: list[str] | tuple = ()) -> str:
    """The domain a host is registered under, '' for an IP address. A heuristic: no public suffix list is shipped."""
    host = host.lower().strip(".")
    if is_ip(host):
        return ""
    labels = host.split(".")
    for s in sorted((x.lower().strip(".") for x in suffixes), key=len, reverse=True):
        if host.endswith("." + s):
            return ".".join(labels[-(s.count(".") + 2):])
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in GENERIC_SECOND:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def under(host: str, domains: list[str]) -> bool:
    """The host is one of these domains or lies under one: by the full domain given, never by a shared ending."""
    return any(host == d or host.endswith("." + d) for d in domains)


def load_hints(path: Path | None) -> dict:
    """Names the owner gave to domains. No vendor table is shipped: the file beside the script holds two made-up examples."""
    if path is None or not path.is_file():
        return {"domains": {}, "suffixes": []}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"the hints file cannot be read: {safe(path)} ({safe(e)})")
    doms, suf = (raw.get("domains", {}), raw.get("suffixes", [])) if isinstance(raw, dict) else ({}, None)
    if not isinstance(doms, dict) or not isinstance(suf, list) or any(not isinstance(s, str) or not HOST.fullmatch(s.lower()) for s in suf):
        sys.exit("the hints file holds `domains` (a domain to its name and kind) and `suffixes` (a list of endings such as co.example)")
    out = {}
    for d, v in doms.items():
        if not HOST.fullmatch(str(d).lower()) or not isinstance(v, dict) or not isinstance(v.get("name"), str) or not 0 < len(v["name"]) <= 80:
            sys.exit(f"hints: '{safe(d, 80)}' must be a domain with a name of at most 80 characters")
        if v.get("kind", "other") not in PROVIDER_KINDS:
            sys.exit(f"hints: the kind of '{safe(d, 80)}' must be one of: {', '.join(PROVIDER_KINDS)}")
        out[str(d).lower()] = {"name": v["name"], "kind": v.get("kind", "other")}
    return {"domains": out, "suffixes": [s.lower() for s in suf]}


def kind_of(subject: str, langs: list[str]) -> str:
    """'drop' for a code, a one-time link or a password reset; one of the five kinds; '' when no notification word is
    there. A notice that a password was changed is a security notice: kept, like the others, without its subject."""
    s = " ".join(subject.lower().split())

    def has(words: list[str]) -> bool:
        return any(re.search(r"(?<![^\W\d_])" + re.escape(w), s) for w in words)

    if any(has(WORDS[lg]["drop"]) for lg in langs):
        return "drop"
    for k in KINDS:
        if any(has(WORDS[lg][k]) for lg in langs):
            return k
    return ""


def party(value: str) -> tuple[str, str, str] | None:
    """A sender or a recipient as (display name, local part, host): an address, a host, or a name and an address in
    angle brackets. None when it is anything else, or when a part is too long to be what it says."""
    m = PARTY.fullmatch(value)
    name, rest = ((m.group(1) or m.group(2) or "").strip(), m.group(3)) if m else ("", value.strip())
    if not rest or len(name) > MAX_NAME or re.search(r"[\s<>\"]", rest):
        return None
    local, at, host = rest.rpartition("@")
    host = host.lower().strip(".")
    if len(local) > 64 or (at and not local) or not (is_ip(host) or HOST.fullmatch(host)):
        return None
    return name, local, host


def sender_host(sender: str) -> str | None:
    p = party(sender)
    return p[2] if p else None


def person_name(name: str) -> bool:
    """The display name reads like a person's: two to four capitalised words, none of them a word of a sender that
    is a role or a firm. A heuristic, used only to keep a person out of the machine-like senders."""
    words = re.findall(r"[^\W\d_][^\W\d_'.-]*", name)
    return 2 <= len(words) <= 4 and len(" ".join(words)) >= len(name.strip()) - 4 and all(w[0].isupper() for w in words) \
        and not any(w.lower().strip(".") in NOT_A_PERSON for w in words)


def machine_like(name: str, local: str, row: dict) -> bool:
    """A sender only a machine writes from: a row flagged list or bulk, a local part such as no-reply or
    notifications, or one such as billing with no display name of a person before it."""
    if row.get("list") is True or row.get("bulk") is True:
        return True
    if MACHINE.fullmatch(local):
        return True
    return bool(MACHINE_UNLESS_NAMED.fullmatch(local)) and not person_name(name)


def check_rows(data) -> list[str]:
    P: list[str] = []
    if not isinstance(data, list):
        return ["the input is a JSON list of rows"]
    if len(data) > MAX_ROWS:
        return [f"more than {MAX_ROWS} rows: narrow the searches to kinds of notification"]
    for i, r in enumerate(data):
        w = f"row {i + 1}"
        if not isinstance(r, dict):
            P.append(f"{w}: not an object")
            continue
        body = sorted(k for k in r if str(k).lower() in BODY_KEYS)
        if body:
            P.append(f"{w}: carries {', '.join(body)}. A mailbox is read as sender, recipient, subject and date: a body is never "
                     "opened and never arrives here. Remove the field at the source of these rows, not in this file")
        stray = sorted(str(k) for k in r if k not in ROW_KEYS and str(k).lower() not in BODY_KEYS)
        if stray:
            P.append(f"{w}: fields that are not metadata of a notification: {safe(', '.join(stray))}. A row holds sender, to, subject, date, mailbox")
        fine = True
        for k in TEXT_KEYS:
            v = r.get(k, "")
            if not isinstance(v, str):
                P.append(f"{w}: {k} must be text")
                fine = False
            elif len(v) > LIMITS[k] or any(unicodedata.category(ch) in INVISIBLE for ch in v):
                P.append(f"{w}: {k} is not one short line ({len(v)} characters, at most {LIMITS[k]}): it looks like a body"
                         if k == "subject" else f"{w}: {k} is too long, or broken over lines, to be a {k} ({len(v)} characters, at most "
                         f"{LIMITS[k]}): nothing of a message rides in a field of metadata")
                fine = False
        for k in FLAG_KEYS:
            if k in r and not isinstance(r[k], bool):
                P.append(f"{w}: {k} is true or false: whether the message carried such a header, never the header")
        if fine:
            if party(r.get("sender", "")) is None:
                P.append(f"{w}: sender must be an address or a host, with at most a display name of {MAX_NAME} characters before it")
            if not WHEN.fullmatch(r.get("date", "")):
                P.append(f"{w}: date must be YYYY-MM-DD, or that and a time, and nothing after it")
            else:
                try:
                    date.fromisoformat(r["date"][:10])
                except ValueError:
                    P.append(f"{w}: date is not a day of the calendar")
            to = r.get("to", "")
            p = party(to) if to else None
            if to and (p is None or not p[1] or is_ip(p[2])):
                P.append(f"{w}: to must be the one address the notification was sent to, and nothing else")
        if len(P) > 40:
            P.append("more problems follow: fix these first")
            break
    return P


CODE, REPLIED, NO_WORD, OWN, AN_IP = ("about a code, a one-time link or a password reset", "a reply or a forward: a conversation, not a notification",
                                      "no notification word in the subject", "from the company's own domains", "sent from an IP address, not a domain")


def group(data: list[dict], langs: list[str], own: list[str], hints: dict) -> dict:
    own = [d.lower().lstrip("@").strip(".") for d in own if d.strip()]
    dropped = {CODE: 0, REPLIED: 0, NO_WORD: 0, OWN: 0, AN_IP: 0}
    by: dict = {}
    boxes = set()
    for r in data:
        boxes.add(r.get("mailbox", "") or "mailbox")
        name, local, host = party(r["sender"])
        if is_ip(host):
            dropped[AN_IP] += 1
            continue
        if under(host, own):                                # the full own domain and what lies under it: another firm under a shared ending is not the company
            dropped[OWN] += 1
            continue
        subject = r.get("subject", "")
        if REPLY.match(subject):
            dropped[REPLIED] += 1
            continue
        k = kind_of(subject, langs)
        if k == "drop":
            dropped[CODE] += 1
            continue
        if not k:
            dropped[NO_WORD] += 1
            continue
        c = by.setdefault(registrable(host, hints["suffixes"]), {"kinds": {}, "identities": set(), "days": [], "hosts": set(), "machine": 0})
        c["kinds"][k] = c["kinds"].get(k, 0) + 1
        c["days"].append(r["date"][:10])
        c["hosts"].add(host)
        if machine_like(name, local, r):
            c["machine"] += 1
            to = party(r.get("to", "") or "")
            if to and to[1]:                                # the address an account hangs on: only where a machine wrote to it
                c["identities"].add(f"{to[1]}@{to[2]}".lower())
    cands, single = [], []
    for dom, c in sorted(by.items(), key=lambda kv: (-len(kv[1]["days"]), kv[0])):
        if len(c["days"]) < 2 and not c["machine"]:         # one notification, from a sender that may be a person: a hint
            single.append({"domain": dom, "kind": next(iter(c["kinds"])), "date": c["days"][0]})
            continue
        h = hints["domains"].get(dom, {})
        cands.append({"domain": dom, "name": h.get("name", ""), "kind": h.get("kind", ""), "messages": len(c["days"]),
                      "kinds": {k: c["kinds"][k] for k in KINDS if k in c["kinds"]}, "bills": bool(c["kinds"].get("invoice") or c["kinds"].get("renewal")),
                      "identities": sorted(c["identities"]), "first": min(c["days"]), "last": max(c["days"]), "sender_hosts": len(c["hosts"]),
                      "basis": "a machine-like sender" if c["machine"] else "several notifications, no machine-like sender: confirm it is a service",
                      "level": "notified"})
    return {"rows": len(data), "kept": sum(c["messages"] for c in cands), "dropped": dropped, "mailboxes": len(boxes), "languages": langs,
            "registrable": HEURISTIC, "candidates": cands,
            "hints": single, "hint": "a single notification from a sender that is not machine-like is only a hint: not a candidate, and no identity is taken from it"}


def report(out: dict) -> str:
    lines = ["| Service (sender's domain) | Name | Messages | Kinds | Bills | Identities | First | Last | Basis |", "|---|---|---|---|---|---|---|---|---|"]
    for c in out["candidates"]:
        lines.append(f"| {c['domain']} | {c['name'] or 'no name: the domain is the identity'} | {c['messages']} | "
                     + ", ".join(f"{k} {n}" for k, n in c["kinds"].items()) + f" | {'yes' if c['bills'] else 'no'} | "
                     + (", ".join(safe(x, 80) for x in c["identities"]) or "not read") + f" | {c['first']} | {c['last']} | {c['basis']} |")
    lines.append("")
    lines.append("Each is a candidate at level notified: not in use until the owner confirms it. No subject is kept.")
    if out["hints"]:
        lines.append("")
        lines.append("Hints, not candidates: " + ", ".join(f"{h['domain']} ({h['kind']}, {h['date']})" for h in out["hints"]) + ". A single notification "
                     "from a sender that is not machine-like is only a hint: it may be a person. Ask the owner before any enters the model.")
    lines.append("")
    lines.append("Note: " + out["registrable"] + ".")
    return "\n".join(lines) + "\n"


def last_line(out: dict) -> str:
    ids = {x for c in out["candidates"] for x in c["identities"]}
    return (f"notifications: {out['rows']} rows from {out['mailboxes']} mailbox(es), {out['kept']} kept, "
            + ", ".join(f"{n} dropped ({k})" for k, n in out["dropped"].items())
            + f"; {len(out['candidates'])} candidates, {len(out['hints'])} hints (a single notification, not a candidate), {len(ids)} identities; "
            "bodies read by this script: 0")


def selftest() -> None:
    n = 0

    def ok(cond, what):
        nonlocal n
        if not cond:
            sys.exit(f"selftest FAILED: {what}")
        n += 1
        print(f"ok   {what}")

    def refused(row, needle):
        return any(needle in p for p in check_rows([row]))

    hints = {"domains": {"provider-a.test": {"name": "Provider A", "kind": "name service and edge"}}, "suffixes": ["co.example"]}
    rows = [
        {"sender": "Billing <billing@mail.provider-a.test>", "to": "ops@example.com", "subject": "Your invoice for November", "date": "2026-11-03", "mailbox": "mailbox 1"},
        {"sender": "no-reply@provider-a.test", "to": "ops@example.com", "subject": "Welcome to your new account", "date": "2026-01-10", "mailbox": "mailbox 1"},
        {"sender": "alerts@notify.provider-x.test", "to": "person@example.test", "subject": "Fattura n. 12 disponibile", "date": "2026-06-01T08:00:00", "mailbox": "mailbox 1"},
        {"sender": "alerts@notify.provider-x.test", "to": "person@example.test", "subject": "Il tuo abbonamento scade tra 7 giorni", "date": "2026-12-20", "mailbox": "mailbox 1"},
        {"sender": "security@provider-y.co.example", "to": "ops@example.com", "subject": "New sign-in from a new device", "date": "2026-09-09", "mailbox": "mailbox 1"},
        {"sender": "login@provider-y.co.example", "to": "ops@example.com", "subject": "Your verification code is 123456", "date": "2026-09-09", "mailbox": "mailbox 1"},
        {"sender": "colleague@example.com", "to": "ops@example.com", "subject": "Invoice for the client", "date": "2026-09-10", "mailbox": "mailbox 1"},
        {"sender": "friend@somewhere.test", "to": "ops@example.com", "subject": "Dinner on Friday?", "date": "2026-09-11", "mailbox": "mailbox 1"},
    ]
    ok(check_rows(rows) == [], "rows of metadata are accepted")
    ok(refused(dict(rows[0], body="Dear customer"), "body is never"), "refused: a row that carries a body")
    ok(refused(dict(rows[0], snippet="Dear"), "body is never"), "refused: a row that carries a snippet")
    ok(refused(dict(rows[0], cc="x@example.com"), "not metadata"), "refused: a field that is not metadata")
    ok(refused(dict(rows[0], subject="x" * 301), "looks like a body"), "refused: a subject too long to be a subject")
    ok(refused(dict(rows[0], subject="line\nline"), "looks like a body"), "refused: a subject with a line break")
    ok(refused(dict(rows[0], date="03.11.2026"), "YYYY-MM-DD"), "refused: a date that is not YYYY-MM-DD")
    text = "Dear customer, thank you for your order. " * 12
    ok(refused(dict(rows[0], mailbox=text), "mailbox is too long"), "[8] refused: a body in the name of the mailbox")
    ok(refused(dict(rows[0], sender=f"{text} <billing@mail.provider-a.test>"), "sender"), "[8] refused: a body in the sender's display name")
    ok(refused(dict(rows[0], sender=f"{'Dear customer, your order ' * 4}<billing@mail.provider-a.test>"), "display name"),
       "[8] refused: a display name longer than a name, even inside the cap of the field")
    ok(refused(dict(rows[0], to=f"ops@example.com {text}"), "to is too long"), "[8] refused: a body in the recipient")
    ok(refused(dict(rows[0], to="ops@example.com, thank you for your order"), "the one address"), "[8] refused: words after the recipient's address")
    ok(refused(dict(rows[0], date="2026-11-03 Dear customer, thank you"), "nothing after it"), "[8] refused: words after the date")
    ok(refused(dict(rows[0], date="2026-11-03T08:00:00Z" + text), "date is too long"), "[8] refused: a body after the date")
    ok(refused(dict(rows[0], mailbox="mailbox\u20281"), "mailbox is too long, or broken over lines"), "[8] refused: a line separator inside a field")
    ok(refused(dict(rows[0], list="List-Id: <news.provider-a.test>"), "never the header"), "[8] refused: a header where a flag belongs")
    ok(check_rows([dict(rows[0], date="2026-11-03T08:00:00+01:00", list=True, bulk=False)]) == [], "[8] accepted: a day and a time, and the two flags")
    out = group(rows, ["en", "it"], ["example.com"], hints)
    c = {x["domain"]: x for x in out["candidates"]}
    ok(set(c) == {"provider-a.test", "provider-x.test", "provider-y.co.example"}, "grouped by the sender's registrable domain, three candidates")
    ok(c["provider-a.test"]["kinds"] == {"invoice": 1, "welcome": 1} and c["provider-a.test"]["sender_hosts"] == 2, "two sender hosts, one service; kinds from English subjects")
    ok(c["provider-x.test"]["kinds"] == {"invoice": 1, "renewal": 1} and c["provider-x.test"]["bills"], "kinds from Italian subjects; it bills")
    ok(c["provider-y.co.example"]["kinds"] == {"sign-in": 1}, "an ending from the hints file is honoured; a sign-in notice is a kind")
    ok(out["dropped"] == {CODE: 1, REPLIED: 0, NO_WORD: 1, OWN: 1, AN_IP: 0},
       "dropped and counted: a code, a message that is no notification, the company's own mail")
    ok(c["provider-x.test"]["identities"] == ["person@example.test"] and c["provider-x.test"]["first"] == "2026-06-01" and c["provider-x.test"]["last"] == "2026-12-20",
       "the identity an account hangs on, first and last date")
    ok(c["provider-a.test"]["name"] == "Provider A" and c["provider-x.test"]["name"] == "", "a name only from the hints; otherwise the domain is the identity")
    dumped = json.dumps(out, ensure_ascii=False) + report(out) + last_line(out)
    ok(not any(r["subject"] in dumped for r in rows) and "123456" not in dumped, "no subject and no code in the output")
    ok(registrable("a.b.example.com") == "example.com" and registrable("x.example.co.uk") == "example.co.uk" and registrable("example.test") == "example.test",
       "registrable domain: two labels, three under a generic second level")
    ok(kind_of("Dinner on Friday?", ["en"]) == "" and kind_of("Reset your password", ["en"]) == "drop" and kind_of("Rechnung 2026-11", ["de"]) == "invoice",
       "a subject with no notification word is not a notification; a password reset is dropped")

    # [8] people are not services
    private = [
        {"sender": "Jane Roe <jane@roe-studio.test>", "to": "third.party@elsewhere.test", "subject": "Re: invoice for the painting", "date": "2026-10-02"},
        {"sender": "Sam Poe <sam@poe-family.test>", "to": "ops@example.com", "subject": "Welcome back!", "date": "2026-10-03"},
        {"sender": "Fwd: receipts <lee@lee-home.test>", "to": "ops@example.com", "subject": "FW: your receipt", "date": "2026-10-04"},
    ]
    ok(check_rows(private) == [], "[8] the rows of private correspondents are well formed")
    po = group(private, ["en"], ["example.com"], hints)
    ok(po["candidates"] == [] and po["dropped"][REPLIED] == 2, "[8] a reply and a forward are dropped and counted: a conversation is not a notification")
    ok([h["domain"] for h in po["hints"]] == ["poe-family.test"] and "identities" not in po["hints"][0] and "third.party" not in json.dumps(po),
       "[8] one notification from a sender that is not machine-like is a hint, not a candidate: no person's domain as a service, no third party's address as an identity")
    ok("only a hint" in report(po) and "1 hints" in last_line(po) and "only a hint" in po["hint"], "[8] the table, the last line and the JSON say a single notification is only a hint")
    one = group([dict(private[1], sender="no-reply@provider-n.test")], ["en"], [], hints)
    ok([x["domain"] for x in one["candidates"]] == ["provider-n.test"] and one["candidates"][0]["basis"] == "a machine-like sender"
       and one["candidates"][0]["identities"] == ["ops@example.com"], "[8] one notification from a machine-like sender is a candidate, with the address it was sent to")
    flagged = group([dict(private[1], sender="Sam Poe <sam@provider-l.test>", list=True)], ["en"], [], hints)
    ok(len(flagged["candidates"]) == 1 and not flagged["hints"], "[8] a row flagged as carrying a list header is from a machine-like sender")
    named = group([dict(private[1], sender="Sam Poe <billing@poe-family.test>")], ["en"], [], hints)
    ok(named["candidates"] == [] and len(named["hints"]) == 1, "[8] a person's name before billing@ is a person: one notification stays a hint")
    two = group([dict(private[1]), dict(private[1], subject="Your receipt", date="2026-10-09")], ["en"], [], hints)
    ok(len(two["candidates"]) == 1 and two["candidates"][0]["basis"].startswith("several notifications") and two["candidates"][0]["identities"] == [],
       "[8] more than one notification makes a candidate, marked as resting on no machine-like sender, with no identity taken")

    # [8] the company's own domains: the full domain, never a shared ending
    shared = [{"sender": "billing@other-firm.co.example", "to": "ops@our-firm.co.example", "subject": "Your invoice", "date": "2026-10-05"},
              {"sender": "no-reply@mail.our-firm.co.example", "to": "ops@our-firm.co.example", "subject": "Your invoice", "date": "2026-10-05"}]
    so = group(shared, ["en"], ["our-firm.co.example"], {"domains": {}, "suffixes": []})
    ok(so["dropped"][OWN] == 1 and len(so["candidates"]) == 1, "[8] --own matches the full own domain and what lies under it: another firm under the same ending is not the company")
    ok(under("mail.example.com", ["example.com"]) and not under("notexample.com", ["example.com"]) and not under("example.com.other.test", ["example.com"]),
       "[8] own domains are matched by exact host suffix")

    # [8] an IP address is not a domain; the heuristic is said wherever a domain is printed
    ips = [{"sender": "billing@[192.0.2.10]", "to": "ops@example.com", "subject": "Your invoice", "date": "2026-10-06"},
           {"sender": "192.0.2.11", "to": "ops@example.com", "subject": "Your invoice", "date": "2026-10-06"}]
    ok(check_rows(ips) == [], "[8] a sender that is an IP address is a well formed row")
    io = group(ips, ["en"], [], hints)
    ok(io["candidates"] == [] and io["hints"] == [] and io["dropped"][AN_IP] == 2 and registrable("192.0.2.10") == "" and is_ip("[IPv6:2001:db8::1]"),
       "[8] a sender that is an IP address is dropped and counted: not a domain, no service named '2.10'")
    ok("heuristic" in report(out) and "heuristic" in out["registrable"] and "two firms may show as one" in HEURISTIC,
       "[8] the table says the registrable domain is a heuristic, as the JSON does")
    ok(registrable("shop.firm.gv.at") == "firm.gv.at" and registrable("a.firm.co.example", ["co.example"]) == "firm.co.example"
       and registrable("a.firm.co.example") == "co.example",
       "[8] more generic second levels are known; an ending the heuristic does not know is still cut short, which is why the output says so")

    # [8] a changed password is a security notice, kept without its subject; a reset is dropped
    pw = [{"sender": "security@provider-s.test", "to": "ops@example.com", "subject": "Your password was changed", "date": "2026-10-07"},
          {"sender": "security@provider-s.test", "to": "ops@example.com", "subject": "Reset your password", "date": "2026-10-08"}]
    wo = group(pw, ["en"], [], hints)
    ok(wo["candidates"][0]["kinds"] == {"security": 1} and wo["dropped"][CODE] == 1 and "password" not in json.dumps(wo["candidates"]) + report(wo).split("Note:")[0].replace(CODE, ""),
       "[8] 'password was changed' is kept as a security notice by sender, recipient and date, never the subject; a password reset is dropped")
    ok("password\nreset" in __doc__ and "A notice that a password" in __doc__, "[8] the docstring says which password mail is dropped and which is kept")

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "repo" / ".git").mkdir(parents=True)
        ok(in_vcs_tree(Path(tmp) / "repo" / "rows.json") and not in_vcs_tree(Path(tmp) / "work" / "rows.json"), "a path inside a repository is recognised and refused")
        says = lambda out_: (lambda *a, **k: type("R", (), {"returncode": 0, "stdout": out_})())
        ok(inside_repository(Path(tmp) / "work" / "rows.json", run=says("true\nfalse\n")) and not inside_repository(Path(tmp) / "work" / "rows.json", run=says("false\nfalse\n")),
           "[11] git's own word decides where no marker shows: a folder git calls a work tree is a repository")
    shipped = load_hints(Path(__file__).resolve().with_name("provider-hints.json"))
    ok(len(shipped["domains"]) <= 2 and all(d.endswith(".test") for d in shipped["domains"]), "the shipped hints file holds at most two made-up examples")
    ok(not any(ch in json.dumps(WORDS, ensure_ascii=False) + __doc__ + HEURISTIC for ch in ("\u2014", "\u2013")), "no em dash and no en dash")
    print(f"selftest: {n} checks passed")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rows", nargs="?", help="a JSON list of metadata rows: sender, to, subject, date, mailbox")
    ap.add_argument("--lang", default="en", help="the languages of the subjects, by code: " + ",".join(WORDS) + " (default en)")
    ap.add_argument("--own", default="", help="the company's own mail domains, comma separated: mail from them is not a service")
    ap.add_argument("--hints", metavar="FILE", help="names for domains (default: provider-hints.json beside the rows, else the shipped one)")
    ap.add_argument("--out", metavar="FILE", help="write the candidates as JSON, outside every repository")
    ap.add_argument("--domain", nargs="+", metavar="HOST", help="print the registrable domain of each host and its name in the hints")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    here = Path(__file__).resolve().with_name("provider-hints.json")
    if a.domain:
        hints = load_hints(Path(a.hints).expanduser() if a.hints else here)
        for h in a.domain:
            host = sender_host(h[:254])
            if host is None:
                print(f"{safe(h, 80)}: not a host")
                continue
            if is_ip(host):
                print(f"{safe(host, 80)}: an IP address, not a domain: no service is named by it")
                continue
            dom = registrable(host, hints["suffixes"])
            hint = hints["domains"].get(dom)
            print(f"{host} -> {dom} -> " + (f"{hint['name']} ({hint['kind']})" if hint else "no name: the domain is the identity"))
        print("Note: " + HEURISTIC + ".")
        return
    if not a.rows:
        sys.exit("give the rows file, or --domain HOST, or --selftest")
    langs = [x for x in a.lang.split(",") if x]
    if not langs or any(x not in WORDS for x in langs):
        sys.exit(f"--lang takes: {', '.join(WORDS)}. For another language, say so: the rows are then grouped by hand")
    src = Path(a.rows).expanduser()
    if src.is_symlink():
        sys.exit("the rows file is a symbolic link: nothing read")
    if inside_repository(src):
        sys.exit("the rows file sits inside a repository (by a marker on disk, or by git's own word, which follows GIT_DIR): it holds "
                 "addresses. Keep it in a working folder outside every repository")
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"rows file not found: {safe(src)}")
    except (OSError, json.JSONDecodeError, RecursionError) as e:
        sys.exit(f"the rows file cannot be read as JSON: {safe(src)} ({safe(e)})")
    problems = check_rows(data)
    if problems:
        print(f"{len(problems)} problem(s) in {safe(src)}, nothing grouped:")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    beside = src.with_name("provider-hints.json")
    hints = load_hints(Path(a.hints).expanduser() if a.hints else beside if beside.is_file() else here)
    out = group(data, langs, [d for d in a.own.split(",") if d], hints)
    if a.out:
        dst = Path(a.out).expanduser()
        if dst.is_symlink() or inside_repository(dst):
            sys.exit("the candidates hold addresses: they are never written inside a repository, or through a link")
        if dst.is_dir():
            sys.exit(f"the output path is a folder: give the file to write ({safe(dst)})")
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except OSError as e:
            sys.exit(f"the candidates cannot be written: {safe(dst)} ({safe(e)})")
        print(f"ok   {safe(dst)}")
    else:
        sys.stdout.write(report(out))
    print(last_line(out))


if __name__ == "__main__":
    main()
