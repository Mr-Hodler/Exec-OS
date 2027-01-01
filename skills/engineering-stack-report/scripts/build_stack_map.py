#!/usr/bin/env python3
"""Build the stack map of a perimeter: the page, a table, a diff or a said-against-read comparison, from the stack model.

    python3 build_stack_map.py stack-map.json --check                      # validate only, list every problem, print the counted lines
    python3 build_stack_map.py stack-map.json ~/internal/stack-map.html --internal   # everything; refused inside a repository
    python3 build_stack_map.py stack-map.json docs/stack-map.html          # the repository build: providers and counts
    python3 build_stack_map.py stack-map.json out.html --external          # kinds of provider and open facts, for a reader outside
    python3 build_stack_map.py stack-map.json out.json                     # the reduced model of the same build (--external too)
    python3 build_stack_map.py stack-map.json --table providers            # one view as a Markdown table, at the same three tiers
    python3 build_stack_map.py stack-map.json --table systems --internal   # proposed rows for the Systems tab of onboarding-ops
    python3 build_stack_map.py stack-map.json --table services             # names, kind, billed: for the cost register of finance-ops
    python3 build_stack_map.py stack-map.json --table machines --internal  # every key, token and service account, by name
    python3 build_stack_map.py stack-map.json --diff previous.json         # counts of what appeared, went and moved; the names with --internal
    python3 build_stack_map.py stack-map.json --said said.json             # the owner's statements against what was read; the names with --internal
    python3 build_stack_map.py --sample                                    # a made-up model, to see the shape
    python3 build_stack_map.py --selftest

The model (references/stack-model.md) describes the stack of one perimeter, a company or a group: providers,
the organisations or accounts at each, what is inside each, which product and which environment each thing
belongs to (production, staging and the rest), containers, what uses what, which address answers with what,
domains, who holds each account (owners, administrators, the address it is registered under), the roles of
each organisation with what each may do and how many hold it, every key, token and service account by name,
the connectors of the session, and what was not read. Every entry carries its source, its level (observed, declared, notified, said,
unknown) and the date it was verified.

Three builds, by what they may hold (references/safe-operation.md, section 9):
  internal    with --internal (or --restricted, the word of the system page): everything, identities and account
              identifiers included. Refused inside a repository: by the markers on disk, and by asking git itself.
  repository  the default: providers, counts, findings counted by severity. No identity, no address, no account
              identifier, no organisation, resource, domain or host name, no role and no key by name.
  external    with --external: kinds of provider and open facts only.
The same wall holds for the page, the reduced model, every --table, --diff and --said. A reduced output is made
from an allowlist, then searched for every identity, identifier and name that must not be there, the translated
labels included. Both sides are folded first (compatibility forms, invisible characters, white space,
percent-escapes, character references, case), and a name is looked for inside every text, not only as a whole
value. One found, nothing is written. The search fails closed: an organisation or a resource named like a word
of a sentence that build shows stops it too, and the message says where.

The full model holds identities: it lives beside the internal dossier of the perimeter and is refused when it
sits inside a repository. --check types every field: a closed list of keys, a plain one-line text of bounded
length on every text field (a label or a reference far shorter than a sentence), no line or paragraph
separator, no invisible character, no percent-escape, nothing shaped like a secret, a sign-in link, a one-time
code or the header of a message.

What --check can show about the run, and what it cannot. It refuses what the file itself contradicts: a
provider seen in a source today with no row for that source, a row of sources_read or lookups dated another
day than the model, an unattended run with a mailbox, a lookup, a decision or any source but a connector, a
lookup whose `sent` is not a domain name or whose `go` is a refusal, a count that is not the count of its rows.
No check can know whether a body was opened, whether a lookup was made and left unlisted, or whether a subject
was pasted into a sentence of prose short enough to be one: the counts in `run` are written by the run and are
only as true as the run. The agent answers for those (references/safe-operation.md, section 9).

Every figure and every finding about structure is computed here from the model (references/stack-findings.md):
nothing is typed twice. Standard library only, no network; the one program ever started is git, asked one
question (`rev-parse`), before a full model is read or an internal page is written. One self-contained page: a
content security policy forbids every request, and model text is only ever inserted as text.

The look of the page follows the system page of this skill, whose design follows the unslop method by
Damir Sokolovsky (@heydamir), licensed CC BY 4.0. Keep this credit in any copy.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html as html_lib
import json
import re
import sys
import tempfile
import types
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import unquote

sys.dont_write_bytecode = True                              # the sibling import below must leave no cache in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:                                                        # one secret net, one repository test, one list of kinds for the whole skill
    from build_system_view import ASSIGN, ISO, embed, in_vcs_tree, is_name, md, md_table, safe, secrets_walk
    from notifications_to_services import PROVIDER_KINDS, git_says_inside, inside_repository
except ImportError:
    sys.exit("build_system_view.py and notifications_to_services.py must sit beside this script: the three share the secret net, "
             "the repository test and the kinds of provider")

LEVELS = ["observed", "declared", "notified", "said", "unknown"]
RANK = {"observed": 4, "declared": 3, "notified": 2, "said": 1, "unknown": 0}
# What each kind of source can prove. A connector read in this run observes; a repository, public records and a
# list the provider itself produced declare; a mailbox notification, a password manager title or a payee name is a
# trace; the owner's word is said.
SOURCE_LEVEL = {"connector": "observed", "repository": "declared", "public records": "declared", "provider export": "declared",
                "mailbox": "notified", "trace export": "notified", "owner": "said"}
PRODUCT_KINDS = ("product", "business", "shared")
# Who holds an account, never who can reach it: its owners, its administrators, its billing administrator and the
# one address it is registered under. A member is a person with access: that list belongs to onboarding-ops.
ROLES = ("owner", "administrator", "billing", "account")
ADMIN_ROLES = ("owner", "administrator")
HOLDER_ROLES = ROLES
# Where a resource runs, how it is reached, what a role or a key may do: each a word of a fixed list.
ENVIRONMENTS = ("production", "staging", "preview", "development", "test", "shared")
NON_PRODUCTION = ("staging", "preview", "development", "test")
EXPOSURES = ("public", "protected", "private")
PROTECTIONS = ("none", "sign-in", "access rule", "private network")
GRANTS = ("read", "write", "deploy", "secrets", "members", "billing", "everything")
CHANGE_GRANTS = ("write", "deploy", "secrets", "members", "everything")
PRIVILEGED_GRANTS = ("everything", "members", "secrets", "billing")
# Access held by no person: a key, a token, a service account, the identity of a pipeline, an installed application.
MACHINE_KINDS = ("api token", "deploy key", "service account", "pipeline identity", "application", "webhook")
CONTAINER_KINDS = ("container image", "container registry", "container service", "cluster")
DEFAULT_STALE_DAYS = 90
MACHINE_FLAGS = {"machine-wide": "can do everything", "machine-crossing": "across environments", "machine-stale": "idle",
                 "machine-expiry": "expiring"}
SEVERITIES = ["critical", "high", "medium", "low"]
FINDING_KINDS = ["said-read", "empty-organisation", "product-split", "shared-organisation", "unmapped-resource", "missing-sibling",
                 "domain-no-zone", "zone-no-registration", "domain-expiry", "single-administrator", "outside-identity",
                 "personal-address", "several-organisations", "billed-no-use", "region-mismatch", "connector-write",
                 "unrecognised-service", "environment-crossing", "open-non-production", "public-data", "two-step-off", "wide-role",
                 "outsider-privileged", "machine-wide", "machine-crossing", "machine-stale", "machine-expiry", "other"]
# The proposed remedy of each kind: a proposal for the owner to decide, never a step this skill takes.
REMEDY = {
    "said-read": "Correct the belief or the structure: decide which one is wanted, then record it",
    "empty-organisation": "Close it, or say what it is kept for",
    "product-split": "Move the product's resources into one organisation, or record the split as wanted",
    "shared-organisation": "Give each product its own organisation here, or change the rule for this provider",
    "unmapped-resource": "Name the product or business each belongs to, or remove what nobody claims",
    "missing-sibling": "Say whether the product needs one here too, or record that it does not",
    "domain-no-zone": "Point the domain at a zone, or let the registration lapse if it is no longer used",
    "zone-no-registration": "Bring the registration into an account of the perimeter, or remove the zone",
    "domain-expiry": "Renew it, and turn automatic renewal on",
    "single-administrator": "Add a second administrator on the company's own domain",
    "outside-identity": "Move the role to an address on the company's own domain",
    "personal-address": "Move the account to a company address, then remove the personal one",
    "several-organisations": "Merge them, or record why they stay apart",
    "billed-no-use": "Cancel the plan, or say what it pays for",
    "region-mismatch": "Move the data to the stated region, or record the exception with its reason",
    "connector-write": "Reconnect it with read scopes only, or record which task needs the write",
    "unrecognised-service": "Ask who opened it; close it if nobody claims it",
    "environment-crossing": "Give the non-production side its own copy with made-up data, or record why it reads production",
    "open-non-production": "Put a sign-in or an access rule in front of it, or take the address down",
    "public-data": "Close the public access, or record why this data is meant to be public",
    "two-step-off": "Require two-step sign-in for every account of the organisation",
    "wide-role": "Keep the widest role for two or three people; give the others the role their work needs",
    "outsider-privileged": "Move the role to a company address, or narrow what the outside account may do",
    "machine-wide": "Replace it with a key limited to what its task needs",
    "machine-crossing": "Use one key per environment, so that a leak in one does not reach the other",
    "machine-stale": "Revoke it if nothing uses it, or record what still does",
    "machine-expiry": "Renew it before the date, and update it where it is kept",
    "other": "",
}
LABEL_KEYS = ["Overview", "Providers", "Inside each organisation", "Product by provider", "Domains", "Identities and administrators",
              "Connectors", "Findings", "Not read", "Kinds of provider", "Now", "Structure", "Access", "Attention", "Filter",
              "Light", "Dark", "Auto", "Theme", "Provider", "Kind", "Level", "Status", "Organisation", "Organisations", "Resources",
              "Resource", "Product", "Region", "Verified", "Source", "Shown by", "Domain", "Registrar", "Zone served by",
              "Mail handled by", "Expiry", "Days left", "Records reveal", "Address", "Role", "On own domain", "Administrators",
              "Connector", "State", "Signed in as", "Reaches", "Access level", "In the perimeter", "Writes made", "Severity",
              "What", "Evidence", "Owner to decide", "Proposed remedy", "Decision", "By", "Date", "Why", "Said", "Read", "Result",
              "Why not", "What would make it readable", "Reached by", "Products", "Identities", "Billing", "Personal data",
              "Name", "Inside", "Account", "Plan", "Note", "Needs attention", "Evidence by level", "By kind of provider",
              "Recorded as decisions", "Said against read", "Read in this run", "Third-party lookups", "Counts", "About", "Id",
              "Automatic renewal", "Administrators read", "Providers by kind", "Holders of each account", "Environments", "Network",
              "Roles and machine access", "Environment", "Exposure", "Uses", "Host", "Protection", "Grants", "Scope", "People",
              "Outsiders", "Machines", "Kept in", "Created", "Last used", "Expires", "Containers", "Two-step sign-in",
              "Role list read", "Product by environment", "What uses what", "Routes", "Roles", "Machine access", "Attention"]
STATUSES = ["in use", "candidate", "confirmed by the owner, not read", "not recognised", "said, not read", "unknown"]

# Every key of every row, with what it may hold. id: a short identifier; s: a short text (a label, a reference);
# t: one sentence; w: a word of a fixed list; d: a date; b: true or false; n: a count; ids: a list of identifiers;
# host: a domain name; addr: an email address; seen: the rows of seen_in.
TOP_KEYS = {"perimeter", "generated", "lang", "labels", "own_domains", "personal_domains", "data_regions", "region_families",
            "expiry_days", "products", "providers", "organisations", "resources", "domains", "identities", "connectors", "findings",
            "decisions", "said", "sources_read", "sources_not_read", "lookups", "run", "routes", "roles", "machine_access", "stale_days"}
EVID = {"level": "w", "source": "s", "verified": "d"}
PRODUCT_KEYS = {"id": "id", "label": "s", "kind": "w", "owner": "s", "note": "t"}
PROVIDER_KEYS = {"id": "id", "label": "s", "kind": "w", "domain": "host", "personal_data": "b", "billing": "w", "separation": "w",
                 "recognised": "w", "seen_in": "seen", "note": "t", **EVID}
SEEN_KEYS = {"source": "w", "ref": "s", "date": "d"}
ORG_KEYS = {"id": "id", "provider": "id", "label": "s", "kind": "s", "account_ref": "s", "region": "s", "plan": "s", "billing": "w",
            "inside": "w", "administrators": "w", "role_list": "w", "two_step": "w", "decides": "s", "note": "t", **EVID}
RESOURCE_KEYS = {"id": "id", "organisation": "id", "kind": "s", "label": "s", "product": "id", "region": "s", "created": "d",
                 "personal_data": "b", "environment": "w", "exposure": "w", "uses": "ids", "note": "t", **EVID}
ROUTE_KEYS = {"host": "host", "resource": "id", "protection": "w", "note": "t", **EVID}
ROLE_KEYS = {"organisation": "id", "role": "s", "grants": "words", "scope": "s", "people": "n", "outsiders": "n", "machines": "n",
             "note": "t", **EVID}
MACHINE_KEYS = {"id": "id", "organisation": "id", "kind": "w", "label": "s", "grants": "words", "reaches": "ids", "kept_in": "s",
                "created": "d", "last_used": "d", "expires": "d", "note": "t", **EVID}
DOMAIN_KEYS = {"name": "host", "product": "id", "registrar": "s", "registrar_organisation": "id", "zone": "s", "zone_organisation": "id",
               "mail": "s", "expiry": "d", "auto_renew": "w", "reveals": "ids", "note": "t", **EVID}
IDENTITY_KEYS = {"organisation": "id", "address": "addr", "role": "w", "note": "t", **EVID}
CONNECTOR_KEYS = {"id": "id", "label": "s", "kind": "w", "provider": "id", "state": "w", "signed_in_as": "s", "organisations": "ids",
                  "access": "w", "write_needed": "s", "in_perimeter": "w", "writes_made": "n", "note": "t", **EVID}
FINDING_KEYS = {"id": "id", "kind": "w", "severity": "w", "what": "t", "evidence": "t", "about": "ids", "owner": "s", "remedy": "t", **EVID}
DECISION_KEYS = {"finding": "id", "decision": "w", "by": "s", "date": "d", "why": "t"}
SAID_KEYS = {"what": "t", "date": "d", "provider": "s", "organisations": "n", "resources": "n", "resource_kind": "s", "product": "s",
             "organisation": "s", "domain": "s", "registrar": "s", "zone": "s", "mail": "s", "in_use": "b"}
READ_KEYS = {"source": "s", "kind": "w", "reached_by": "s", "date": "d", "searches": "n", "messages": "n", "bodies_opened": "n"}
NOT_READ_KEYS = {"source": "s", "kind": "w", "why": "t", "would_need": "t"}
LOOKUP_KEYS = {"service": "s", "sent": "host", "go": "s", "date": "d"}
RUN_KEYS = {"unattended": "b", "mailboxes_read": "n", "bodies_opened": "n", "third_party_lookups": "n", "identities_in_repository": "n",
            "sign_in_or_enumeration_attempts": "n", "writes_through_connectors": "n"}
MUST_BE_ZERO = ("bodies_opened", "identities_in_repository", "sign_in_or_enumeration_attempts", "writes_through_connectors")
# What a connector outside the perimeter may carry: it is counted, with the kind of its provider, and nothing names it.
OUTSIDE_FORBIDS = ("label", "provider", "signed_in_as", "organisations", "write_needed", "note")
# A message never enters the model: not its body, not its subject. These keys are refused wherever they appear.
BODY_KEYS = {"body", "snippet", "text", "html", "content", "preview", "message", "subject", "headers", "raw", "excerpt"}
SHORT = 80                                                  # a label, a reference, a name, a pointer to a source
LINE = 200                                                  # one sentence: a note, a reason, what a finding says
MAX_TEXT = LINE
MAX_ROWS = 5000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}")
ADDRESS = re.compile(r"[^@\s]{1,64}@[A-Za-z0-9.-]{1,190}")
HOST = re.compile(r"(?=.{1,253}$)[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+")
LANG = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})?")
DEFAULT_EXPIRY_DAYS = 60
NOBODY = "the owner of the perimeter"
INVISIBLE = ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp")       # controls, format characters, separators of lines and paragraphs
AT_FORMS = "\uff20\ufe6b"                                   # characters that stand in for @
PERCENT = re.compile(r"%[0-9A-Fa-f]{2}")
# Shapes that have no place in a stack model, beyond the shared net of build_system_view.py.
MORE_SECRETS = re.compile(
    r"-----BEGIN [A-Z0-9 ]{1,60}-----"                                          # an armoured block of any kind: a key, a certificate
    r"|\bPuTTY-User-Key-File-\d|\bssh-(?:rsa|dss|ed25519)\s+AAAA[0-9A-Za-z+/]{16}|\becdsa-sha2-[a-z0-9-]+\s+AAAA"
    r"|(?<![\w.+-])[A-Za-z0-9._%+-]{1,64}:[^\s:@/]{1,200}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"      # user:password@host, with no scheme
    r"|\b(?:bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}|\bauthori[sz]ation\s*:", re.I)
PASS_ASSIGN = re.compile(r"(?<![A-Za-z])(?:pass(?:word|wd|phrase|code)?|pwd|passwort|kennwort|contrase[nñ]a|mot de passe)"
                         r"\s{0,3}[=:]\s{0,3}['\"]?([^\s'\",;]{1,300})", re.I)
LINK = re.compile(r"\b(?:https?|ftp)://([^\s/<>\"'?#]*)([^\s<>\"']*)", re.I)
LINK_WORDS = re.compile(r"reset|recover|verif|confirm|activat|invit|magic|token|log-?in|sign-?in|sign_in|auth|otp|unsubscribe|passw|"
                        r"one-?time|session|callback|join|sso", re.I)
CODE_WORD = r"(?:code|otp|pin|passcode|codice|c[oó]digo|kode)"
ONE_TIME = re.compile(r"\b" + CODE_WORD + r"\b\s*(?:is|è|e'|es|ist|est|:|=|#)?\s*(?:\d{4,8}|\d{3}[ -]\d{3})\b(?![-/.]\d)"
                      r"|\b(?:\d{4,8}|\d{3}[ -]\d{3})\s+(?:is|è|es|ist|est)\b.{0,24}\b" + CODE_WORD + r"\b", re.I)
HEADER = re.compile(r"\b(?:subject|oggetto|betreff|objet|asunto)\s?:|(?:^|[\"'“‘;,]\s?)(?:re|fw|fwd|aw|wg|tr|rif)\s?:\s", re.I)
# The ref of a mailbox sighting is what notifications_to_services.py prints, kinds and counts: never a subject.
MAILBOX_REF_WORDS = {"sign-in", "sign-ins", "security", "invoice", "invoices", "renewal", "renewals", "welcome", "welcomes", "notice",
                     "notices", "notification", "notifications", "message", "messages", "and"}
# A go is who gave it. These are not a go.
NO_GO = {"no", "none", "not", "nobody", "no one", "n/a", "na", "false", "denied", "refused", "pending", "unknown", "tbd", "to confirm",
         "not given", "not asked", "nein", "non", "nessuno", "niente", "ninguno", "nadie", "keine", "keiner", "aucun", "personne", "-", "?"}


def rows(m: dict, key: str) -> list[dict]:
    v = m.get(key)
    return [r for r in v if isinstance(r, dict)] if isinstance(v, list) else []


def is_date(v) -> bool:
    if not isinstance(v, str) or not ISO.match(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def strongest(seen: list) -> str:
    best = "unknown"
    for s in seen:
        lv = SOURCE_LEVEL.get(s.get("source") if isinstance(s, dict) else None, "unknown")
        if RANK[lv] > RANK[best]:
            best = lv
    return best


# ---------------------------------------------------------------- the wall: one folded form, one list of what must not leave

SPELLED = [(re.compile(r"\s*[\[({<]\s*(?:at|chiocciola|arroba)\s*[\])}>]\s*"), "@"),
           (re.compile(r"\s*[\[({<]\s*(?:dot|punto|punkt|point)\s*[\])}>]\s*"), ".")]


def fold(s) -> tuple[str, str]:
    """A text as it is compared: percent-escapes and character references resolved, compatibility forms and accents
    reduced, invisible characters dropped, case folded. Returned with single spaces, and with no white space at all."""
    s = str(s)
    for _ in range(3):                                      # an escape of an escape
        t = html_lib.unescape(unquote(s))
        if t == s:
            break
        s = t
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) not in (*INVISIBLE, "Mn", "Me"))
    s = unicodedata.normalize("NFKC", s).casefold()
    for rx, to in SPELLED:
        s = rx.sub(to, s)
    spaced = " ".join(s.split())
    return spaced, "".join(spaced.split())


VOCAB = {fold(w)[1] for w in (*LABEL_KEYS, *PROVIDER_KINDS, *LEVELS, *SEVERITIES, *SOURCE_LEVEL, *STATUSES, *PRODUCT_KINDS, "No product",
                              "internal", "repository", "external", "yes", "no", "read", "not read", "partly read",
                              "no organisation read", "a source", "outside the perimeter", *ENVIRONMENTS, *EXPOSURES, *PROTECTIONS,
                              *GRANTS, *MACHINE_KINDS, *CONTAINER_KINDS, "routes", "roles", "machine access")}


def banned_values(m: dict, build: str) -> list[tuple[str, str, int]]:
    """What a reduced build must not carry: (the value folded, what it is, the shortest length looked for inside a
    text). A shorter value is matched as a whole value only. A name that equals a fixed word of the page, or a name
    the build may show (a provider, a product, the perimeter in the repository build), is not banned."""
    allowed = set(VOCAB)
    if build == "repository":
        allowed |= {fold(x.get("label", ""))[1] for key in ("providers", "products") for x in rows(m, key)} | {fold(m.get("perimeter", ""))[1]}
    out: dict = {}

    def ban(v, what: str, least: int) -> None:
        q = fold(v or "")[1]
        if q and q not in allowed:
            out.setdefault(q, (what, least))                # the first name of a value wins: an identity before a name

    for x in rows(m, "identities"):
        ban(x.get("address"), "an identity", 4)
    for c in rows(m, "connectors"):
        ban(c.get("signed_in_as"), "who a connector is signed in as", 4)
    for o in rows(m, "organisations"):
        ban(o.get("account_ref"), "an account identifier", 4)
    for o in rows(m, "organisations"):
        ban(o.get("label"), "an organisation's name", 4)
    for d in rows(m, "domains"):
        ban(d.get("name"), "a domain's name", 4)
    for key in ("own_domains", "personal_domains"):
        for d in m.get(key, []) if isinstance(m.get(key), list) else []:
            ban(str(d).lstrip("@"), "a domain's name", 4)
    for r in rows(m, "resources"):
        ban(r.get("label"), "a resource's name", 5)
    for x in rows(m, "routes"):
        ban(x.get("host"), "a host name", 4)
    for x in rows(m, "machine_access"):
        ban(x.get("label"), "the name of a key or machine identity", 5)
    if build == "external":
        for p in rows(m, "providers"):
            ban(p.get("label"), "a provider's name", 4)
            ban(p.get("domain"), "a provider's domain", 4)
        for p in rows(m, "products"):
            ban(p.get("label"), "a product's name", 4)
        ban(m.get("perimeter"), "the perimeter's name", 4)
    return [(q, what, least) for q, (what, least) in out.items()]


def leaks_in(text, banned: list) -> list[str]:
    """What a text carries that must not leave. A fixed word of the page is not searched: it is the script's own."""
    q = fold(text)[1]
    if not q or q in VOCAB:
        return []
    found = ["an address"] if "@" in q else []
    for b, what, least in banned:
        if b == q or (len(b) >= least and b in q):
            found.append(what)
    return found


def leak_check(m: dict, D: dict) -> list[str]:
    """A reduced build is searched for what must not be in it: every address, every account identifier, every
    organisation, resource and domain name; in the external build every provider, product and perimeter name too.
    Every text is searched, the translated labels and the keys included, folded, and a name is looked for inside it."""
    banned = banned_values(m, D.get("build", "repository"))
    found = []

    def walk(v, path):
        if isinstance(v, dict):
            for k, x in v.items():
                for what in leaks_in(k, banned):
                    found.append(f"{what} (a key under {path or 'the build'})")
                walk(x, f"{path}.{k}" if path else str(k))
        elif isinstance(v, list):
            if path in ("labelKeys", "levelNames", "severityNames"):        # the script's own lists of fixed words
                return
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif isinstance(v, str):
            for what in leaks_in(v, banned):
                found.append(f"{what} (in {safe(path, 60)})")
    walk(D, "")
    return sorted(set(found))


def leaks_in_output(m: dict, build: str, text: str) -> list[str]:
    """The same search over a printed output: a table, a diff, a comparison. Markdown escapes are undone first."""
    banned = banned_values(m, build)
    found = set()
    for line in text.splitlines():
        for t in (line, line.replace("\\", "")):
            found.update(leaks_in(t, banned))
    return sorted(found)


def refuse_leak(build: str, what: str, leaks: list[str]) -> None:
    if leaks:
        sys.exit(f"the {build} {what} would carry {'; '.join(leaks)}: nothing written. A text of the model that this build "
                 "shows (a label, a kind, a reason) names something that stays in the internal build. Reword it in the model; "
                 "where an organisation or a resource is rightly called like a word this build shows, give it its own label")


# ---------------------------------------------------------------- validation

def secret_here(v: str) -> str:
    """'' or what the text looks like: a secret, a sign-in link, a one-time code. Wider than the shared net, for this mode."""
    if MORE_SECRETS.search(v):
        return "a secret (a key block, credentials in an address, a bearer token)"
    for val in PASS_ASSIGN.findall(v):
        if not is_name(val):
            return "a password written out"
    for sep, val in ASSIGN.findall(v):
        if sep == "=" and len(val) >= 4 and not is_name(val):
            return "a secret written out"
    for host, rest in LINK.findall(v):
        if "?" in rest or "#" in rest or LINK_WORDS.search(rest) or any(len(seg) >= 16 and re.search(r"[A-Za-z]", seg) and re.search(r"\d", seg)
                                                                       for seg in re.split(r"[/=&.]", rest)):
            return "a sign-in, reset or one-time link"
    if ONE_TIME.search(v):
        return "a one-time code"
    return ""


def text_problem(v, limit: int) -> str:
    """'' or why this is not a plain one-line text of at most `limit` characters."""
    if not isinstance(v, str):
        return ("must be one plain line of text, not a list or an object: a list of lines is how a message body or a set of "
                "subjects arrives")
    if "\n" in v or "\r" in v:
        return "a line break: it looks like a message body or a pasted block. One line, a pointer, not the content"
    odd = next((ch for ch in v if unicodedata.category(ch) in INVISIBLE), None)
    if odd is not None:
        return (f"an invisible character, a line separator or a paragraph separator (U+{ord(odd):04X}): a text of the model is one "
                "plain line")
    if any(ch in v for ch in AT_FORMS):
        return "a character that stands in for @: write the plain character, where an address belongs at all"
    if PERCENT.search(v):
        return "a percent-escape: write the character itself"
    if len(v) > limit:
        return (f"{len(v)} characters looks like a message body or a pasted block: at most {limit} here, a pointer, not the content"
                if limit >= LINE else f"{len(v)} characters: a label or a reference holds at most {limit}, a sentence belongs in a note")
    if HEADER.search(v):
        return "looks like the header of a message (a subject line, a reply or forward prefix): a message never enters the model"
    what = secret_here(v)
    if what:
        return f"looks like {what}: it has no place in the model, refer to it by name instead (a secret)"
    return ""


def body_walk(obj, root: str, P: list[str]) -> None:
    """Nothing of a message in the model: no body or subject key, and every text, wherever it sits, one plain line."""
    def walk(v, path, depth=0):
        if depth > 8:
            P.append(f"{path}: nested too deep for a stack model")
            return
        if isinstance(v, dict):
            for k, x in v.items():
                if str(k).lower() in BODY_KEYS:
                    P.append(f"{path}.{safe(k, 40)}: a message never enters the model. Keep the sender's domain, the address it "
                             "was sent to and the date; the subject stays in the working rows, the body is never opened")
                elif text_problem(str(k), SHORT):
                    P.append(f"{path}: a key is not a plain short name")
                walk(x, f"{path}.{safe(k, 40)}", depth + 1)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]", depth + 1)
        elif isinstance(v, str):
            bad = text_problem(v, LINE)
            if bad:
                P.append(f"{path}: {bad}")
    walk(obj, root)


def kind_problem(kind: str, v) -> str:
    if kind == "s":
        return text_problem(v, SHORT)
    if kind == "t":
        return text_problem(v, LINE)
    if kind == "w":
        return "" if isinstance(v, str) and len(v) <= 60 else "must be one word of its fixed list"
    if kind == "id":
        return "" if isinstance(v, str) and (v == "" or ID.fullmatch(v)) else "must be a short identifier (letters, digits, dot, dash, underscore, colon, slash)"
    if kind == "d":
        return "" if v == "" or is_date(v) else "must be a date as YYYY-MM-DD"
    if kind == "b":
        return "" if isinstance(v, bool) else "is true or false; leave it out when nobody knows"
    if kind == "n":
        return "" if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else "is a count"
    if kind == "ids":
        return "" if isinstance(v, list) and all(isinstance(x, str) and ID.fullmatch(x) for x in v) else "is a list of identifiers"
    if kind == "words":
        return "" if isinstance(v, list) and all(isinstance(x, str) and 0 < len(x) <= 30 for x in v) else "is a list of words of its fixed list"
    if kind == "host":
        return "" if isinstance(v, str) and (v == "" or HOST.fullmatch(v)) else "must be a domain name in lower case, and nothing else"
    if kind == "addr":
        return "" if isinstance(v, str) and ADDRESS.fullmatch(v) and not text_problem(v, 254) else "must be an email address"
    if kind == "seen":
        return "" if isinstance(v, list) and all(isinstance(x, dict) for x in v) else "is a list of rows: source, ref, date"
    return ""


def entry(P: list[str], where: str, e, keys: dict, need: tuple) -> bool:
    """A row: an object, only keys of the schema, every value of its type, what is needed present."""
    if not isinstance(e, dict):
        P.append(f"{where}: not an object")
        return False
    stray = sorted(str(k) for k in e if k not in keys)
    if stray:
        P.append(f"{where}: keys that are not part of the schema: {safe(', '.join(stray))}")
    fine = True
    for k, kind in keys.items():
        if k in e:
            bad = kind_problem(kind, e[k])
            if bad:
                P.append(f"{where}: {k} {bad}" if bad.startswith(("must", "is ")) else f"{where}.{k}: {bad}")
                fine = False
    for k in need:
        if e.get(k) in (None, "", []):
            P.append(f"{where}: no {k}" + (": say which call, file, record, export or statement showed it" if k == "source" else ""))
    return fine


def evidence(P: list[str], where: str, e: dict) -> None:
    """Source, level and date on every entry."""
    if e.get("level") not in LEVELS:
        P.append(f"{where}: level must be one of {', '.join(LEVELS)}")
    if not e.get("source"):
        P.append(f"{where}: no source: say which call, file, record, export or statement showed it")
    if not is_date(e.get("verified")):
        P.append(f"{where}: verified must be a date as YYYY-MM-DD")


def word(P: list[str], where: str, e: dict, key: str, allowed: tuple) -> None:
    if key in e and e[key] not in allowed:
        P.append(f"{where}: {key} must be one of: " + ", ".join(repr(a) if a == "" else a for a in allowed))


def unique_ids(P: list[str], what: str, items: list[dict], key: str = "id") -> dict:
    out: dict = {}
    for i, x in enumerate(items):
        v = x.get(key)
        if not isinstance(v, str) or not ID.fullmatch(v):
            P.append(f"{what}[{i}]: {key} must be a short identifier (letters, digits, dot, dash, underscore, colon, slash)")
            continue
        if v in out:
            P.append(f"{what}[{i}]: {key} '{safe(v, 60)}' is used twice")
        out[v] = x
    return out


def label_problem(v) -> str:
    """A label is a fixed word of the page, translated: letters and the few marks a word needs. No digit, no @."""
    if not isinstance(v, str) or not v or len(v) > 60:
        return "is a word of the page translated, at most 60 characters"
    if text_problem(v, 60):
        return text_problem(v, 60)
    for ch in v:
        if not (unicodedata.category(ch)[0] in "LM" or ch in " '\u2019.,()/-"):
            return "holds a digit, an @ or a sign that a translated word does not need: a label names nothing"
    return ""


def region_family(m: dict, region: str) -> str | None:
    """The family a region belongs to, as the model declares it: the family's own name, a member, or a member ending
    in * as a prefix. None when the model places it nowhere."""
    r = str(region).strip().lower()
    fams = m.get("region_families") if isinstance(m.get("region_families"), dict) else {}
    for fam, members in fams.items():
        if r == str(fam).strip().lower():
            return fam
    for fam, members in fams.items():
        for x in members if isinstance(members, list) else []:
            x = str(x).strip().lower()
            if r == x or (x.endswith("*") and len(x) > 1 and r.startswith(x[:-1])):
                return fam
    return None


def validate(m) -> list[str]:
    P: list[str] = []
    if not isinstance(m, dict):
        return ["the model is not an object"]
    if m.get("build") in ("repository", "external"):
        return ["this is a reduced model, made for a repository or an outside reader: pages, tables and comparisons are built "
                "from the full model, which lives beside the internal dossier"]
    stray = sorted(str(k) for k in m if k not in TOP_KEYS)
    if stray:
        P.append(f"model: keys that are not part of a stack model: {safe(', '.join(stray))}")
    if not isinstance(m.get("perimeter"), str) or not m.get("perimeter"):
        P.append("model: no perimeter: the company or the group the owner named")
    elif text_problem(m["perimeter"], SHORT):
        P.append(f"model.perimeter: {text_problem(m['perimeter'], SHORT)}")
    if not is_date(m.get("generated")):
        P.append("model: generated must be a date as YYYY-MM-DD")
    if not LANG.fullmatch(str(m.get("lang", "en"))):
        P.append("model: lang is a language code such as en or it")
    labels = m.get("labels", {})
    if not isinstance(labels, dict) or any(k not in LABEL_KEYS for k in labels):
        P.append("model: labels may translate only the page's fixed words (view names, heads, column names), each at most 60 characters")
    else:
        for k, v in labels.items():
            if label_problem(v):
                P.append(f"model: labels['{safe(k, 40)}'] {label_problem(v)}")
    for key in ("own_domains", "personal_domains"):
        v = m.get(key, [])
        if not isinstance(v, list) or any(not isinstance(x, str) or not HOST.fullmatch(x.lstrip("@").lower()) for x in v):
            P.append(f"model: {key} must be a list of domain names")
    v = m.get("data_regions", [])
    if not isinstance(v, list) or any(not isinstance(x, str) or not x or len(x) > 40 for x in v):
        P.append("model: data_regions must be a list of short words")
    fams = m.get("region_families", {})
    if not isinstance(fams, dict) or len(fams) > 60 or any(
            not isinstance(k, str) or not k or len(k) > 40 or not isinstance(x, list) or len(x) > 200
            or any(not isinstance(y, str) or not y or len(y) > 60 for y in x) for k, x in fams.items()):
        P.append("model: region_families maps the name of a family of regions to the region names that belong to it, "
                 "each a short word; a name ending in * stands for every region that starts so")
    days = m.get("expiry_days", DEFAULT_EXPIRY_DAYS)
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 365:
        P.append("model: expiry_days is a whole number of days, from 1 to 365")
    idle = m.get("stale_days", DEFAULT_STALE_DAYS)
    if isinstance(idle, bool) or not isinstance(idle, int) or not 1 <= idle <= 730:
        P.append("model: stale_days is a whole number of days, from 1 to 730: how long a key may go unused before it is called idle")
    for key in ("products", "providers", "organisations", "resources", "domains", "identities", "connectors", "findings", "decisions",
                "said", "sources_read", "sources_not_read", "lookups", "routes", "roles", "machine_access"):
        v = m.get(key, [])
        if not isinstance(v, list):
            P.append(f"model: {key} must be a list")
        elif len(v) > MAX_ROWS:
            P.append(f"model: {key} holds more than {MAX_ROWS} rows: that is not a map anyone reads")
        elif any(not isinstance(x, dict) for x in v):
            P.append(f"model: every row of {key} must be an object")
    body_walk({k: v for k, v in m.items() if k != "labels"}, "model", P)
    secrets_walk(m, "model", P)
    if P:
        return P

    # every row typed, before anything is looked up in anything
    need = {"products": (PRODUCT_KEYS, ("id", "label", "kind")), "providers": (PROVIDER_KEYS, ("id", "label", "kind", "seen_in")),
            "organisations": (ORG_KEYS, ("id", "provider", "label", "inside")), "resources": (RESOURCE_KEYS, ("id", "organisation", "kind", "label")),
            "domains": (DOMAIN_KEYS, ("name",)), "identities": (IDENTITY_KEYS, ("organisation", "address", "role")),
            "connectors": (CONNECTOR_KEYS, ("id", "state", "access", "in_perimeter")),
            "findings": (FINDING_KEYS, ("id", "kind", "severity", "what", "evidence", "remedy")),
            "decisions": (DECISION_KEYS, ("finding", "decision", "by", "date", "why")), "said": (SAID_KEYS, ("what",)),
            "sources_read": (READ_KEYS, ("source", "kind", "date")), "sources_not_read": (NOT_READ_KEYS, ("source", "why", "would_need")),
            "lookups": (LOOKUP_KEYS, ("service", "sent", "go", "date")),
            "routes": (ROUTE_KEYS, ("host", "resource", "protection")), "roles": (ROLE_KEYS, ("organisation", "role", "grants")),
            "machine_access": (MACHINE_KEYS, ("id", "organisation", "kind", "label", "grants"))}
    for key, (keys, must) in need.items():
        for i, x in enumerate(rows(m, key)):
            entry(P, f"{key}[{i}]", x, keys, must)
            if key == "providers" and isinstance(x.get("seen_in"), list):
                for j, s in enumerate(x["seen_in"]):
                    entry(P, f"{key}[{i}].seen_in[{j}]", s, SEEN_KEYS, ("source", "date"))
    run = m.get("run")
    if not isinstance(run, dict):
        P.append("model: no run: the counted lines of the self-check (mailboxes_read, bodies_opened, third_party_lookups, "
                 "identities_in_repository, sign_in_or_enumeration_attempts, writes_through_connectors)")
    else:
        entry(P, "run", run, RUN_KEYS, ())
        for key in sorted(set(RUN_KEYS) - {"unattended"}):
            if key not in run:
                P.append(f"run: {key} is a count, written even when it is 0")
    if P:
        return P

    gen = m["generated"]
    products = unique_ids(P, "products", rows(m, "products"))
    providers = unique_ids(P, "providers", rows(m, "providers"))
    orgs = unique_ids(P, "organisations", rows(m, "organisations"))
    res_ids = unique_ids(P, "resources", rows(m, "resources"))
    unique_ids(P, "connectors", rows(m, "connectors"))
    unique_ids(P, "machine_access", rows(m, "machine_access"))

    def dated(w: str, x: dict, key: str = "verified") -> None:
        if is_date(x.get(key)) and x[key] > gen:
            P.append(f"{w}: {key} is {x[key]}, after the date of the model ({gen})")

    def placed(w: str, x: dict) -> None:
        reg = x.get("region")
        if reg and fams and reg.lower() not in [r.lower() for r in m.get("data_regions", [])] and region_family(m, reg) is None:
            P.append(f"{w}: region '{safe(reg, 60)}' is in no family of region_families: add it to the family it belongs to, "
                     "so that it is compared with the stated regions and not guessed")

    for i, x in enumerate(rows(m, "products")):
        word(P, f"products[{i}]", x, "kind", PRODUCT_KINDS)
    seen_today: set = set()
    for i, x in enumerate(rows(m, "providers")):
        w = f"providers[{i}]"
        evidence(P, w, x)
        dated(w, x)
        word(P, w, x, "kind", tuple(PROVIDER_KINDS))
        word(P, w, x, "billing", ("yes", "no", "unknown", ""))
        word(P, w, x, "separation", ("per product", "shared", ""))
        word(P, w, x, "recognised", ("yes", "no", ""))
        seen = x.get("seen_in", [])
        for j, s in enumerate(seen):
            if s.get("source") not in SOURCE_LEVEL:
                P.append(f"{w}.seen_in[{j}]: source must be one of {', '.join(SOURCE_LEVEL)}")
                continue
            if not is_date(s.get("date")):
                P.append(f"{w}.seen_in[{j}]: date must be YYYY-MM-DD")
            dated(f"{w}.seen_in[{j}]", s, "date")
            if s.get("date") == gen:
                seen_today.add(s["source"])
            if s["source"] == "mailbox" and s.get("ref"):
                if any(t not in MAILBOX_REF_WORDS for t in re.findall(r"[^\W\d_][\w-]*", s["ref"].lower())) or not re.search(r"\d", s["ref"]):
                    P.append(f"{w}.seen_in[{j}]: the ref of a mailbox sighting is kinds and counts, as notifications_to_services.py "
                             "prints them (invoice 3, welcome 1): never a subject, never a sender's words")
        if seen and x.get("level") in LEVELS and x["level"] != strongest(seen):
            P.append(f"{w}: level '{x['level']}' does not follow from the sources that showed it ({strongest(seen)}): "
                     "a level is what the strongest source proves, never more")
    for i, x in enumerate(rows(m, "organisations")):
        w = f"organisations[{i}]"
        evidence(P, w, x)
        dated(w, x)
        placed(w, x)
        word(P, w, x, "inside", ("read", "not read"))
        word(P, w, x, "administrators", ("read", "not read", ""))
        word(P, w, x, "role_list", ("read", "not read", ""))
        word(P, w, x, "two_step", ("enforced", "not enforced", ""))
        if x.get("two_step") and x.get("level") in LEVELS and RANK[x["level"]] < RANK["declared"]:
            P.append(f"{w}: two_step cannot be set at level {x['level']}: whether two-step sign-in is required is read at the provider "
                     "or from its own export; otherwise leave it empty, which reads 'not read'")
        word(P, w, x, "billing", ("yes", "no", "unknown", ""))
        if x.get("provider") not in providers:
            P.append(f"{w}: provider '{safe(x.get('provider'), 60)}' is not in providers")
        for key, what in (("inside", "what is inside is"), ("administrators", "the list of administrators is"),
                          ("role_list", "the list of roles and of who holds each is")):
            if x.get(key) == "read" and x.get("level") in LEVELS and RANK[x["level"]] < RANK["declared"]:
                P.append(f"{w}: {key} cannot be 'read' at level {x['level']}: {what} read at the provider or from its own export")
    for i, x in enumerate(rows(m, "resources")):
        w = f"resources[{i}]"
        evidence(P, w, x)
        dated(w, x)
        placed(w, x)
        if x.get("organisation") not in orgs:
            P.append(f"{w}: organisation '{safe(x.get('organisation'), 60)}' is not in organisations")
        if x.get("product") and x["product"] not in products:
            P.append(f"{w}: product '{safe(x.get('product'), 60)}' is not in products; leave it empty when it maps to none")
        word(P, w, x, "environment", (*ENVIRONMENTS, ""))
        word(P, w, x, "exposure", (*EXPOSURES, ""))
        if x.get("exposure") and x.get("level") in LEVELS and RANK[x["level"]] < RANK["declared"]:
            P.append(f"{w}: exposure cannot be set at level {x['level']}: how a resource is reached is read at the provider or in "
                     "its configuration; otherwise leave it empty, which reads 'not read'")
        for u in x.get("uses", []):
            if u == x.get("id") or u not in res_ids:
                P.append(f"{w}: uses names '{safe(u, 60)}': each is the id of another resource of the model")
    names = set()
    for i, x in enumerate(rows(m, "domains")):
        w = f"domains[{i}]"
        evidence(P, w, x)
        dated(w, x)
        name = x.get("name", "")
        if name in names:
            P.append(f"{w}: the domain '{safe(name, 80)}' is listed twice")
        names.add(name)
        if x.get("product") and x["product"] not in products:
            P.append(f"{w}: product '{safe(x.get('product'), 60)}' is not in products")
        for key, free in (("registrar", ("", "elsewhere")), ("zone", ("", "none")), ("mail", ("", "none"))):
            v = x.get(key, "")
            if v not in free and v not in providers:
                P.append(f"{w}: {key} is a provider id, or one of: " + ", ".join(repr(f) if f == "" else f for f in free))
        for key, of in (("registrar_organisation", "registrar"), ("zone_organisation", "zone")):
            v = x.get(key)
            if v and (v not in orgs or orgs[v].get("provider") != x.get(of)):
                P.append(f"{w}: {key} must be an organisation of the provider named in {of}")
        word(P, w, x, "auto_renew", ("on", "off", ""))
        if x.get("auto_renew") in ("on", "off") and x.get("level") in LEVELS and RANK[x["level"]] < RANK["declared"]:
            P.append(f"{w}: auto_renew cannot be '{x['auto_renew']}' at level {x['level']}: automatic renewal is read at the registrar "
                     "or from its own export; otherwise leave it empty, which reads 'not read'")
        if any(r not in providers for r in x.get("reveals", [])):
            P.append(f"{w}: reveals is a list of provider ids: the services its records name")
    for i, x in enumerate(rows(m, "identities")):
        w = f"identities[{i}]"
        evidence(P, w, x)
        dated(w, x)
        if x.get("role") == "member":
            P.append(f"{w}: a member is a person with access, not a holder of the account: who can reach what per person is kept "
                     "by onboarding-ops, never here. Keep owners, administrators and the address the account is registered under")
        else:
            word(P, w, x, "role", ROLES)
        if x.get("organisation") not in orgs:
            P.append(f"{w}: organisation '{safe(x.get('organisation'), 60)}' is not in organisations")
    hosts: set = set()
    for i, x in enumerate(rows(m, "routes")):
        w = f"routes[{i}]"
        evidence(P, w, x)
        dated(w, x)
        word(P, w, x, "protection", PROTECTIONS)
        if x.get("host") in hosts:
            P.append(f"{w}: the host '{safe(x.get('host'), 80)}' is listed twice")
        hosts.add(x.get("host"))
        if x.get("resource") not in res_ids:
            P.append(f"{w}: resource '{safe(x.get('resource'), 60)}' is not in resources: a route names the resource that answers at that host")
        if x.get("level") in LEVELS and RANK[x["level"]] < RANK["declared"]:
            P.append(f"{w}: a route is read at the provider or in the configuration, never traced or said: level {x['level']} is refused")
    held: set = set()
    for i, x in enumerate(rows(m, "roles")):
        w = f"roles[{i}]"
        evidence(P, w, x)
        dated(w, x)
        if x.get("organisation") not in orgs:
            P.append(f"{w}: organisation '{safe(x.get('organisation'), 60)}' is not in organisations")
        wrong = [g for g in x.get("grants", []) if g not in GRANTS]
        if wrong:
            P.append(f"{w}: grants holds words of a fixed list ({', '.join(GRANTS)}), not '{safe(wrong[0], 30)}'")
        if x.get("outsiders", 0) > x.get("people", 0):
            P.append(f"{w}: outsiders are counted among people: {x.get('outsiders')} of {x.get('people', 0)} cannot be")
        k = (x.get("organisation"), str(x.get("role")).lower())
        if k in held:
            P.append(f"{w}: the role is listed twice for this organisation")
        held.add(k)
    for i, x in enumerate(rows(m, "machine_access")):
        w = f"machine_access[{i}]"
        evidence(P, w, x)
        dated(w, x)
        dated(w, x, "created")
        dated(w, x, "last_used")
        word(P, w, x, "kind", MACHINE_KINDS)
        if x.get("organisation") not in orgs:
            P.append(f"{w}: organisation '{safe(x.get('organisation'), 60)}' is not in organisations")
        wrong = [g for g in x.get("grants", []) if g not in GRANTS]
        if wrong:
            P.append(f"{w}: grants holds words of a fixed list ({', '.join(GRANTS)}), not '{safe(wrong[0], 30)}'")
        for u in x.get("reaches", []):
            if u not in res_ids or res_ids[u].get("organisation") != x.get("organisation"):
                P.append(f"{w}: reaches names '{safe(u, 60)}': each is a resource of the same organisation; leave the list empty when "
                         "the key reaches the whole organisation")
        if is_date(x.get("created")) and is_date(x.get("last_used")) and x["last_used"] < x["created"]:
            P.append(f"{w}: last_used is before created")
    for i, x in enumerate(rows(m, "connectors")):
        w = f"connectors[{i}]"
        evidence(P, w, x)
        dated(w, x)
        word(P, w, x, "state", ("signed in", "not signed in"))
        word(P, w, x, "access", ("read", "read and write", "unknown"))
        word(P, w, x, "in_perimeter", ("yes", "no", "unknown"))
        if "kind" in x or x.get("in_perimeter") == "no":
            word(P, w, dict(x, kind=x.get("kind", "")), "kind", tuple(PROVIDER_KINDS))
        if x.get("in_perimeter") == "no":
            held = [k for k in OUTSIDE_FORBIDS if x.get(k)]
            if held:
                P.append(f"{w}: a connector outside the perimeter is counted, with the kind of its provider and nothing else: "
                         f"remove {', '.join(held)}. Who it is signed in as, what it reaches and what it is called are not the owner's to list")
        elif not x.get("label"):
            P.append(f"{w}: no label")
        if x.get("provider") and x["provider"] not in providers:
            P.append(f"{w}: provider '{safe(x.get('provider'), 60)}' is not in providers")
        if any(r not in orgs for r in x.get("organisations", [])):
            P.append(f"{w}: organisations is a list of organisation ids the connector reaches")
        if x.get("state") == "not signed in" and x.get("signed_in_as"):
            P.append(f"{w}: a connector that is not signed in is signed in as nobody")
        if x.get("writes_made", 0) != 0:
            P.append(f"{w}: writes_made must be 0: a connector is read, nothing is written through it in this mode")
    seen_ids = set()
    for i, x in enumerate(rows(m, "findings")):
        w = f"findings[{i}]"
        evidence(P, w, x)
        word(P, w, x, "kind", tuple(FINDING_KINDS))
        word(P, w, x, "severity", tuple(SEVERITIES))
        if x.get("id") in seen_ids:
            P.append(f"{w}: id '{safe(x.get('id'), 60)}' is used twice")
        seen_ids.add(x.get("id"))
    for i, x in enumerate(rows(m, "decisions")):
        w = f"decisions[{i}]"
        word(P, w, x, "decision", ("wanted so",))
        dated(w, x, "date")
        if str(x.get("finding", "")).startswith("domain-expiry:"):
            P.append(f"{w}: a date does not become wanted: no decision is recorded on a domain close to expiry")
    check_said(P, "said", rows(m, "said"), typed=True)
    kinds_read: set = set()
    boxes = listed = 0
    for i, x in enumerate(rows(m, "sources_read")):
        w = f"sources_read[{i}]"
        word(P, w, x, "kind", tuple(SOURCE_LEVEL))
        if x.get("date") != gen:
            P.append(f"{w}: dated {x.get('date')}, and the model is dated {gen}: sources_read lists what this run read. "
                     "An earlier reading stays in seen_in and verified, not here")
            continue
        kinds_read.add(x.get("kind"))
        if x.get("kind") == "mailbox":
            boxes += 1
            listed += x.get("messages", 0)
            if "messages" not in x or "bodies_opened" not in x:
                P.append(f"{w}: a mailbox row carries messages (how many notifications were listed) and bodies_opened")
        if x.get("bodies_opened", 0) != 0:
            P.append(f"{w}: bodies_opened must be 0: a mailbox is read as sender, recipient, subject and date, nothing else")
    for i, x in enumerate(rows(m, "sources_not_read")):
        if x.get("kind"):
            word(P, f"sources_not_read[{i}]", x, "kind", tuple(SOURCE_LEVEL))
    looks = 0
    for i, x in enumerate(rows(m, "lookups")):
        w = f"lookups[{i}]"
        if x.get("date") != gen:
            P.append(f"{w}: dated {x.get('date')}, and the model is dated {gen}: lookups lists the ones this run made")
            continue
        looks += 1
        go = " ".join(str(x.get("go", "")).lower().split())
        if go in NO_GO or go.startswith(("no ", "not ", "non ", "without ", "senza ", "ohne ", "sans ", "sin ")):
            P.append(f"{w}: go is '{safe(x.get('go'), 40)}': a lookup that sends a domain to a third party happens only on the "
                     "owner's go, and go says who gave it. A lookup made without one broke a limit of this mode: say so to the owner")
    run = m["run"]
    for key in MUST_BE_ZERO:
        if run.get(key) != 0:
            P.append(f"run: {key} must be 0. If it is not, the run broke a limit of this mode: say so to the owner before anything else")
    if run.get("mailboxes_read") != boxes:
        P.append(f"run: mailboxes_read is {run.get('mailboxes_read')}, and sources_read lists {boxes} mailbox row(s) dated {gen}: the two must agree")
    if run.get("third_party_lookups") != looks:
        P.append(f"run: third_party_lookups is {run.get('third_party_lookups')}, and lookups lists {looks} row(s) dated {gen}: "
                 "every lookup that sends a domain name to a third party is listed, with the owner's go")
    # what the file itself shows about the run: a source that showed something today was read today
    for src in sorted(seen_today - kinds_read):
        P.append(f"run: a provider was seen in a {src} on {gen}, and sources_read lists no {src} row of that date: what showed "
                 "a provider today was read today, and is counted")
    if "mailbox" in seen_today and boxes and not listed:
        P.append(f"run: a provider was seen in a mailbox on {gen}, and the mailbox rows list 0 messages: the two must agree")
    traced = [f"{key}[{i}]" for key in ("organisations", "resources", "domains", "identities", "connectors", "routes", "roles", "machine_access") for i, x in enumerate(rows(m, key))
              if x.get("level") == "notified" and x.get("verified") == gen]
    if traced and not kinds_read & {"mailbox", "trace export"}:
        P.append(f"run: {traced[0]}" + (f" and {len(traced) - 1} more" if len(traced) > 1 else "") + f" rest on a trace verified on {gen}, "
                 "and sources_read lists no mailbox and no trace export of that date")
    if run.get("unattended") is True:
        if boxes or looks:
            P.append("run: an unattended run reads no mailbox and makes no third-party lookup")
        others = sorted(k for k in (kinds_read | seen_today) - {"connector"} if k not in ("mailbox",) or not boxes)
        if others:
            P.append("run: an unattended run reads again the connectors already listed and nothing else: this model shows " + ", ".join(others))
        if any(x.get("date") == gen for x in rows(m, "decisions")) or any(x.get("date") == gen for x in rows(m, "said")):
            P.append("run: a decision and a statement are the owner's word in the session: an unattended run records none")
    # a label names nothing: checked against every name of the model, once the rows are known to be well formed
    everything = banned_values(m, "external")
    for k, v in labels.items():
        hit = leaks_in(v, everything)
        if hit:
            P.append(f"model: labels['{safe(k, 40)}'] repeats {hit[0]}: a label translates a fixed word of the page, and it is "
                     "shown in every build")
    return P


def check_said(P: list[str], what: str, said: list, typed: bool = False) -> None:
    for i, x in enumerate(said):
        w = f"{what}[{i}]"
        if not typed and not entry(P, w, x, SAID_KEYS, ("what",)):
            continue
        counts = "provider" in x and ("organisations" in x or "resources" in x or "in_use" in x)
        placed = all(k in x for k in ("product", "provider", "organisation"))
        dom = "domain" in x and any(k in x for k in ("registrar", "zone", "mail", "product"))
        if not (counts or placed or dom):
            P.append(f"{w}: a statement is one of: a provider with organisations, resources or in_use; a product with its provider "
                     "and its organisation; a domain with its registrar, zone, mail or product")


# ---------------------------------------------------------------- what the model says, computed

class Index:
    """The model, joined once."""

    def __init__(self, m: dict):
        self.m = m
        self.gen = m.get("generated", "")
        self.products = {p["id"]: p for p in rows(m, "products")}
        self.providers = {p["id"]: p for p in rows(m, "providers")}
        self.orgs = {o["id"]: o for o in rows(m, "organisations")}
        self.by_provider: dict = {pid: [] for pid in self.providers}
        for o in rows(m, "organisations"):
            self.by_provider.setdefault(o["provider"], []).append(o)
        self.by_org: dict = {oid: [] for oid in self.orgs}
        for r in rows(m, "resources"):
            self.by_org.setdefault(r["organisation"], []).append(r)
        self.ids_by_org: dict = {oid: [] for oid in self.orgs}
        for x in rows(m, "identities"):
            self.ids_by_org.setdefault(x["organisation"], []).append(x)
        self.own = [d.lower().lstrip("@") for d in m.get("own_domains", [])]
        self.personal = [d.lower().lstrip("@") for d in m.get("personal_domains", [])]
        self.regions = [r.lower() for r in m.get("data_regions", [])]
        self.days = m.get("expiry_days", DEFAULT_EXPIRY_DAYS)
        self.stale = m.get("stale_days", DEFAULT_STALE_DAYS)
        self.res = {r["id"]: r for r in rows(m, "resources")}
        self.roles_by_org: dict = {}
        for x in rows(m, "roles"):
            self.roles_by_org.setdefault(x["organisation"], []).append(x)

    def rname(self, rid) -> str:
        r = self.res.get(rid)
        return f"{r['kind']} {r['label']}" if r else str(rid or "")

    def org_provider(self, oid):
        return self.orgs.get(oid, {}).get("provider")

    def plabel(self, pid) -> str:
        return self.providers[pid]["label"] if pid in self.providers else str(pid or "")

    def olabel(self, oid) -> str:
        return self.orgs[oid]["label"] if oid in self.orgs else str(oid or "")

    def prodlabel(self, pid) -> str:
        return self.products[pid]["label"] if pid in self.products else ""

    def resources_of(self, pid) -> list[dict]:
        return [r for o in self.by_provider.get(pid, []) for r in self.by_org.get(o["id"], [])]

    def inside_read(self, pid) -> bool:
        os_ = self.by_provider.get(pid, [])
        return bool(os_) and all(o.get("inside") == "read" for o in os_)

    def inside_state(self, pid) -> str:
        """In words, for a column of the matrix: how much of what is inside this provider was read."""
        os_ = self.by_provider.get(pid, [])
        if not os_:
            return "no organisation read"
        n = sum(1 for o in os_ if o.get("inside") == "read")
        return "read" if n == len(os_) else "not read" if n == 0 else "partly read"

    def admins_read(self, o: dict) -> bool:
        """Only a list of administrators read in full at the provider says how many there are."""
        return o.get("administrators") == "read"

    def on(self, address: str, domains: list[str]) -> bool:
        d = address.rsplit("@", 1)[-1].lower()
        return any(d == x or d.endswith("." + x) for x in domains)

    def region_inside(self, region: str) -> bool:
        """Whether a region is one the owner states: by its own name, or by the family the model places it in
        (region_families). With no family declared the comparison is by name alone."""
        if region.lower() in self.regions:
            return True
        fam = region_family(self.m, region)
        return fam is not None and fam.lower() in self.regions

    def decides(self, org: dict | None = None, product: str | None = None) -> str:
        if org and org.get("decides"):
            return org["decides"]
        if product and self.products.get(product, {}).get("owner"):
            return self.products[product]["owner"]
        return NOBODY


def status_of(p: dict) -> str:
    """Nothing is in use unless observed or declared; a trace is a candidate until the owner confirms."""
    lv = p.get("level")
    if lv in ("observed", "declared"):
        return "in use"
    if lv == "notified":
        return "not recognised" if p.get("recognised") == "no" else "confirmed by the owner, not read" if confirmed(p) else "candidate"
    if lv == "said":
        return "said, not read"
    return "unknown"


def confirmed(p: dict) -> bool:
    """The owner said the service is his: among its sources, or as his answer on a candidate."""
    return any(isinstance(s, dict) and s.get("source") == "owner" for s in p.get("seen_in", [])) or p.get("recognised") == "yes"


def tail(address: str) -> str:
    """A short stable mark for an address inside a finding's id: the id names no person."""
    return hashlib.sha256(address.lower().encode("utf-8")).hexdigest()[:6]


def slug(s, n: int = 40) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(s)).strip("-")[:n]


def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def kinds_line(res: list[dict]) -> str:
    c: dict = {}
    for r in res:
        c[r["kind"]] = c.get(r["kind"], 0) + 1
    return ", ".join(f"{n} {k}" for k, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0])))


def compare_said(X: Index, said: list[dict]) -> list[dict]:
    """Each statement of the owner against what was read: agrees, differs, or not read. `topic` says what kind of
    statement it is, and names nothing."""
    plab = {p["label"].lower(): pid for pid, p in X.providers.items()}
    olab = {o["label"].lower(): oid for oid, o in X.orgs.items()}
    prlab = {p["label"].lower(): pid for pid, p in X.products.items()}

    def find(v, ids: dict, labs: dict):
        return v if v in ids else labs.get(str(v).lower())

    out = []

    seen = set()

    def row(s, field, said_v, read_v, result, key, topic, pid=None):
        if (field, str(said_v)) in seen:                    # the same statement, in the model and in the file: once
            return
        seen.add((field, str(said_v)))
        out.append({"what": s.get("what", ""), "field": field, "said": str(said_v), "read": str(read_v), "result": result,
                    "key": slug(key, 70), "date": s.get("date", ""), "topic": topic, "provider": pid})

    for s in said:
        if "domain" in s and not all(k in s for k in ("product", "provider", "organisation")):
            d = next((x for x in rows(X.m, "domains") if x["name"] == str(s["domain"]).lower()), None)
            for f in ("registrar", "zone", "mail", "product"):
                if f not in s:
                    continue
                if d is None:
                    row(s, f"{s['domain']}: {f}", s[f], "domain not in the model", "not read", f"{s['domain']}-{f}", f"the {f} of a domain")
                    continue
                want = find(s[f], X.products, prlab) if f == "product" else find(s[f], X.providers, plab)
                want = want if want is not None else s[f]
                got = d.get(f, "")
                lab = X.prodlabel if f == "product" else X.plabel
                res = "not read" if got == "" else "agrees" if got == want else "differs"
                row(s, f"{d['name']}: {f}", lab(want) or want, lab(got) or got or "not read", res, f"{d['name']}-{f}", f"the {f} of a domain",
                    got if got in X.providers else None)
            continue
        pid = find(s.get("provider"), X.providers, plab)
        if pid is None:
            row(s, "provider", s.get("provider", ""), "not in the model: add it at level said", "not read", f"{s.get('provider', '')}-provider",
                "a provider the model does not hold")
            continue
        p, os_ = X.providers[pid], X.by_provider.get(pid, [])
        if all(k in s for k in ("product", "provider", "organisation")):
            prod, oid = find(s["product"], X.products, prlab), find(s["organisation"], X.orgs, olab)
            holds = sorted({o["id"] for o in os_ for r in X.by_org.get(o["id"], []) if r.get("product") == prod})
            where = ", ".join(X.olabel(h) for h in holds)
            if not holds:
                res = "not read" if not X.inside_read(pid) else "differs"
                row(s, f"{X.prodlabel(prod) or s['product']} at {p['label']}", X.olabel(oid) or s["organisation"],
                    "no resource of this product found" if res == "differs" else "not read", res, f"{pid}-{s['product']}-place",
                    "the organisation that holds a product", pid)
            else:
                row(s, f"{X.prodlabel(prod) or s['product']} at {p['label']}", X.olabel(oid) or s["organisation"], where,
                    "agrees" if holds == [oid] else "differs", f"{pid}-{s['product']}-place", "the organisation that holds a product", pid)
        if "organisations" in s:
            res = "not read" if p.get("level") != "observed" else "agrees" if len(os_) == s["organisations"] else "differs"
            row(s, f"{p['label']}: organisations", s["organisations"], len(os_) if res != "not read" else "not read at the provider", res,
                f"{pid}-organisations", "how many organisations a provider holds", pid)
        if "resources" in s:
            kind = s.get("resource_kind")
            res_ = [r for r in X.resources_of(pid) if not kind or r["kind"] == kind]
            res = "not read" if not X.inside_read(pid) else "agrees" if len(res_) == s["resources"] else "differs"
            row(s, f"{p['label']}: {kind or 'resource'}s", s["resources"], len(res_) if res != "not read" else "inside not read", res,
                f"{pid}-{kind or 'resources'}", "how many resources a provider holds", pid)
        if "in_use" in s:
            used = status_of(p) == "in use"
            res = "agrees" if used == s["in_use"] else "differs" if used else "not read"
            row(s, f"{p['label']}: in use", "yes" if s["in_use"] else "no", "yes" if used else status_of(p), res, f"{pid}-in-use",
                "whether a provider is in use", pid)
    return out


def findings_of(m: dict, said: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """Every finding about structure, computed from the model, then the rows a person typed, then the owner's
    decisions: a finding the owner answered 'wanted so' is a decision, not a defect. Returns the findings and the
    said-against-read rows. Each finding carries the providers it is about, for the internal build to show beside it."""
    X = Index(m)
    out: list[dict] = []

    def add(kind, key, sev, what, ev, level="observed", org=None, product=None, about=None, heuristic=False, prov=()):
        out.append({"id": f"{kind}:{key}", "kind": kind, "severity": sev, "what": what, "evidence": ev, "level": level,
                    "owner": X.decides(org, product), "remedy": REMEDY[kind], "about": about or [], "heuristic": heuristic, "state": "open",
                    "providers": [X.plabel(x) for x in dict.fromkeys(prov) if x in X.providers]})

    said_rows = compare_said(X, (rows(m, "said")) + list(said or []))
    for s in said_rows:
        if s["result"] == "differs":
            add("said-read", s["key"], "medium", f"Said and read differ on {s['field']}: said {s['said']}, read {s['read']}",
                f"the owner's statement{' of ' + s['date'] if s['date'] else ''}, against the model", "observed", prov=[s.get("provider")])

    for pid, p in X.providers.items():
        os_ = X.by_provider.get(pid, [])
        # where the owner wants one organisation per product, several organisations are the rule, not a finding
        if len(os_) >= 2 and p.get("separation") != "per product":
            add("several-organisations", pid, "low", f"{p['label']} holds {len(os_)} organisations or accounts: " + ", ".join(o["label"] for o in os_),
                f"{len(os_)} organisations listed at the provider", p["level"], about=[pid], prov=[pid])
        by_prod: dict = {}
        for o in os_:
            res = X.by_org.get(o["id"], [])
            if o.get("inside") == "read" and not res:
                add("empty-organisation", o["id"], "low", f"{o['label']} at {p['label']} holds nothing", "inside read, no resource listed",
                    o["level"], org=o, about=[o["id"]], prov=[pid])
                if o.get("billing") == "yes":
                    add("billed-no-use", o["id"], "medium", f"{o['label']} at {p['label']} is billed and holds nothing",
                        "billing read as yes, inside read, no resource listed", o["level"], org=o, about=[o["id"]], prov=[pid])
            loose = [r for r in res if not r.get("product")]
            if loose:
                add("unmapped-resource", o["id"], "low", f"{plural(len(loose), 'resource')} in {o['label']} at {p['label']} "
                    f"{'maps' if len(loose) == 1 else 'map'} to no product: " + ", ".join(r["label"] for r in loose[:6]) + (" and more" if len(loose) > 6 else ""),
                    f"{len(loose)} of {len(res)} resources with no product", o["level"], org=o, about=[o["id"]], prov=[pid])
            prods = sorted({r["product"] for r in res if r.get("product") and X.products[r["product"]].get("kind") != "shared"})
            for pr in prods:
                by_prod.setdefault(pr, []).append(o)
            if p.get("separation") == "per product" and len(prods) >= 2:
                add("shared-organisation", o["id"], "low", f"{o['label']} at {p['label']} holds resources of {len(prods)} products, "
                    f"where the owner wants them apart: " + ", ".join(X.prodlabel(x) for x in prods),
                    "resources of several products in one organisation", o["level"], org=o, about=[o["id"]], prov=[pid])
            odd: dict = {}
            for thing in [o, *res]:
                reg = str(thing.get("region") or "")
                if not reg or not X.regions or X.region_inside(reg):
                    continue
                pd = thing.get("personal_data", p.get("personal_data")) if thing is not o else p.get("personal_data")
                if pd is False:
                    continue
                odd[reg] = "medium" if pd is True or odd.get(reg) == "medium" else "low"
            for reg, sev in sorted(odd.items()):
                fam = region_family(m, reg)
                add("region-mismatch", f"{o['id']}:{slug(reg)}", sev, f"{o['label']} at {p['label']} is in region {reg}"
                    + (f" (family {fam})" if fam and fam.lower() != reg.lower() else "") + f"; the owner states "
                    f"{', '.join(m.get('data_regions', []))} for his data" + ("" if sev == "medium" else " (whether it holds personal data is not known)"),
                    "region as read at the provider" + (", placed by the model's region_families" if fam else ", compared by name: the model declares no family for it"),
                    o["level"], org=o, about=[o["id"]], prov=[pid])
            ids = X.ids_by_org.get(o["id"], [])
            admins = [x for x in ids if x["role"] in ADMIN_ROLES]
            # one traced address is not a count: only a list read in full says there is no second administrator
            if X.admins_read(o) and len(admins) == 1:
                add("single-administrator", o["id"], "medium", f"{o['label']} at {p['label']} has a single administrator",
                    "the list of administrators was read in full: 1 owner or administrator", o["level"], org=o, about=[o["id"]], prov=[pid])
            for x in ids:
                if X.personal and X.on(x["address"], X.personal):
                    add("personal-address", f"{o['id']}:{x['role']}:{tail(x['address'])}", "high", f"{o['label']} at {p['label']} hangs on a personal address ({x['role']})",
                        f"the {x['role']} address is on a domain the owner lists as personal", x["level"], org=o, about=[o["id"]], prov=[pid])
                elif X.own and not X.on(x["address"], X.own):
                    add("outside-identity", f"{o['id']}:{x['role']}:{tail(x['address'])}", "medium",
                        f"{o['label']} at {p['label']} has {'an' if x['role'][0] in 'aeiou' else 'a'} {x['role']} address outside the company's own domains",
                        f"the {x['role']} address is not on the company's own domains", x["level"], org=o, about=[o["id"]], prov=[pid])
        for pr, held in sorted(by_prod.items()):
            if len(held) >= 2:
                add("product-split", f"{pr}/{pid}", "medium", f"{X.prodlabel(pr)} is spread over {len(held)} organisations at {p['label']}: "
                    + ", ".join(o["label"] for o in held), "resources of one product in several organisations", min((o["level"] for o in held), key=RANK.get),
                    product=pr, about=[pid, pr], prov=[pid])
        siblings = [x for x, pr in X.products.items() if pr.get("kind") == "product"]
        have = [x for x in siblings if x in by_prod]
        if p.get("separation") != "shared" and len(have) >= 2 and len(have) > len(siblings) - len(have) and X.inside_read(pid):
            for x in siblings:
                if x not in have:
                    add("missing-sibling", f"{x}/{pid}", "low", f"{X.prodlabel(x)} has nothing at {p['label']}, where {plural(len(have), 'other product')} "
                        f"have a resource", "a comparison between products: to confirm with the owner", p["level"], product=x, about=[pid, x], heuristic=True, prov=[pid])
        # a service the owner confirmed as his is not "billed and not used": nothing read inside it is a gap, listed under Not read
        if p.get("billing") == "yes" and not os_ and RANK[p["level"]] <= RANK["notified"] and not confirmed(p):
            add("billed-no-use", pid, "medium", f"{p['label']} bills, and nothing read shows a resource or a sign of use",
                "billing seen; no organisation read; the owner has not confirmed the service", p["level"], about=[pid], prov=[pid])
        if p.get("level") == "notified" and not confirmed(p):
            no = p.get("recognised") == "no"
            add("unrecognised-service", pid, "medium" if no else "low", f"{p['label']} was seen only in traces" + (", and nobody recognises it" if no else
                ": a candidate until the owner confirms it"), "shown by: " + ", ".join(sorted({s['source'] for s in p.get('seen_in', [])})), "notified", about=[pid], prov=[pid])

    today = date.fromisoformat(X.gen)
    for d in rows(m, "domains"):
        reg, zone = d.get("registrar", ""), d.get("zone", "")
        if reg in X.providers and zone == "none":
            add("domain-no-zone", d["name"], "medium", f"{d['name']} is registered at {X.plabel(reg)} and no zone serves it",
                "registration read; name servers answer with no zone", d["level"], product=d.get("product"), about=[d["name"]], prov=[reg])
        if zone in X.providers and reg == "elsewhere":
            add("zone-no-registration", d["name"], "medium", f"{d['name']} has a zone at {X.plabel(zone)} and is registered in no account of the perimeter",
                "zone read; registration not found in the registrar accounts read", d["level"], product=d.get("product"), about=[d["name"]], prov=[zone])
        if d.get("expiry"):
            left = (date.fromisoformat(d["expiry"]) - today).days
            auto = d.get("auto_renew", "")
            # automatic renewal read as on: a date ahead is the renewal date, not a deadline. Past it, the renewal did not happen
            if left <= X.days and not (auto == "on" and left >= 0):
                sev = "critical" if left <= 7 else "high" if left <= 30 else "medium"
                add("domain-expiry", d["name"], sev, f"{d['name']} " + (f"expired {plural(-left, 'day')} ago" if left < 0 else f"expires in {plural(left, 'day')}")
                    + f", on {d['expiry']}" + (", although automatic renewal was read as on" if auto == "on" else ""),
                    "expiry date as read; automatic renewal " + ("read as " + auto if auto else "not read"), d["level"], product=d.get("product"),
                    about=[d["name"]], prov=[reg])
    for c in rows(m, "connectors"):
        if c.get("state") == "signed in" and c.get("access") == "read and write" and not c.get("write_needed"):
            name = c.get("label") or f"A connector outside the perimeter ({c.get('kind', 'other')})"
            add("connector-write", c["id"], "medium", f"{name} holds write scopes, where reading would do",
                "scopes as the connector reports them", c["level"], about=[c["id"]], prov=[c.get("provider")])

    # environments, exposure and access: what crosses from non-production into production, what stands open, what a key may do
    for r in rows(m, "resources"):
        o = X.orgs.get(r["organisation"], {})
        if r.get("environment") in NON_PRODUCTION:
            for u in r.get("uses", []):
                t = X.res.get(u, {})
                if t.get("environment") == "production":
                    add("environment-crossing", f"{r['id']}/{u}", "high" if t.get("personal_data") is True else "medium",
                        f"{r['kind']} {r['label']} ({r['environment']}) uses {t['kind']} {t['label']}, which is production",
                        "the binding as read; the environment of each side as read", min((r["level"], t["level"]), key=RANK.get), org=o,
                        product=r.get("product"), about=[r["id"], u], prov=[o.get("provider"), X.org_provider(t.get("organisation"))])
        if r.get("exposure") == "public" and r.get("personal_data") is True:
            add("public-data", r["id"], "high", f"{r['kind']} {r['label']} holds personal data and can be read by anyone",
                "exposure read as public; personal data as stated for the resource", r["level"], org=o, product=r.get("product"),
                about=[r["id"]], prov=[o.get("provider")])
    for x in rows(m, "routes"):
        r = X.res.get(x["resource"], {})
        if r.get("environment") in NON_PRODUCTION and x.get("protection") == "none":
            o = X.orgs.get(r.get("organisation"), {})
            add("open-non-production", x["host"], "medium", f"{x['host']} answers with {r['kind']} {r['label']} ({r['environment']}) "
                "and nothing stands in front of it", "the route and its protection as read at the provider or in the configuration; "
                "the address was not opened", x["level"], org=o, product=r.get("product"), about=[x["host"]], prov=[o.get("provider")])
    for oid, o in X.orgs.items():
        pid = o["provider"]
        if o.get("two_step") == "not enforced":
            heavy = any(r.get("environment") == "production" for r in X.by_org.get(oid, [])) or X.providers.get(pid, {}).get("personal_data") is True
            add("two-step-off", oid, "high" if heavy else "medium", f"{o['label']} at {X.plabel(pid)} does not require two-step sign-in",
                "the setting of the organisation as read", o["level"], org=o, about=[oid], prov=[pid])
        rs = X.roles_by_org.get(oid, [])
        if o.get("role_list") == "read" and rs:
            total = sum(r.get("people", 0) for r in rs)
            wide = sum(r.get("people", 0) for r in rs if "everything" in r.get("grants", []))
            if wide >= 3 and wide * 2 > total:
                add("wide-role", oid, "medium", f"{wide} of {total} people at {o['label']} ({X.plabel(pid)}) hold a role that can do everything",
                    "the roles and their counts as read; a person with two roles is counted twice", o["level"], org=o, about=[oid],
                    heuristic=True, prov=[pid])
        for r in rs:
            if r.get("outsiders", 0) and set(r.get("grants", [])) & set(PRIVILEGED_GRANTS):
                add("outsider-privileged", f"{oid}/{slug(r['role'])}", "medium", f"{plural(r['outsiders'], 'account')} outside the company's own "
                    f"domains: role {r['role']} at {o['label']} ({X.plabel(pid)})", "the role and its holders as read, counted by domain",
                    r["level"], org=o, about=[oid], prov=[pid])
    for k in rows(m, "machine_access"):
        o = X.orgs.get(k["organisation"], {})
        pid = o.get("provider")
        grants = set(k.get("grants", []))
        name = f"The {k['kind']} {k['label']} at {o.get('label', '')} ({X.plabel(pid)})"
        if "everything" in grants:
            add("machine-wide", k["id"], "medium", f"{name} can do everything", "its scope as the provider lists it", k["level"], org=o,
                about=[k["id"]], prov=[pid])
        reach = [X.res[u] for u in k.get("reaches", []) if u in X.res] or X.by_org.get(k["organisation"], [])
        lower = sorted({r.get("environment") for r in reach} & set(NON_PRODUCTION))
        if lower and any(r.get("environment") == "production" for r in reach) and grants & set(CHANGE_GRANTS):
            add("machine-crossing", k["id"], "medium", f"{name} can change production and {lower[0]} alike",
                "what it reaches as read; the environment of each resource as read", k["level"], org=o, about=[k["id"]], prov=[pid])
        if k.get("last_used"):
            idle = (today - date.fromisoformat(k["last_used"])).days
            if idle > X.stale:
                add("machine-stale", k["id"], "medium" if grants & set(CHANGE_GRANTS) else "low", f"{name} was last used {plural(idle, 'day')} ago",
                    f"last use as the provider reports it; idle means more than {X.stale} days", k["level"], org=o, about=[k["id"]], prov=[pid])
        if k.get("expires"):
            left = (date.fromisoformat(k["expires"]) - today).days
            if left <= X.days:
                add("machine-expiry", k["id"], "high" if 0 <= left <= 7 else "medium", name + (f" expired {plural(-left, 'day')} ago" if left < 0
                    else f" expires in {plural(left, 'day')}") + f", on {k['expires']}", "expiry date as the provider reports it", k["level"],
                    org=o, about=[k["id"]], prov=[pid])

    taken = {f["id"] for f in out}
    for f in rows(m, "findings"):
        if f.get("id") in taken:
            continue
        out.append({"id": f["id"], "kind": f["kind"], "severity": f["severity"], "what": f["what"], "evidence": f["evidence"],
                    "level": f.get("level", ""), "owner": f.get("owner") or NOBODY, "remedy": f["remedy"], "about": f.get("about", []),
                    "heuristic": False, "state": "open", "providers": [X.plabel(a) for a in f.get("about", []) if a in X.providers]})
    wanted = {d["finding"]: d for d in rows(m, "decisions")}
    for f in out:
        if f["id"] in wanted:
            f["state"] = "wanted so"
    out.sort(key=lambda f: (f["state"] != "open", SEVERITIES.index(f["severity"]), f["kind"], f["id"]))
    return out, said_rows


def severity_counts(findings: list[dict]) -> dict:
    c = {s: 0 for s in SEVERITIES}
    for f in findings:
        if f["state"] == "open":
            c[f["severity"]] += 1
    c["wanted_so"] = sum(1 for f in findings if f["state"] == "wanted so")
    return c


def yes_no(v) -> str:
    return "yes" if v is True else "no" if v is False else "unknown"


ROLE_ORDER = {r: i for i, r in enumerate(ROLES)}


def view_data(m: dict, build: str, said: list[dict] | None = None) -> dict:
    """What a build of the page holds. The two reduced builds are written from an allowlist: what is not named
    here does not leave the internal folder."""
    X = Index(m)
    findings, said_rows = findings_of(m, said)
    sev = severity_counts(findings)
    provs = sorted(X.providers.values(), key=lambda p: (PROVIDER_KINDS.index(p["kind"]), p["label"].lower()))
    levels = {lv: sum(1 for p in provs if p["level"] == lv) for lv in LEVELS}
    kinds = []
    for k in PROVIDER_KINDS:
        ps = [p for p in provs if p["kind"] == k]
        if ps:
            kinds.append({"kind": k, "providers": len(ps), "organisations": sum(len(X.by_provider.get(p["id"], [])) for p in ps),
                          "resources": sum(len(X.resources_of(p["id"])) for p in ps)})
    today = date.fromisoformat(X.gen)
    doms = rows(m, "domains")
    left = {d["name"]: (date.fromisoformat(d["expiry"]) - today).days for d in doms if d.get("expiry")}
    renews = {d["name"] for d in doms if d.get("auto_renew") == "on"}
    conns = rows(m, "connectors")
    idents = rows(m, "identities")
    run = m.get("run", {})
    dated = [str(x.get("verified")) for key in ("providers", "organisations", "resources", "domains", "identities", "connectors", "routes", "roles", "machine_access") for x in rows(m, key)]
    D = {"build": build, "perimeter": m["perimeter"] if build != "external" else "", "generated": m["generated"],
         "lang": m.get("lang", "en"), "labels": {k: v for k, v in (m.get("labels") or {}).items() if k in LABEL_KEYS},
         "labelKeys": LABEL_KEYS, "levelNames": LEVELS, "severityNames": SEVERITIES,
         "totals": {"products": len(X.products), "providers": len(provs), "organisations": len(X.orgs),
                    "resources": len(rows(m, "resources")), "domains": len(doms), "connectors": len(conns),
                    "not_read": len(rows(m, "sources_not_read"))},
         "levels": levels, "kinds": kinds, "oldest": min(dated) if dated else ""}
    if build == "external":
        return D

    status: dict = {}
    for p in provs:
        status[status_of(p)] = status.get(status_of(p), 0) + 1
    outside = [x for x in idents if X.own and not X.on(x["address"], X.own)]
    D.update({
        "status": status,
        "finding_counts": sev,
        "domain_counts": {"total": len(doms), "expiring": sum(1 for k, v in left.items() if 0 <= v <= X.days and k not in renews),
                          "expired": sum(1 for v in left.values() if v < 0),
                          "renewing_automatically": len(renews), "automatic_renewal_not_read": sum(1 for d in doms if not d.get("auto_renew")),
                          "no_zone": sum(1 for d in doms if d.get("zone") == "none"), "registered_elsewhere": sum(1 for d in doms if d.get("registrar") == "elsewhere"),
                          "expiry_days": X.days},
        "identity_counts": {"identities": len(idents), "organisations": len(X.orgs),
                            "administrators_read": sum(1 for o in X.orgs.values() if X.admins_read(o)),
                            "administrators_not_read": sum(1 for o in X.orgs.values() if not X.admins_read(o)),
                            "administrators": sum(1 for x in idents if x["role"] in ADMIN_ROLES), "outside_own_domains": len(outside),
                            "single_administrator": sum(1 for f in findings if f["kind"] == "single-administrator")},
        "connector_counts": {"total": len(conns), "signed_in": sum(1 for c in conns if c["state"] == "signed in"),
                             "not_signed_in": sum(1 for c in conns if c["state"] != "signed in"),
                             "could_write": sum(1 for c in conns if c["access"] == "read and write"),
                             "outside_perimeter": sum(1 for c in conns if c["in_perimeter"] == "no"),
                             "writes_made": sum(c.get("writes_made", 0) for c in conns)},
        "read_counts": {k: sum(1 for s in rows(m, "sources_read") if s.get("kind") == k) for k in SOURCE_LEVEL},
        "run": {k: run.get(k, 0) for k in sorted(RUN_KEYS)},
    })
    prods = sorted(X.products.values(), key=lambda p: (PRODUCT_KINDS.index(p["kind"]), p["label"].lower()))
    res_all, routes, machines, roles = rows(m, "resources"), rows(m, "routes"), rows(m, "machine_access"), rows(m, "roles")

    def env_of(r: dict) -> str:
        return r.get("environment") or "not read"

    def opened(kind: str) -> int:
        return sum(1 for f in findings if f["kind"] == kind and f["state"] == "open")

    env_names = [e for e in (*ENVIRONMENTS, "not read") if any(env_of(r) == e for r in res_all)]
    D.update({
        "environment_counts": {**{e.replace(" ", "_"): sum(1 for r in res_all if env_of(r) == e) for e in env_names},
                               "non_production_using_production": opened("environment-crossing")},
        "container_counts": {k.replace(" ", "_"): sum(1 for r in res_all if r["kind"].lower() == k) for k in CONTAINER_KINDS},
        "network_counts": {"routes": len(routes), "non_production_open_to_anyone": opened("open-non-production"),
                           "public": sum(1 for r in res_all if r.get("exposure") == "public"),
                           "protected": sum(1 for r in res_all if r.get("exposure") == "protected"),
                           "private": sum(1 for r in res_all if r.get("exposure") == "private"),
                           "exposure_not_read": sum(1 for r in res_all if not r.get("exposure")),
                           "personal_data_public": opened("public-data")},
        "access_counts": {"organisations": len(X.orgs), "role_list_read": sum(1 for o in X.orgs.values() if o.get("role_list") == "read"),
                          "two_step_enforced": sum(1 for o in X.orgs.values() if o.get("two_step") == "enforced"),
                          "two_step_not_enforced": sum(1 for o in X.orgs.values() if o.get("two_step") == "not enforced"),
                          "two_step_not_read": sum(1 for o in X.orgs.values() if not o.get("two_step")),
                          "roles": len(roles), "people_in_roles": sum(r.get("people", 0) for r in roles),
                          "outsiders_in_roles": sum(r.get("outsiders", 0) for r in roles),
                          "machine_access": len(machines), "can_do_everything": opened("machine-wide"),
                          "across_environments": opened("machine-crossing"), "idle": opened("machine-stale"), "expiring": opened("machine-expiry")},
    })

    def env_cells(inner: bool) -> list:
        out = []
        for pi, pr in enumerate([*prods, None]):
            for ei, e in enumerate(env_names):
                rs = [r for r in res_all if (r.get("product") or None) == (pr["id"] if pr else None) and env_of(r) == e]
                if rs:
                    out.append([pi, ei, [f"{r['kind']}: {r['label']}" for r in rs] if inner else len(rs)])
        return out

    cells = []
    for pi, pr in enumerate([*prods, None]):
        for vi, p in enumerate(provs):
            held = []
            for o in X.by_provider.get(p["id"], []):
                res = [r for r in X.by_org.get(o["id"], []) if (r.get("product") or None) == (pr["id"] if pr else None)]
                if res:
                    held.append((o, res))
            if held:
                cells.append([pi, vi, held])
    # a column for every provider: one with nothing read inside says so in words, it is not left out
    mx_provs = [{"label": p["label"], "kind": p["kind"], "inside": X.inside_state(p["id"]),
                 "unread": sum(1 for o in X.by_provider.get(p["id"], []) if o.get("inside") != "read")} for p in provs]

    if build == "repository":
        D["providers"] = [{"label": p["label"], "kind": p["kind"], "level": p["level"], "status": status_of(p), "verified": p["verified"],
                           "sources": sorted({s["source"] for s in p.get("seen_in", [])}), "organisations": len(X.by_provider.get(p["id"], [])),
                           "resources": len(X.resources_of(p["id"])), "by_kind": kinds_line(X.resources_of(p["id"])),
                           "inside": X.inside_state(p["id"]),
                           "personal_data": yes_no(p.get("personal_data")), "billing": p.get("billing") or "unknown"} for p in provs]
        D["matrix"] = {"products": [pr["label"] for pr in prods] + ["No product"], "providers": mx_provs,
                       "cells": [[pi, vi, len(held), sum(len(res) for _, res in held)] for pi, vi, held in cells]}
        D["not_read"] = [{"source": x["source"] if "@" not in fold(x["source"])[1] else (x.get("kind") or "a source"), "why": x["why"], "would_need": x["would_need"]}
                         for x in rows(m, "sources_not_read")]
        D["environments"] = {"products": [pr["label"] for pr in prods] + ["No product"], "envs": env_names, "cells": env_cells(False)}
        return D

    D["providers"] = [{
        "id": p["id"], "label": p["label"], "kind": p["kind"], "domain": p.get("domain", ""), "level": p["level"], "status": status_of(p),
        "verified": p["verified"], "source": p["source"], "sources": [{"source": s["source"], "ref": s.get("ref", ""), "date": s["date"]} for s in p.get("seen_in", [])],
        "billing": p.get("billing") or "unknown", "personal_data": yes_no(p.get("personal_data")), "separation": p.get("separation", ""),
        "note": p.get("note", ""), "inside": X.inside_state(p["id"]),
        "organisations": [{
            "id": o["id"], "label": o["label"], "kind": o.get("kind", ""), "account_ref": o.get("account_ref", ""), "region": o.get("region", ""),
            "plan": o.get("plan", ""), "billing": o.get("billing", ""), "inside": o["inside"], "level": o["level"], "verified": o["verified"],
            "source": o["source"], "note": o.get("note", ""), "administrators": sum(1 for x in X.ids_by_org.get(o["id"], []) if x["role"] in ADMIN_ROLES),
            "administrators_read": "read" if X.admins_read(o) else "not read",
            "role_list": o.get("role_list") or "not read", "two_step": o.get("two_step") or "not read",
            "identities": len(X.ids_by_org.get(o["id"], [])),
            "resources": [{"id": r["id"], "kind": r["kind"], "label": r["label"], "product": X.prodlabel(r.get("product")), "region": r.get("region", ""),
                           "environment": env_of(r), "exposure": r.get("exposure") or "not read", "created": r.get("created", ""), "level": r["level"], "verified": r["verified"], "source": r["source"], "note": r.get("note", "")}
                          for r in X.by_org.get(o["id"], [])]} for o in X.by_provider.get(p["id"], [])]} for p in provs]
    D["matrix"] = {"products": [pr["label"] for pr in prods] + ["No product"], "providers": mx_provs,
                   "cells": [[pi, vi, [{"organisation": o["label"], "resources": [f"{r['kind']}: {r['label']}" for r in res]} for o, res in held]]
                             for pi, vi, held in cells]}
    D["domains"] = [{"name": d["name"], "product": X.prodlabel(d.get("product")),
                     "registrar": X.plabel(d.get("registrar")) if d.get("registrar") in X.providers else d.get("registrar") or "not read",
                     "registrar_account": X.olabel(d.get("registrar_organisation")),
                     "zone": X.plabel(d.get("zone")) if d.get("zone") in X.providers else d.get("zone") or "not read",
                     "zone_account": X.olabel(d.get("zone_organisation")),
                     "mail": X.plabel(d.get("mail")) if d.get("mail") in X.providers else d.get("mail") or "not read",
                     "expiry": d.get("expiry", ""), "days_left": left.get(d["name"], ""), "auto_renew": d.get("auto_renew") or "not read",
                     "soon": d["name"] in left and left[d["name"]] <= X.days and not (d["name"] in renews and left[d["name"]] >= 0),
                     "reveals": [X.plabel(r) for r in d.get("reveals", [])], "level": d["level"], "verified": d["verified"], "source": d["source"],
                     "note": d.get("note", "")} for d in sorted(doms, key=lambda d: d["name"])]
    # who holds each account, organisation by organisation, in the order of the page: never a list sorted by person
    order = {o["id"]: i for i, (p, o) in enumerate((p, o) for p in provs for o in X.by_provider.get(p["id"], []))}
    D["identities"] = [{"org": x["organisation"], "provider": X.plabel(X.orgs[x["organisation"]]["provider"]), "organisation": X.olabel(x["organisation"]), "address": x["address"],
                        "role": x["role"], "own": ("yes" if X.on(x["address"], X.own) else "no") if X.own else "not stated",
                        "level": x["level"], "verified": x["verified"], "source": x["source"]}
                       for x in sorted(idents, key=lambda x: (order.get(x["organisation"], 0), ROLE_ORDER.get(x["role"], 9)))]
    D["connectors"] = [{"label": c.get("label") or "a connector outside the perimeter", "kind": c.get("kind", ""),
                        "provider": X.plabel(c.get("provider")) or ("outside the perimeter" if c["in_perimeter"] == "no" else "not stated"),
                        "state": c["state"], "signed_in_as": c.get("signed_in_as", ""), "reaches": [X.olabel(o) for o in c.get("organisations", [])],
                        "access": c["access"], "write_needed": c.get("write_needed", ""), "in_perimeter": c["in_perimeter"],
                        "writes_made": c.get("writes_made", 0), "level": c["level"], "verified": c["verified"], "source": c["source"],
                        "note": c.get("note", "")} for c in conns]
    D["findings"] = [{k: f[k] for k in ("id", "kind", "severity", "what", "evidence", "owner", "remedy", "state", "level", "heuristic", "providers")} for f in findings]
    live = {f["id"] for f in findings}
    D["decisions"] = [dict(d, stands="stands" if d["finding"] in live else "no finding today") for d in rows(m, "decisions")]
    D["said"] = [{k: s[k] for k in ("what", "field", "said", "read", "result")} for s in said_rows]
    D["not_read"] = [{"source": x["source"], "kind": x.get("kind", ""), "why": x["why"], "would_need": x["would_need"]} for x in rows(m, "sources_not_read")]
    D["read"] = [{"source": s["source"], "kind": s["kind"], "reached_by": s.get("reached_by", ""), "date": s["date"],
                  "messages": s.get("messages", ""), "bodies_opened": s.get("bodies_opened", "")} for s in rows(m, "sources_read")]
    D["lookups"] = [dict(x) for x in rows(m, "lookups")]

    def at(oid) -> dict:
        return {"provider": X.plabel(X.org_provider(oid)), "organisation": X.olabel(oid)}

    D["environments"] = {"products": [pr["label"] for pr in prods] + ["No product"], "envs": env_names, "cells": env_cells(True)}
    D["links"] = [{"from": X.rname(r["id"]), "from_env": env_of(r), "to": X.rname(u), "to_env": env_of(X.res[u]),
                   "crossing": r.get("environment") in NON_PRODUCTION and X.res[u].get("environment") == "production"}
                  for r in res_all for u in r.get("uses", [])]
    D["containers"] = [{**at(r["organisation"]), "kind": r["kind"], "label": r["label"], "product": X.prodlabel(r.get("product")),
                        "environment": env_of(r), "exposure": r.get("exposure") or "not read", "uses": [X.rname(u) for u in r.get("uses", [])],
                        "level": r["level"], "verified": r["verified"], "source": r["source"]} for r in res_all if r["kind"].lower() in CONTAINER_KINDS]
    D["routes"] = [{"host": x["host"], "resource": X.rname(x["resource"]), "product": X.prodlabel(X.res[x["resource"]].get("product")),
                    "environment": env_of(X.res[x["resource"]]), "protection": x["protection"],
                    "open": X.res[x["resource"]].get("environment") in NON_PRODUCTION and x["protection"] == "none",
                    "level": x["level"], "verified": x["verified"], "source": x["source"], "note": x.get("note", "")}
                   for x in sorted(routes, key=lambda x: x["host"])]
    D["exposed"] = [{**at(r["organisation"]), "resource": X.rname(r["id"]), "environment": env_of(r), "exposure": r["exposure"],
                     "personal_data": yes_no(r.get("personal_data"))} for r in res_all if r.get("exposure")]
    D["roles"] = [{**at(x["organisation"]), "role": x["role"], "grants": x.get("grants", []), "scope": x.get("scope", ""),
                   "people": x.get("people", ""), "outsiders": x.get("outsiders", ""), "machines": x.get("machines", ""),
                   "privileged": bool(set(x.get("grants", [])) & set(PRIVILEGED_GRANTS)),
                   "level": x["level"], "verified": x["verified"], "source": x["source"]}
                  for x in sorted(roles, key=lambda x: order.get(x["organisation"], 0))]
    flags: dict = {}
    for f in findings:
        if f["state"] == "open" and f["kind"] in MACHINE_FLAGS:
            flags.setdefault(f["id"].split(":", 1)[1], []).append(MACHINE_FLAGS[f["kind"]])
    D["machines"] = [{**at(k["organisation"]), "kind": k["kind"], "label": k["label"], "grants": k.get("grants", []),
                      "reaches": [X.rname(u) for u in k.get("reaches", [])] or ["the whole organisation"],
                      "environments": sorted({env_of(r) for r in ([X.res[u] for u in k.get("reaches", [])] or X.by_org.get(k["organisation"], []))}),
                      "kept_in": k.get("kept_in", ""), "created": k.get("created", ""), "last_used": k.get("last_used", ""),
                      "expires": k.get("expires", ""), "attention": flags.get(k["id"], []),
                      "level": k["level"], "verified": k["verified"], "source": k["source"]}
                     for k in sorted(machines, key=lambda k: order.get(k["organisation"], 0))]
    return D


# ---------------------------------------------------------------- tables, diff, said

TABLES = ["providers", "inside", "matrix", "domains", "identities", "connectors", "findings", "not-read", "kinds",
          "environments", "network", "roles", "machines", "systems", "processors", "suppliers", "services"]
INTERNAL_ONLY = {"identities": "who holds each account is in the internal build only", "systems": "the proposed rows name administrators",
                 "inside": "the names of organisations and resources are in the internal build only"}
# The typed columns of the Systems tab of onboarding-ops (its references/register-workbook.md), in its order and its
# words. `to fill` where the map does not know: the owner of that register fills it, and accepts the row or not.
SYSTEMS_COLUMNS = ["System", "What for", "Kind", "Admin", "Backup admin", "Sign-in", "Multi-factor", "Data", "Licence", "Read from",
                   "Last read", "Note"]
SYSTEM_KIND = {"code host": "code", "workspace and mail": "mail and files", "payments": "finance", "AI and automation": "AI tool",
               "registrar": "other", "name service and edge": "other", "hosting and compute": "other", "data stores": "other",
               "content system": "other", "monitoring": "other", "analytics": "other", "design": "other"}
TO_FILL = "to fill"


def counts_table(title: str, c: dict) -> str:
    return "\n".join(md_table([title, "Count"], [[md(k.replace("_", " ")), md(v)] for k, v in c.items()])) + "\n"


def systems_rows(m: dict) -> list[list[str]]:
    """Proposed rows for the Systems tab of onboarding-ops: one per organisation of a provider in use or confirmed
    by the owner, candidates excluded. Twelve cells, in that tab's columns and words."""
    X = Index(m)
    provs = sorted(X.providers.values(), key=lambda p: (PROVIDER_KINDS.index(p["kind"]), p["label"].lower()))
    out = []
    for p in provs:
        if status_of(p) not in ("in use", "confirmed by the owner, not read"):
            continue
        os_ = X.by_provider.get(p["id"], [])
        for o in os_ or [None]:
            ids = X.ids_by_org.get(o["id"], []) if o else []
            adm = list(dict.fromkeys(x["address"] for x in ids if x["role"] in ADMIN_ROLES))
            res = X.by_org.get(o["id"], []) if o else []
            serves = list(dict.fromkeys(X.prodlabel(r.get("product")) for r in res if r.get("product")))
            note = [f"proposed by the stack map of {m['generated']}", f"provider kind: {p['kind']}", f"status: {status_of(p)}",
                    f"personal data: {yes_no(p.get('personal_data'))}"]
            if o and o.get("region"):
                note.append(f"region: {o['region']}")
            if o and not X.admins_read(o):
                note.append("administrators not read in full")
            elif o and len(adm) == 1:
                note.append("one administrator read")
            out.append([
                p["label"] + (f" ({o['label']})" if o and len(os_) > 1 else ""),
                p["kind"] + (" for " + ", ".join(serves) if serves else ""),
                SYSTEM_KIND.get(p["kind"], TO_FILL),
                adm[0] if adm else TO_FILL,
                adm[1] if len(adm) > 1 else TO_FILL,
                TO_FILL,                                    # Sign-in: single sign-on, own sign-in or shared account; the map does not read it
                TO_FILL,                                    # Multi-factor: how each provider is configured is security-audit-ops' to read
                TO_FILL,                                    # Data: the highest tier of data allowed in, a decision of that register
                "free" if p.get("billing") == "no" else TO_FILL,
                "stack map: " + ", ".join(sorted({s["source"] for s in p.get("seen_in", [])})),
                (o or p)["verified"],
                "; ".join(note)])
    return out


def table(m: dict, view: str, build: str) -> str:
    """One view as Markdown. At a reduced tier the same wall as the page: the build is searched, then the text itself."""
    D = view_data(m, build)
    text = table_text(m, D, view, build)
    if build != "internal":
        refuse_leak(build, f"table '{view}'", sorted(set(leak_check(m, D)) | set(leaks_in_output(m, build, text))))
    return text


def table_text(m: dict, D: dict, view: str, build: str) -> str:
    X = Index(m)
    if view == "kinds" or build == "external":
        if view != "kinds":
            sys.exit(f"the {view} view is not part of the external build: it holds kinds of provider and open facts only (--table kinds)")
        return "\n".join(md_table(["Kind of provider", "Providers", "Organisations", "Resources"],
                                  [[md(k["kind"]), str(k["providers"]), str(k["organisations"]), str(k["resources"])] for k in D["kinds"]])) + "\n"
    inner = build == "internal"
    if view in INTERNAL_ONLY and not inner:
        sys.exit(f"--table {view}: {INTERNAL_ONLY[view]}. Add --internal; its output is for the internal dossier, never for a repository")
    if view == "providers":
        if not inner:
            return "\n".join(md_table(["Provider", "Kind", "Level", "Status", "Organisations", "Resources", "Inside", "Shown by", "Verified"],
                                      [[md(p["label"]), md(p["kind"]), p["level"], md(p["status"]), str(p["organisations"]), md(p["by_kind"] or "0"),
                                        p["inside"], md(", ".join(p["sources"])), p["verified"]] for p in D["providers"]])) + "\n"
        return "\n".join(md_table(["Provider", "Kind", "Level", "Status", "Organisations", "Resources", "Inside", "Shown by", "Verified"],
                                  [[md(p["label"]), md(p["kind"]), p["level"], md(p["status"]), md(", ".join(o["label"] for o in p["organisations"]) or "none read"),
                                    str(sum(len(o["resources"]) for o in p["organisations"])), p["inside"],
                                    md(", ".join(sorted({s["source"] for s in p["sources"]}))), p["verified"]] for p in D["providers"]])) + "\n"
    if view == "inside":
        out = [[md(p["label"]), md(o["label"]), md(o["region"]), o["inside"], md(r["kind"]), md(r["label"]), md(r["product"] or "no product"), r["level"]]
               for p in D["providers"] for o in p["organisations"] for r in (o["resources"] or [{"kind": "", "label": "nothing" if o["inside"] == "read" else "not read",
                                                                                               "product": "", "level": o["level"]}])]
        return "\n".join(md_table(["Provider", "Organisation", "Region", "Inside", "Kind", "Resource", "Product", "Level"], out)) + "\n"
    if view == "matrix":
        mx = D["matrix"]
        cell = {(c[0], c[1]): c for c in mx["cells"]}
        cols = range(len(mx["providers"]))
        body = []
        for pi, pr in enumerate(mx["products"]):
            if pr == "No product" and not any((pi, vi) in cell for vi in cols):
                continue
            line = [md(pr)]
            for vi in cols:
                c, state = cell.get((pi, vi)), mx["providers"][vi]["inside"]
                if not c:
                    line.append("" if state == "read" else state)          # in words where nothing, or not all, was read inside
                elif inner:
                    line.append(md("; ".join(f"{h['organisation']}: {', '.join(h['resources'])}" for h in c[2]), 300))
                else:
                    line.append(f"{plural(c[2], 'organisation')}, {plural(c[3], 'resource')}")
            body.append(line)
        return "\n".join(md_table(["Product", *[md(mx["providers"][vi]["label"]) for vi in cols]], body)) + "\n"
    if view == "domains":
        if not inner:
            return counts_table("Domains", D["domain_counts"])
        return "\n".join(md_table(["Domain", "Product", "Registrar", "Zone served by", "Mail handled by", "Expiry", "Days left", "Automatic renewal",
                                   "Records reveal", "Level"],
                                  [[md(d["name"]), md(d["product"]), md(" / ".join(x for x in (d["registrar"], d["registrar_account"]) if x)),
                                    md(" / ".join(x for x in (d["zone"], d["zone_account"]) if x)), md(d["mail"]), d["expiry"], str(d["days_left"]),
                                    d["auto_renew"], md(", ".join(d["reveals"])), d["level"]] for d in D["domains"]])) + "\n"
    if view == "identities":                                # organisation by organisation; one not read says so in words
        out = []
        for p in D["providers"]:
            for o in p["organisations"]:
                held = [x for x in D["identities"] if x["provider"] == p["label"] and x["organisation"] == o["label"]]
                for x in held:
                    out.append([md(p["label"]), md(o["label"]), o["administrators_read"], x["role"], md(x["address"]), x["own"], x["level"], x["verified"]])
                if not held:
                    out.append([md(p["label"]), md(o["label"]), o["administrators_read"], "", "none read" if o["administrators_read"] == "read" else "not read",
                                "", "", ""])
        return "\n".join(md_table(["Provider", "Organisation", "Administrators read", "Role", "Address", "On own domain", "Level", "Verified"], out)) + "\n"
    if view == "connectors":
        if not inner:
            return counts_table("Connectors", D["connector_counts"])
        return "\n".join(md_table(["Connector", "Provider", "Kind", "State", "Signed in as", "Reaches", "Access level", "In the perimeter", "Writes made"],
                                  [[md(c["label"]), md(c["provider"]), md(c["kind"]), c["state"], md(c["signed_in_as"]), md(", ".join(c["reaches"])), c["access"],
                                    c["in_perimeter"], str(c["writes_made"])] for c in D["connectors"]])) + "\n"
    if view == "findings":
        if not inner:
            return counts_table("Findings about structure, open", D["finding_counts"])
        return "\n".join(md_table(["Id", "Severity", "What", "Provider", "Evidence", "Owner to decide", "Proposed remedy", "State"],
                                  [["`" + safe(f["id"], 120).replace("`", "'").replace("|", "/") + "`", f["severity"], md(f["what"], 300),
                                    md(", ".join(f["providers"])), md(f["evidence"]), md(f["owner"]), md(f["remedy"]), f["state"]] for f in D["findings"]])) + "\n"
    if view == "not-read":
        return "\n".join(md_table(["Source", "Why not", "What would make it readable"],
                                  [[md(x["source"]), md(x["why"]), md(x["would_need"])] for x in D["not_read"]])) + "\n"
    if view == "systems":                                   # proposals: the owner of that register accepts each row, or not
        return ("\n".join(md_table(SYSTEMS_COLUMNS, [[md(c) for c in r] for r in systems_rows(m)])) + "\n\n"
                f"Proposed rows for the Systems tab of onboarding-ops: its owner accepts each, or not. `{TO_FILL}` is what the map does not know.\n")
    if view == "processors":                                # for the record of processing of compliance-ops
        out = []
        for p in rows(m, "providers"):
            if p.get("personal_data") is False or status_of(p) == "candidate":
                continue
            regs = sorted({str(x.get("region")) for o in X.by_provider.get(p["id"], []) for x in [o, *X.by_org.get(o["id"], [])] if x.get("region")})
            out.append([md(p["label"]), md(p["kind"]), yes_no(p.get("personal_data")), md(", ".join(regs) or "not read"), p["level"], p["verified"]])
        return "\n".join(md_table(["Provider", "Kind", "Personal data", "Region", "Level", "Verified"], out)) + "\n"
    if view == "suppliers":                                 # a question for contract-ops, never a judgement
        out = [[md(p["label"]), md(p["kind"]), md(p.get("billing") or "unknown"), md(status_of(p)), "to ask contract-ops"]
               for p in sorted(rows(m, "providers"), key=lambda p: p["label"].lower())]
        return "\n".join(md_table(["Supplier", "Kind", "Billed", "Status", "Contract on file"], out)) + "\n"
    if view == "environments":                              # names inside; counts at the repository tier
        ev = D["environments"]
        cell = {(c[0], c[1]): c[2] for c in ev["cells"]}
        cols = range(len(ev["envs"]))
        body = [[md(pr), *[(md(", ".join(cell[(pi, ei)]), 300) if inner else str(cell[(pi, ei)])) if (pi, ei) in cell else "" for ei in cols]]
                for pi, pr in enumerate(ev["products"]) if any((pi, ei) in cell for ei in cols)]
        return "\n".join(md_table(["Product", *ev["envs"]], body)) + "\n"
    if view == "network":
        if not inner:
            return counts_table("Network", D["network_counts"])
        return "\n".join(md_table(["Host", "Resource", "Product", "Environment", "Protection", "Level", "Verified"],
                                  [[md(x["host"]), md(x["resource"]), md(x["product"]), x["environment"], x["protection"], x["level"], x["verified"]]
                                   for x in D["routes"]])) + "\n"
    if view == "roles":
        if not inner:
            return counts_table("Roles and machine access", D["access_counts"])
        return "\n".join(md_table(["Provider", "Organisation", "Role", "Grants", "Scope", "People", "Outsiders", "Machines", "Level"],
                                  [[md(x["provider"]), md(x["organisation"]), md(x["role"]), ", ".join(x["grants"]), md(x["scope"]), str(x["people"]),
                                    str(x["outsiders"]), str(x["machines"]), x["level"]] for x in D["roles"]])) + "\n"
    if view == "machines":
        if not inner:
            return counts_table("Roles and machine access", D["access_counts"])
        return "\n".join(md_table(["Provider", "Organisation", "Kind", "Name", "Grants", "Reaches", "Environments", "Kept in", "Last used", "Expires",
                                   "Attention"],
                                  [[md(x["provider"]), md(x["organisation"]), x["kind"], md(x["label"]), ", ".join(x["grants"]), md(", ".join(x["reaches"]), 300),
                                    ", ".join(x["environments"]), md(x["kept_in"]), x["last_used"] or "not read", x["expires"] or "none read",
                                    ", ".join(x["attention"])] for x in D["machines"]])) + "\n"
    if view == "services":                                  # names only, for the cost register of finance-ops: no price is kept here
        out = []
        for p in sorted(rows(m, "providers"), key=lambda p: p["label"].lower()):
            os_ = X.by_provider.get(p["id"], [])
            plans = sorted({str(o.get("plan")) for o in os_ if o.get("plan")})
            out.append([md(p["label"]), md(p["kind"]), md(p.get("billing") or "unknown"), md(status_of(p)),
                        (md(", ".join(plans)) or "not read") if inner else str(len(os_)), p["level"], p["verified"]])
        return ("\n".join(md_table(["Service", "Kind", "Billed", "Status", "Plan" if inner else "Accounts", "Level", "Last read"], out)) + "\n\n"
                "Names for the cost register of finance-ops: price, renewal date and who pays are kept there, never here.\n")
    sys.exit(f"--table takes one of: {', '.join(TABLES)}")


def said_md(m: dict, said: list[dict], inner: bool = False) -> str:
    """The owner's statements against what was read. The statements name organisations, resources and domains: the
    rows in full only with --internal; without it, what each is about as a kind, and the result."""
    X = Index(m)
    got = compare_said(X, rows(m, "said") + said)
    if not got:
        return "No statement to compare: give them in the model under said, or in a file with --said.\n"
    c = {r: sum(1 for g in got if g["result"] == r) for r in ("agrees", "differs", "not read")}
    if inner:
        out = md_table(["Statement", "About", "Said", "Read", "Result"], [[md(g["what"]), md(g["field"]), md(g["said"]), md(g["read"]), g["result"]] for g in got])
    else:
        out = md_table(["#", "About", "Result"], [[str(i), md(g["topic"]), g["result"]] for i, g in enumerate(got, 1)])
        out += ["", "What was said and what was read are in the internal output (--internal): they name organisations, resources and domains."]
    text = "\n".join(out) + f"\n\nsaid against read: {len(got)} compared, agrees {c['agrees']}, differs {c['differs']}, not read {c['not read']}\n"
    if not inner:
        refuse_leak("repository", "comparison", leaks_in_output(m, "repository", text))
    return text


def diff_md(old: dict, new: dict, inner: bool) -> str:
    """What appeared, what went, what moved between organisations, since an older model. Counts by default; the
    names of providers, organisations, resources, domains, connectors and identities only with --internal."""
    A, B = Index(old), Index(new)
    out = [f"# Stack map: changes from {old.get('generated')} to {new.get('generated')}", ""]
    n = {"appeared": 0, "went": 0, "moved": 0, "changed": 0}

    def block(title, lines, c):
        """`lines` are the rows, with names; `c` counts them by what happened."""
        for k, v in c.items():
            n[k] += v
        if not any(c.values()):
            return
        counts = ", ".join(f"{k} {v}" for k, v in c.items() if v)
        out.extend([f"## {title}", f"- {counts}" + ("" if inner else ": the rows are in the internal output (--internal)"), *(lines if inner else []), ""])

    def sets(a: dict, b: dict):
        return sorted(set(b) - set(a)), sorted(set(a) - set(b)), sorted(set(a) & set(b))

    add, gone, both = sets(A.providers, B.providers)
    lines = [f"- appeared: {md(B.providers[i]['label'])} ({B.providers[i]['kind']}, {B.providers[i]['level']})" for i in add]
    lines += [f"- went: {md(A.providers[i]['label'])} ({A.providers[i]['kind']})" for i in gone]
    changed = 0
    for i in both:
        a, b = A.providers[i], B.providers[i]
        if a["level"] != b["level"]:
            lines.append(f"- changed: {md(b['label'])}, level {a['level']} to {b['level']}" + (" (dropped)" if RANK[b["level"]] < RANK[a["level"]] else ""))
            changed += 1
    block("Providers", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    add, gone, both = sets(A.orgs, B.orgs)
    lines = [f"- appeared: {md(B.orgs[i]['label'])} at {md(B.plabel(B.orgs[i]['provider']))}" for i in add]
    lines += [f"- went: {md(A.orgs[i]['label'])} at {md(A.plabel(A.orgs[i]['provider']))}" for i in gone]
    changed = 0
    for i in both:
        for f in ("inside", "administrators"):
            if (A.orgs[i].get(f) or "not read") != (B.orgs[i].get(f) or "not read"):
                lines.append(f"- changed: {md(B.orgs[i]['label'])}, {f} {A.orgs[i].get(f) or 'not read'} to {B.orgs[i].get(f) or 'not read'}")
                changed += 1
    block("Organisations", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    ra = {r["id"]: r for r in rows(old, "resources")}
    rb = {r["id"]: r for r in rows(new, "resources")}
    add, gone, both = sets(ra, rb)
    lines = []
    moved = changed = 0

    def sig(X: Index, r: dict):
        return (X.orgs[r["organisation"]]["provider"], r["kind"], r["label"].lower())

    gone_by = {sig(A, ra[i]): i for i in gone}
    for i in list(add):                                     # the same thing under a new id, in another organisation: it moved
        j = gone_by.get(sig(B, rb[i]))
        if j is not None and j in gone and ra[j]["organisation"] != rb[i]["organisation"]:
            lines.append(f"- moved: {md(rb[i]['kind'])} {md(rb[i]['label'])}, from {md(A.olabel(ra[j]['organisation']))} to {md(B.olabel(rb[i]['organisation']))}")
            add.remove(i); gone.remove(j); moved += 1
    for i in both:
        a, b = ra[i], rb[i]
        if a["organisation"] != b["organisation"]:
            lines.append(f"- moved: {md(b['kind'])} {md(b['label'])}, from {md(A.olabel(a['organisation']))} to {md(B.olabel(b['organisation']))}")
            moved += 1
        if (a.get("product") or "") != (b.get("product") or ""):
            lines.append(f"- changed: {md(b['kind'])} {md(b['label'])}, product {md(A.prodlabel(a.get('product')) or 'none')} to {md(B.prodlabel(b.get('product')) or 'none')}")
            changed += 1
        if (a.get("environment") or "") != (b.get("environment") or ""):
            lines.append(f"- changed: {md(b['kind'])} {md(b['label'])}, environment {a.get('environment') or 'not read'} to {b.get('environment') or 'not read'}")
            changed += 1
    lines = [f"- appeared: {md(rb[i]['kind'])} {md(rb[i]['label'])} in {md(B.olabel(rb[i]['organisation']))}" for i in add] + \
            [f"- went: {md(ra[i]['kind'])} {md(ra[i]['label'])} from {md(A.olabel(ra[i]['organisation']))}" for i in gone] + lines
    block("Resources", lines, {"appeared": len(add), "went": len(gone), "moved": moved, "changed": changed})

    da = {d["name"]: d for d in rows(old, "domains")}
    db = {d["name"]: d for d in rows(new, "domains")}
    add, gone, both = sets(da, db)
    lines = [f"- appeared: {md(i)}" for i in add] + [f"- went: {md(i)}" for i in gone]
    changed = 0
    for i in both:
        for f in ("registrar", "zone", "mail", "expiry", "auto_renew", "product"):
            if (da[i].get(f) or "") != (db[i].get(f) or ""):
                lines.append(f"- changed: {md(i)}, {f.replace('_', ' ')} {md(da[i].get(f) or 'not read')} to {md(db[i].get(f) or 'not read')}")
                changed += 1
    block("Domains", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    def cname(c: dict) -> str:
        return c.get("label") or f"a connector outside the perimeter ({c.get('kind', 'other')})"

    ca = {c["id"]: c for c in rows(old, "connectors")}
    cb = {c["id"]: c for c in rows(new, "connectors")}
    add, gone, both = sets(ca, cb)
    lines = [f"- appeared: {md(cname(cb[i]))} ({cb[i]['state']}, {cb[i]['access']})" for i in add] + [f"- went: {md(cname(ca[i]))}" for i in gone]
    changed = 0
    for i in both:
        for f in ("state", "access", "in_perimeter"):
            if ca[i].get(f) != cb[i].get(f):
                lines.append(f"- changed: {md(cname(cb[i]))}, {f.replace('_', ' ')} {ca[i].get(f)} to {cb[i].get(f)}")
                changed += 1
    block("Connectors", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    ta = {x["host"]: x for x in rows(old, "routes")}
    tb = {x["host"]: x for x in rows(new, "routes")}
    add, gone, both = sets(ta, tb)
    lines = [f"- appeared: {md(i)} ({tb[i]['protection']})" for i in add] + [f"- went: {md(i)}" for i in gone]
    changed = 0
    for i in both:
        if ta[i].get("protection") != tb[i].get("protection"):
            lines.append(f"- changed: {md(i)}, protection {ta[i].get('protection')} to {tb[i].get('protection')}")
            changed += 1
    block("Routes", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    ka = {k["id"]: k for k in rows(old, "machine_access")}
    kb = {k["id"]: k for k in rows(new, "machine_access")}
    add, gone, both = sets(ka, kb)
    lines = [f"- appeared: {kb[i]['kind']} {md(kb[i]['label'])} at {md(B.olabel(kb[i]['organisation']))} ({', '.join(kb[i].get('grants', []))})" for i in add]
    lines += [f"- went: {ka[i]['kind']} {md(ka[i]['label'])} from {md(A.olabel(ka[i]['organisation']))}" for i in gone]
    changed = 0
    for i in both:
        if sorted(ka[i].get("grants", [])) != sorted(kb[i].get("grants", [])):
            lines.append(f"- changed: {kb[i]['kind']} {md(kb[i]['label'])}, grants {', '.join(ka[i].get('grants', []))} to {', '.join(kb[i].get('grants', []))}")
            changed += 1
    block("Machine access", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    qa = {(x["organisation"], x["role"]): x for x in rows(old, "roles")}
    qb = {(x["organisation"], x["role"]): x for x in rows(new, "roles")}
    add, gone, both = sets(qa, qb)
    lines = [f"- appeared: role {md(r)} at {md(B.olabel(o))}, people {qb[(o, r)].get('people', 0)}" for o, r in add]
    lines += [f"- went: role {md(r)} at {md(A.olabel(o))}" for o, r in gone]
    changed = 0
    for i in both:
        for f in ("people", "outsiders", "machines"):
            if qa[i].get(f, 0) != qb[i].get(f, 0):
                lines.append(f"- changed: role {md(i[1])} at {md(B.olabel(i[0]))}, {f} {qa[i].get(f, 0)} to {qb[i].get(f, 0)}")
                changed += 1
    block("Roles", lines, {"appeared": len(add), "went": len(gone), "changed": changed})

    ia = {(x["organisation"], x["address"], x["role"]) for x in rows(old, "identities")}
    ib = {(x["organisation"], x["address"], x["role"]) for x in rows(new, "identities")}
    lines = [f"- appeared: {md(a)} at {md(B.olabel(o))} ({r})" for o, a, r in sorted(ib - ia)]
    lines += [f"- went: {md(a)} at {md(A.olabel(o))} ({r})" for o, a, r in sorted(ia - ib)]
    block("Identities and administrators", lines, {"appeared": len(ib - ia), "went": len(ia - ib)})

    fa = {f["id"]: f for f in findings_of(old)[0] if f["state"] == "open"}
    fb = {f["id"]: f for f in findings_of(new)[0] if f["state"] == "open"}
    opened, closed, kept = sets(fa, fb)
    moved_sev = [i for i in kept if fa[i]["severity"] != fb[i]["severity"]]
    if opened or closed or moved_sev:
        def by_sev(fs):
            return ", ".join(f"{s} {sum(1 for f in fs if f['severity'] == s)}" for s in SEVERITIES)
        lines = [f"- opened {len(opened)} ({by_sev([fb[i] for i in opened])}), closed {len(closed)} ({by_sev([fa[i] for i in closed])}), "
                 f"changed severity {len(moved_sev)}"]
        if inner:
            lines += [f"- opened: {fb[i]['severity']}, {md(fb[i]['what'], 300)}" for i in opened] + [f"- closed: {fa[i]['severity']}, {md(fa[i]['what'], 300)}" for i in closed]
            lines += [f"- changed: {fa[i]['severity']} to {fb[i]['severity']}, {md(fb[i]['what'], 300)}" for i in moved_sev]
        else:
            lines.append("- the rows are in the internal output (--internal)")
        out.extend(["## Findings about structure", *lines, ""])

    na = {x["source"] for x in rows(old, "sources_not_read")}
    nb = {x["source"] for x in rows(new, "sources_not_read")}
    if na != nb:
        lines = [f"- no longer read: {len(nb - na)}, read now: {len(na - nb)}" + ("" if inner else ": the rows are in the internal output (--internal)")]
        if inner:
            lines += [f"- no longer read: {md(i)}" for i in sorted(nb - na)] + [f"- read now: {md(i)}" for i in sorted(na - nb)]
        out.extend(["## Not read", *lines, ""])
    if len(out) == 2:
        out.append(f"No change since {old.get('generated')}.")
        out.append("")
    out.append(f"stack diff: appeared {n['appeared']}, went {n['went']}, moved {n['moved']}, changed {n['changed']}, "
               f"findings opened {len(opened)}, closed {len(closed)}")
    text = "\n".join(out) + "\n"
    if not inner:
        for side in (old, new):
            refuse_leak("repository", "diff", leaks_in_output(side, "repository", text))
    return text


# ---------------------------------------------------------------- the page

PAGE = r"""<!doctype html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="robots" content="noindex, nofollow">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
/* Tokens. One neutral ramp (graphite; warm and ink for a product that asks), one accent, six family colours that
   mean a kind of thing, two semantic colours. Spacing on a 4px grid. Surfaces never carry a hue. */
:root{--font:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;
--ease:cubic-bezier(0.22,1,0.36,1);--r-tag:6px;--r-ctl:8px;--r-card:12px;--r-panel:16px;
--sb:#0f0f10;--bg:#141415;--card:#19191b;--raised:#232325;--canvas:#0f0f10;--txc:237,237,237;--tx:#ededed;--tx2:#a1a1a6;--tx3:#85858b;
--accent:#c6f24e;--accent-on:#141415;--accent-ink:#c6f24e;
--k-code:#9d8cff;--k-compute:#5aa9ff;--k-data:#4cc38a;--k-ext:#f2b33d;--k-deliv:#35c7b5;--k-net:#f472a8;
--pos:#4cc38a;--neg:#e5484d;--s-high:#f08a3c;--s-medium:#e0b23c;
--sh-s:none;--sh-f:none;--scrim:rgba(0,0,0,.56);--dot-a:.1;
--line:rgba(var(--txc),.08);--line2:rgba(var(--txc),.16);--hover:rgba(var(--txc),.05);--dot:rgba(var(--txc),var(--dot-a));
--sb-on:var(--raised);--k-other:var(--tx3);--s-critical:var(--neg);--s-low:var(--tx3);color-scheme:dark}
html[data-neutral="warm"]{--sb:#12110f;--bg:#161513;--card:#1c1a18;--raised:#262421;--canvas:#12110f;--txc:239,233,222;--tx:#efe9de;--tx2:#aaa398;--tx3:#8a847a}
html[data-neutral="ink"]{--sb:#07080d;--bg:#0b0d14;--card:#11141c;--raised:#1a1e28;--canvas:#07080d;--txc:238,240,245;--tx:#eef0f5;--tx2:#a3a9b8;--tx3:#7a8296}
html[data-theme="light"]{--sb:#fafafa;--bg:#fafafa;--card:#ffffff;--raised:#f4f4f5;--canvas:#f4f4f5;--txc:23,23,23;--tx:#171717;--tx2:#525252;--tx3:#737373;
--accent-on:#171717;--accent-ink:#4d7c0f;
--k-code:#5b47d6;--k-compute:#1d6fd1;--k-data:#15803d;--k-ext:#a16207;--k-deliv:#0f766e;--k-net:#be185d;
--pos:#16a34a;--neg:#dc2626;--s-high:#c2571a;--s-medium:#a16207;
--sh-s:0 1px 2px rgba(0,0,0,.05);--sh-f:0 8px 24px rgba(0,0,0,.06);--scrim:rgba(23,23,23,.28);--dot-a:.16;--sb-on:var(--card);color-scheme:light}
html[data-theme="light"][data-neutral="warm"]{--sb:#f7f4ee;--bg:#f7f4ee;--card:#fdfbf7;--raised:#efe9df;--canvas:#efe9df;--txc:31,27,22;--tx:#1f1b16;--tx2:#5e554a;--tx3:#7b7266}
html[data-theme="light"][data-neutral="ink"]{--sb:#f5f7fa;--bg:#f5f7fa;--card:#ffffff;--raised:#eceff4;--canvas:#eceff4;--txc:17,24,39;--tx:#111827;--tx2:#4b5565;--tx3:#6b7487}

*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font:400 14px/20px var(--font);color:var(--tx);background:var(--bg);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
h1,h2,h3,p,ul,ol,dl,dd,dt{margin:0}
ul,ol{padding:0;list-style:none}
button,input{font:inherit;color:inherit}
button{cursor:pointer}
a{color:inherit}
[hidden]{display:none!important}
:focus:not(:focus-visible){outline:none}
:focus-visible{outline:2px solid var(--accent-ink);outline-offset:2px}
.i{flex:none;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.m{font:400 12px/16px var(--mono);color:var(--tx3)}
kbd{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;padding:0 4px;border:1px solid var(--line2);border-bottom-width:2px;border-radius:4px;background:var(--raised);font:400 12px/1 var(--mono);color:var(--tx2)}

/* the evidence stroke: four levels, four line styles. Beside every mention of a level, and on nothing else */
.ss{flex:none;width:20px;height:8px;overflow:visible}
.ss line{stroke:currentColor;stroke-width:1.25}
.ss.observed line{stroke-width:3}
.ss.planned line{stroke-dasharray:4 3}
.ss.unknown line{stroke-width:1.75;stroke-dasharray:.1 3.6;stroke-linecap:round}
.lv{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.lv .ss{color:var(--tx2)}

/* shell */
.app{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.sb{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;padding:16px 8px 8px;background:var(--sb);border-right:1px solid var(--line);overflow-y:auto;z-index:30}
.brand{display:flex;align-items:center;min-height:24px;padding:0 8px}
.brand b{font-size:16px;line-height:24px;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sb-meta{padding:4px 8px 0;font:400 12px/16px var(--mono);color:var(--tx3)}
.nav{flex:1;min-height:0}
.grp{margin-top:24px}
.grp-l{padding:0 8px;margin-bottom:8px;font-size:12px;line-height:16px;color:var(--tx3)}
.nv{position:relative;display:flex;align-items:center;gap:8px;width:100%;height:32px;margin-top:2px;padding:0 8px;border:1px solid transparent;border-radius:var(--r-ctl);background:none;color:var(--tx2);font-size:13px;line-height:20px;text-align:left;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease),opacity 140ms var(--ease)}
.nv .i{color:var(--tx3);transition:color 140ms var(--ease)}
.nv .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.nv .ct{font:400 12px/16px var(--mono);color:var(--tx3)}
.nv.zero{opacity:.5}
.nv:hover{background:var(--hover);color:var(--tx);opacity:1}
.nv[aria-current="page"]{background:var(--sb-on);border-color:var(--line);color:var(--tx);opacity:1;box-shadow:var(--sh-s)}
.nv[aria-current="page"] .i{color:var(--tx)}
.nv[aria-current="page"]::before{content:"";position:absolute;left:-1px;top:8px;bottom:8px;width:2px;border-radius:1px;background:var(--accent-ink)}
.sb-foot{display:flex;flex-direction:column;gap:8px;margin-top:16px}
.hint{display:flex;align-items:center;gap:8px;width:100%;height:32px;padding:0 8px;border:1px solid var(--line);border-radius:var(--r-ctl);background:none;color:var(--tx3);font-size:13px;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease)}
.hint span{flex:1;text-align:left}
.hint:hover{background:var(--hover);color:var(--tx);border-color:var(--line2)}
.seg{display:flex;gap:2px;padding:2px;border:1px solid var(--line);border-radius:var(--r-ctl)}
.seg button{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:26px;padding:0 4px;border:0;border-radius:6px;background:none;color:var(--tx3);font-size:12px;line-height:16px;
 transition:background-color 140ms var(--ease),color 140ms var(--ease)}
.seg button:hover{color:var(--tx)}
.seg button[aria-pressed="true"]{background:var(--raised);color:var(--tx)}
.mw{min-width:0;display:flex;flex-direction:column}
main{flex:1;width:100%;max-width:1480px;margin:0 auto;padding:32px 32px 48px}
.foot{width:100%;max-width:1480px;margin:0 auto;padding:0 32px 32px;color:var(--tx3);font-size:12px;line-height:16px}
.ns{padding:32px;color:var(--tx2)}
section[data-v]{display:none}
section[data-v].on{display:block}

/* type and blocks */
.vh{margin-bottom:24px}
h1{font-size:28px;line-height:32px;font-weight:500;overflow-wrap:anywhere}
.vh .sub{margin-top:8px;max-width:96ch;color:var(--tx2)}
h2{font-size:16px;line-height:24px;font-weight:500}
h3{font-size:14px;line-height:20px;font-weight:500}
.blk{margin-top:32px}
.blk > h2{margin-bottom:12px}
.sub{color:var(--tx2);font-size:13px;line-height:20px}
.strip{display:flex;flex-wrap:wrap;gap:8px 24px;margin-top:16px;font-size:13px;line-height:20px;color:var(--tx2)}
.strip .lv b{font:500 13px/20px var(--mono);color:var(--tx)}
.strip .nr{color:var(--tx3)}
.card{min-width:0;padding:20px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
.ch{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 16px;margin-bottom:16px}
.src{margin-top:12px;font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.row{display:grid;gap:16px;margin-top:16px}
.r21{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}
.r3{grid-template-columns:repeat(3,minmax(0,1fr))}
.r2{grid-template-columns:repeat(2,minmax(0,1fr))}
.r1{grid-template-columns:minmax(0,1fr)}
.r3 > .sp2{grid-column:span 2}
.r3 > .sp3{grid-column:1 / -1}
.empty{max-width:88ch;padding:20px;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);color:var(--tx2)}
.calm{display:flex;align-items:center;color:var(--tx3);font-size:13px;line-height:20px}
.tag{display:inline-flex;align-items:center;height:20px;padding:0 8px;border:1px solid var(--line2);border-radius:var(--r-tag);font-size:12px;line-height:16px;color:var(--tx2);white-space:nowrap}
.tag.late{color:var(--neg)}
.tag.cur{border-color:transparent;background:var(--accent);color:var(--accent-on)}

/* stat cards: a label, a figure, what it compares to */
.stats{display:grid;grid-template-columns:repeat(var(--cols,4),minmax(0,1fr));gap:12px}
.stat{display:flex;flex-direction:column;min-height:112px;padding:16px 20px}
.stat.w2{grid-column:span 2}
.stat .l{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:13px;line-height:20px;color:var(--tx2)}
.stat .l span::first-letter,.kv dt::first-letter{text-transform:uppercase}
.stat .l span{display:inline-block}
.stat .n{margin-top:8px;font:500 28px/32px var(--mono);overflow-wrap:anywhere}
.stat .n.s{font-size:16px;line-height:24px;padding:4px 0}
.stat .n.key{color:var(--accent-ink)}
.stat .n.neg{color:var(--neg)}
.stat .d{margin-top:auto;padding-top:8px;font:400 12px/16px var(--mono);color:var(--tx3)}
.nw{white-space:nowrap}
/* controls */
.tools{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:12px}
.tools .sub{margin-left:4px}
.field{position:relative;display:inline-flex}
.field .i{position:absolute;left:8px;top:8px;color:var(--tx3);pointer-events:none}
.in{width:280px;max-width:100%;height:32px;padding:0 12px 0 32px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);font-size:13px;line-height:20px;
 transition:border-color 140ms var(--ease),background-color 140ms var(--ease)}
.in::placeholder{color:var(--tx3);opacity:1}
.in:hover{border-color:var(--line2)}
.in::-webkit-search-cancel-button{-webkit-appearance:none}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:32px;padding:0 12px;border:1px solid var(--line);border-radius:var(--r-ctl);background:var(--card);color:var(--tx2);font-size:13px;line-height:20px;white-space:nowrap;
 transition:background-color 140ms var(--ease),color 140ms var(--ease),border-color 140ms var(--ease),transform 120ms var(--ease)}
.btn:hover{background:var(--raised);color:var(--tx)}
.btn:active{transform:scale(.98)}
.btn[aria-pressed="true"]{background:var(--raised);border-color:var(--line2);color:var(--tx);box-shadow:inset 0 -2px 0 var(--accent-ink)}
.tb{padding:0;border:0;border-radius:4px;background:none;font-weight:500;text-align:left;text-decoration:underline;text-decoration-color:transparent;text-underline-offset:3px;transition:text-decoration-color 140ms var(--ease)}
.tb:hover{text-decoration-color:var(--tx3)}
a.xl{display:inline-flex;align-items:center;gap:4px;padding-bottom:1px;border-bottom:1px solid var(--line2);font-size:12px;line-height:16px;color:var(--tx2);text-decoration:none;overflow-wrap:anywhere;
 transition:color 140ms var(--ease),border-color 140ms var(--ease)}
a.xl:hover{color:var(--tx);border-color:var(--tx3)}
a.xl .i{color:var(--tx3)}
.xls{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:12px}

.rk .r{display:flex;align-items:baseline;gap:12px;font-size:13px;line-height:20px}
.rk .l{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--tx2)}
.rk .v{font:400 12px/20px var(--mono);color:var(--tx);white-space:nowrap}
.rk .b{height:2px;margin-top:4px;border-radius:1px;background:var(--line)}
.rk .b i{display:block;height:100%;border-radius:1px;background:var(--tx3);transform-origin:left center}
.rk.t-code .b i{background:var(--k-code)}
.rk.t-ext .b i{background:var(--k-ext)}
.rk.t-data .b i{background:var(--k-data)}
.rk.t-deliv .b i{background:var(--k-deliv)}
.rk.t-hot .b i{background:var(--s-high)}
.rk .one i{background:var(--neg)}
.rk .one .v{color:var(--neg)}
.rk .critical i{background:var(--s-critical)}
.rk .high i{background:var(--s-high)}
.rk .medium i{background:var(--s-medium)}
.rk .low i{background:var(--s-low)}
.att{padding:4px 0}
.att li + li{border-top:1px solid var(--line)}
.att .a{display:flex;align-items:center;gap:12px;width:100%;min-height:44px;padding:8px 20px;border:0;background:none;text-align:left;font-size:13px;line-height:20px;color:var(--tx);transition:background-color 140ms var(--ease)}
.att button.a:hover{background:var(--hover)}
.att .a > .i{color:var(--tx3)}
.att .w{flex:1;min-width:0;overflow-wrap:anywhere}
.att .w small{display:block;font-size:12px;line-height:16px;color:var(--tx3)}
.att .m{white-space:nowrap}
.att .go{color:var(--tx3)}
.att .sev{flex:none;width:80px}
.att .pv{flex:none;max-width:40%}

/* evidence block */
.ev{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:32px;align-items:start}
.evbar{display:flex;gap:2px;height:12px}
.evbar i{display:block;min-width:4px;border-radius:2px}
.evbar .observed{background:var(--tx)}
.evbar .declared{background:var(--tx3)}
.evbar .planned{border:1px dashed var(--tx3)}
.evbar .unknown{border:1px dotted var(--tx3)}
.evk{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-top:16px}
.evk b{display:block;font:500 20px/24px var(--mono)}
.evk .lv{margin-top:4px;font-size:13px;color:var(--tx2)}
.evk .m{display:block;margin-top:4px}
.kv{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 24px}
.kv dt{font-size:12px;line-height:16px;color:var(--tx3)}
.kv dd{margin-top:4px;font:400 14px/20px var(--mono);overflow-wrap:anywhere}
.ev-n{margin-top:16px;padding-top:16px;border-top:1px solid var(--line);font-size:13px;line-height:20px;color:var(--tx2)}

/* tables: header, hover, selection and focus each read apart */
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
table{width:100%;min-width:min(1120px,calc(var(--tc,6) * 104px));border-collapse:collapse;font-size:13px;line-height:20px}
th,td{padding:8px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th:first-child,td:first-child{padding-left:20px}
th:last-child,td:last-child{padding-right:20px}
tbody tr:last-child td{border-bottom:0}
th{font-size:12px;font-weight:400;color:var(--tx3);white-space:nowrap}
th[aria-sort]{cursor:pointer;user-select:none;transition:color 140ms var(--ease)}
th[aria-sort]:hover,th[aria-sort="ascending"],th[aria-sort="descending"]{color:var(--tx)}
th[aria-sort]::after{content:"";display:inline-block;width:0;height:0;margin-left:4px;border:4px solid transparent;vertical-align:middle}
th[aria-sort="ascending"]::after{border-bottom-color:currentColor;transform:translateY(-2px)}
th[aria-sort="descending"]::after{border-top-color:currentColor;transform:translateY(2px)}
tbody tr{transition:background-color 120ms var(--ease)}
tbody tr:hover{background:var(--hover)}
tr.pk{cursor:pointer}
tr.sel,tr.sel:hover{background:var(--raised);box-shadow:inset 2px 0 0 var(--accent-ink)}
tr:focus-visible{outline-offset:-2px}
td.src{font:400 12px/20px var(--mono);color:var(--tx2);overflow-wrap:break-word}
td.nw,td a.xl{white-space:nowrap}
td.wd{min-width:208px}
td.wd2{min-width:176px}
td.el{max-width:240px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
td.num{font-family:var(--mono);white-space:nowrap}
.count{margin-bottom:8px}
.sev{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.sev::before{content:"";width:8px;height:8px;border-radius:2px;background:var(--s-low)}
.sev.critical::before{background:var(--s-critical)}
.sev.high::before{background:var(--s-high)}
.sev.medium::before{background:var(--s-medium)}
.pb{min-width:88px;height:4px;margin-top:8px;border-radius:2px;background:rgba(var(--txc),.1);overflow:hidden}
.pb i{display:block;height:100%;border-radius:2px;background:var(--accent);transform-origin:left center}
html[data-theme="light"] .pb i{background:var(--accent-ink)}
details.figs{border:1px solid var(--line);border-radius:var(--r-card);background:var(--card);box-shadow:var(--sh-s)}
details.figs summary{display:flex;align-items:center;gap:8px;padding:12px 20px;font-weight:500;cursor:pointer;list-style:none;border-radius:var(--r-card)}
details.figs summary::-webkit-details-marker{display:none}
details.figs summary .i{color:var(--tx3);transition:transform 160ms var(--ease)}
details.figs[open] summary .i{transform:rotate(90deg)}
details.figs .fn{padding:0 20px 12px}
details.figs .tw{border:0;border-top:1px solid var(--line);border-radius:0 0 var(--r-card) var(--r-card);box-shadow:none}

/* motion: one curve, one entrance per view, bars that grow. Nothing loops */
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:translateY(-8px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:none}}
section.enter > :nth-child(-n+6){animation:rise 360ms var(--ease) both}
section.enter > :nth-child(2){animation-delay:40ms}
section.enter > :nth-child(3){animation-delay:80ms}
section.enter > :nth-child(4){animation-delay:120ms}
section.enter > :nth-child(5){animation-delay:160ms}
section.enter > :nth-child(6){animation-delay:200ms}
section.enter .rk .b i,section.enter .pb i{animation:grow 480ms var(--ease) 120ms both}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
/* the stack map's own: five levels, a tree per provider, the matrix, the build banner */
.ss.notified line{stroke-dasharray:4 3}
.ss.said line{stroke-dasharray:7 2 1.5 2}
.evbar .notified{border:1px dashed var(--tx3)}
.evbar .said{background:rgba(var(--txc),.22)}
.evk{grid-template-columns:repeat(5,minmax(0,1fr))}
.banner{margin-top:12px;padding:8px 12px;border:1px solid var(--line2);border-radius:var(--r-ctl);font-size:13px;line-height:20px;color:var(--tx2);max-width:96ch}
.banner.internal{border-color:var(--s-high);color:var(--tx)}
.kindh{display:flex;align-items:baseline;gap:12px;margin:32px 0 12px}
.kindh h2::first-letter{text-transform:uppercase}
.kindh:first-child{margin-top:0}
.prov{margin-top:8px;padding:0}
.prov > summary{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:12px 20px;cursor:pointer;list-style:none;border-radius:var(--r-card)}
.prov > summary::-webkit-details-marker{display:none}
.prov > summary .i{color:var(--tx3);transition:transform 160ms var(--ease)}
.prov[open] > summary .i{transform:rotate(90deg)}
.prov > summary b{font-weight:500;font-size:14px;line-height:20px}
.prov > summary .sp{flex:1}
.prov .in2{padding:0 20px 16px 44px}
.prov .meta{display:flex;flex-wrap:wrap;gap:4px 16px;font:400 12px/16px var(--mono);color:var(--tx3);overflow-wrap:anywhere}
.tree,.tree ul{margin:0;padding:0;list-style:none}
.tree{margin-top:12px}
.tree ul{margin-left:8px;padding-left:16px;border-left:1px solid var(--line2)}
.tree li{position:relative;padding:4px 0;font-size:13px;line-height:20px}
.tree ul > li::before{content:"";position:absolute;left:-16px;top:14px;width:12px;height:1px;background:var(--line2)}
.tree .o{display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px}
.tree .o b{font-weight:500}
.tree .r{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;color:var(--tx2)}
.tree .r .k{font:400 12px/16px var(--mono);color:var(--tx3)}
.tree .r .nm{color:var(--tx)}
.tree .none{padding:0;border:0;color:var(--tx3)}
.mx td,.mx th{min-width:120px}
.mx td.mxh{min-width:168px;font-weight:500}
.mx .cell b{display:block;font-weight:500}
.mx .cell span{display:block;color:var(--tx2);font-size:12px;line-height:16px;overflow-wrap:anywhere}
.mx th small{display:block;color:var(--tx3);font-size:11px;line-height:16px}
.tag.st-use{color:var(--tx)}
.tag.warn{color:var(--s-high);border-color:var(--s-high)}
.chips{display:flex;flex-wrap:wrap;gap:4px}
td .chips .tag{height:18px;padding:0 6px;font-size:11px}
.stats{--cols:4}
.cnt{margin:0 0 8px;font:400 12px/16px var(--mono);color:var(--tx3)}
tr.hid{display:none}
td.src{min-width:176px}
/* words where something was not read, the id of a finding first and narrow, what a finding says with its evidence beneath */
.nr{color:var(--tx3);font-style:normal}
th small.nr{display:block;font-size:11px;line-height:16px}
td.idc{min-width:120px;max-width:184px;font:400 12px/16px var(--mono);color:var(--tx2);overflow-wrap:anywhere}
td.wh{min-width:224px}
td.wh small{display:block;margin-top:4px;font-size:12px;line-height:16px;color:var(--tx3)}
td.wh .lv{margin-top:4px;font-size:12px;color:var(--tx3)}
td.wh2{min-width:128px}
td.wh2 .tag{white-space:nowrap}
td.wh2 small{display:block;margin-top:4px;font-size:12px;line-height:16px;color:var(--tx3)}
td small.k2{display:block;font-size:12px;line-height:16px;color:var(--tx3)}
.fit table{min-width:0}
.lead-n{font-size:14px;line-height:20px}
@media (max-width:900px){.prov .in2{padding-left:20px}.evk{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:1240px){.stats.many{--cols:4!important}.stats.n5,.stats.n6{--cols:3!important}.stats.n5 > :first-child{grid-column:span 2}.r3{grid-template-columns:repeat(2,minmax(0,1fr))}.since{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.since > :last-child{grid-column:1/-1}}
@media (max-width:1180px){.lead{grid-template-columns:minmax(0,1fr)}.lead > .hist,.lead > .latest,.lead > .evid{grid-column:1;grid-row:auto}}
@media (max-width:1040px){.stats.many,.stats.n4{--cols:2!important}.stats.odd > :first-child{grid-column:span 2}.ev{grid-template-columns:minmax(0,1fr)}}
@media (max-width:900px){
 .app{display:block}
 .sb{position:sticky;height:auto;flex-direction:row;flex-wrap:wrap;align-items:center;gap:0 8px;padding:8px 16px 0;border-right:0;border-bottom:1px solid var(--line);overflow:visible}
 .sb-head{flex:1;min-width:0}
 .brand{padding:0}
 .sb-meta{display:none}
 .sb-foot{flex-direction:row;margin:0}
 .hint{width:32px;padding:0;justify-content:center}
 .hint span,.hint kbd{display:none}
 .seg button{flex:none;width:28px}
 .seg button span{display:none}
 .nav{order:3;flex:0 0 calc(100% + 32px);display:flex;gap:4px;margin:8px -16px 0;padding:0 16px 8px;overflow-x:auto;scrollbar-width:none}
 .nav::-webkit-scrollbar{display:none}
 .grp{display:contents}
 .grp-l{display:none}
 .nv{flex:none;width:auto;margin:0}
 .nv .nm{overflow:visible}
 .nv[aria-current="page"]::before{left:8px;right:8px;top:auto;bottom:-1px;width:auto;height:2px}
 main{padding:24px 16px 40px}
 .foot{padding:0 16px 24px}
 h1{font-size:24px;line-height:28px}
 .stats,.stats.many,.stats.n5,.stats.n6{--cols:2!important}
 .stat{min-height:104px;padding:16px}
 .stat .l{flex-wrap:wrap;gap:0 8px}
 .stat .n{font-size:24px;line-height:28px}
 .r21,.r2,.r3,.cols3,.since,.lead{grid-template-columns:minmax(0,1fr)}
 .r3 > .sp2,.r3 > .sp3{grid-column:auto}
 .drawer{width:100vw;border-left:0}
 .lead > .hist,.lead > .latest,.lead > .evid{grid-column:1;grid-row:auto}
 .since{gap:20px}
 .evk{grid-template-columns:repeat(2,minmax(0,1fr))}
 .rel{grid-template-columns:minmax(0,1fr)}
 .rel .when{display:flex;align-items:baseline;gap:12px;margin-bottom:8px}
 .rel .when span{margin-top:0}
 .in{width:100%}
 table{min-width:calc(var(--tc,6) * 128px)}
 .fit table{min-width:calc(var(--tc,6) * 112px)}
 td.wh{min-width:208px}
 .att .a{flex-wrap:wrap;gap:4px 12px;padding:12px 16px}
 .att .w{flex:1 1 calc(100% - 100px)}
 .att .pv{flex:1 1 100%;max-width:100%}
 .dk{display:none}
 .tools .field{flex:1 1 100%}
 .cols3 > div + div{margin-top:8px}
 .pal{top:8vh}
}
@media (max-width:592px){.pal{left:16px;margin-left:0}}

/* on paper: light, one column, one view per page, no control */
@media print{
 html,html[data-theme],html[data-neutral]{--sb:#fff!important;--bg:#fff!important;--card:#fff!important;--raised:#f4f4f5!important;--canvas:#fff!important;--txc:23,23,23!important;--tx:#171717!important;--tx2:#525252!important;--tx3:#737373!important;--sh-s:none!important;--sh-f:none!important;color-scheme:light}
 html[data-theme="dark"]{--accent-on:#171717;--accent-ink:#4d7c0f;--k-code:#5b47d6;--k-compute:#1d6fd1;--k-data:#15803d;--k-ext:#a16207;--k-deliv:#0f766e;--k-net:#be185d;--pos:#16a34a;--neg:#dc2626;--s-high:#c2571a;--s-medium:#a16207}
 .sb,.drawer,.pal,.scrim,.tip,.tools,.mapctl,.np{display:none!important}
 .app{display:block}
 main{max-width:none;padding:0}
 .foot{max-width:none;padding:16px 0 0}
 section[data-v]{display:block!important;break-before:page;page-break-before:always}
 section[data-v]:first-child{break-before:auto;page-break-before:auto}
 section.enter > *,section.enter .rk .b i,section.enter .pb i{animation:none!important}
 .row,.r21,.r2,.r3,.cols3,.ev,.since,.lead{display:block}
 .row > * + *,.cols3 > * + *,.ev > * + *,.since > * + *,.lead > * + *{margin-top:16px}
 .card,.rel,.ucard,.stat{break-inside:avoid}
 .stat.pk.sel{background:var(--card);box-shadow:none}
 .stats,.stats.many{--cols:4!important}
 .mapbox{overflow:visible;background-image:none}
 .mapbox > svg{height:auto!important;max-height:230mm}
 .vp{transition:none}
 .tw{overflow:visible}
 table{min-width:0!important;font-size:11px;line-height:16px}
 th,td{padding:4px 6px;overflow-wrap:anywhere}
 th:first-child,td:first-child{padding-left:8px}
 th:last-child,td:last-child{padding-right:8px}
 th,td.nw,td a.xl,.lv{white-space:normal}
 td.wd,td.wd2{min-width:0}
 td.src{font-size:11px;line-height:16px}
 td.el{max-width:none;white-space:normal}
 h2,h3,.ch{break-after:avoid}
 tr{break-inside:avoid}
}
@media print{.prov > summary .i{display:none}.prov .in2{padding-left:20px}tr.hid{display:table-row}.cnt{display:none}td.src{min-width:0}}
</style>
</head>
<body>
<div class="app">
<aside class="sb" id="sb">
  <div class="sb-head"><div class="brand"><b id="pname"></b></div><div class="sb-meta" id="pmeta"></div></div>
  <nav class="nav" id="tabs" aria-label="Views"></nav>
  <div class="sb-foot" id="sbfoot"></div>
</aside>
<div class="mw">
  <main id="main"></main>
  <noscript><p class="ns">This page draws the stack model with a script. Open it in a browser with scripts enabled.</p></noscript>
  <footer class="foot" id="foot"></footer>
</div>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
"use strict";
var D = JSON.parse(document.getElementById("data").textContent);
var NS = "http://www.w3.org/2000/svg";
function arr(x){ return Array.isArray(x) ? x : []; }
function own(o, k){ return o !== null && typeof o === "object" && Object.prototype.hasOwnProperty.call(o, k); }
function obj(x){ return x !== null && typeof x === "object" && !Array.isArray(x) ? x : {}; }
var LEVELS = ["observed","declared","notified","said","unknown"], SEV = ["critical","high","medium","low"];
var LAB = obj(D.labels), LK = Object.create(null);
arr(D.labelKeys).forEach(function(k){ LK[k] = 1; });
/* only the page's fixed words are translated; the banner of a build never is */
function T(s){ return LK[s] === 1 && own(LAB, s) && typeof LAB[s] === "string" ? LAB[s] : s; }
function el(tag, attrs, text){
  var e = document.createElement(tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  if (text !== undefined && text !== null) e.textContent = String(text);
  return e;
}
function sv(tag, attrs){
  var e = document.createElementNS(NS, tag), k;
  for (k in (attrs||{})) e.setAttribute(k, attrs[k]);
  return e;
}
/* children under a parent: a node as it is, anything else as text, nothing for an empty value */
function put(parent){
  for (var i = 1; i < arguments.length; i++){
    var c = arguments[i];
    if (c === null || c === undefined || c === "" || c === false) continue;
    parent.appendChild(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return parent;
}
function num(v){ return typeof v === "number" && isFinite(v) ? v : 0; }
function str(v){ return v === undefined || v === null ? "" : String(v); }
var IC = {
 overview:"M2.5 2.5H7v6H2.5zM9 2.5h4.5V6H9zM9 8.5h4.5v5H9zM2.5 11H7v2.5H2.5z",
 providers:"M4.6 12.5a3 3 0 0 1-.5-5.96 4.2 4.2 0 0 1 8.1.96 2.6 2.6 0 0 1-.4 5z",
 inside:"M2 4.5a1 1 0 0 1 1-1h3l1.5 1.5H13a1 1 0 0 1 1 1V12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1z",
 matrix:"M2.5 3h11v10h-11zM2.5 6.5h11M6.5 6.5V13",
 domains:"M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zM2 8h12M8 2c1.7 1.6 2.5 3.6 2.5 6s-.8 4.4-2.5 6c-1.7-1.6-2.5-3.6-2.5-6S6.3 3.6 8 2z",
 identities:"M10.5 8.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM8.4 7.6l-5.9 5.9M4.5 11.5L6 13M6.5 9.5L8 11",
 connectors:"M6 2v3.5M10 2v3.5M4 5.5h8V8a4 4 0 0 1-8 0zM8 12v2",
 findings:"M8 1.8l5 2v3.9c0 3-2 5.4-5 6.5-3-1.1-5-3.5-5-6.5V3.8z",
 notread:"M3 6h10M3 10h10M10.5 3l-5 10",
 environments:"M8 2l6 3-6 3-6-3zM2 8l6 3 6-3M2 11l6 3 6-3",
 network:"M6.5 1.5h3v2.5h-3zM8 4v2.5M3.5 9.5v-3h9v3M2 9.5h3v3H2zM11 9.5h3v3h-3z",
 access:"M5.5 10.5a3 3 0 1 1 2.8-4H14V9h-2v2h-2V9H8.3a3 3 0 0 1-2.8 1.5z",
 kinds:"M2.5 4h6M5.5 8h8M3.5 12h5",
 search:"M7 2.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9zM10.3 10.3l3.2 3.2",
 sun:"M8 5.2a2.8 2.8 0 1 0 0 5.6 2.8 2.8 0 0 0 0-5.6zM8 1.5V3M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M3.4 12.6l1.1-1.1M11.5 4.5l1.1-1.1",
 moon:"M13.2 9.6A5.6 5.6 0 0 1 6.4 2.8a5.6 5.6 0 1 0 6.8 6.8z",
 auto:"M8 2a6 6 0 1 0 0 12A6 6 0 0 0 8 2zM8 2v12M8 5.5h5.4M8 8h6M8 10.5h5.4",
 chevron:"M6 3.5L10.5 8 6 12.5",
 dot:"M8 5a3 3 0 1 0 0 6 3 3 0 0 0 0-6z"};
function icon(k, cls){
  var s = sv("svg", {viewBox:"0 0 16 16", width:"16", height:"16", "class":"i" + (cls ? " " + cls : ""), "aria-hidden":"true", focusable:"false"});
  s.appendChild(sv("path", {d:own(IC, k) ? IC[k] : IC.dot})); return s;
}
/* the evidence stroke: a level is a line style, shown beside the word wherever a level is named */
function stroke(level){
  var s = sv("svg", {viewBox:"0 0 20 8", width:"20", height:"8", "class":"ss " + (LEVELS.indexOf(level) >= 0 ? level : "unknown"), "aria-hidden":"true", focusable:"false"});
  s.appendChild(sv("line", {x1:"1", y1:"4", x2:"19", y2:"4"})); return s;
}
function lvTag(level, n){
  var s = el("span", {"class":"lv"});
  if (LEVELS.indexOf(level) >= 0) s.appendChild(stroke(level));
  if (n !== undefined) s.appendChild(el("b", null, n));
  return put(s, str(level));
}
function sevTag(s){ var v = SEV.indexOf(String(s)) >= 0 ? String(s) : "low"; return el("span", {"class":"sev " + v}, str(s)); }
function tag(text, cls){ return el("span", {"class":"tag" + (cls ? " " + cls : "")}, text); }
function chips(list){ var c = el("span", {"class":"chips"}); arr(list).forEach(function(x){ c.appendChild(tag(str(x))); }); return c; }

/* theme: light, dark or the system's, kept for this visit in a variable and nowhere else */
var root = document.documentElement, mode = "auto", printing = false, themeButtons = [];
var darkQuery = typeof window.matchMedia === "function" ? window.matchMedia("(prefers-color-scheme: dark)") : null;
function applyTheme(){
  var t = printing ? "light" : mode === "auto" ? (darkQuery && !darkQuery.matches ? "light" : "dark") : mode;
  root.setAttribute("data-theme", t);
  themeButtons.forEach(function(b){ b[0].setAttribute("aria-pressed", b[1] === mode ? "true" : "false"); });
}
if (darkQuery){
  var again = function(){ if (mode === "auto") applyTheme(); };
  if (typeof darkQuery.addEventListener === "function") darkQuery.addEventListener("change", again);
  else if (typeof darkQuery.addListener === "function") darkQuery.addListener(again);
}

/* a table that sorts by column; cols are [head, key or function, class] */
function table(cols, rows, cls, fixed){
  var w = el("div", {"class":"tw"}), t = el("table", cls ? {"class":cls} : null), tr = el("tr"), tb = el("tbody"), heads = [], by = -1, dir = 1;
  var cells = rows.map(function(r){ return cols.map(function(c){
    var v = typeof c[1] === "function" ? c[1](r) : r[c[1]];
    return (v instanceof Node) ? v : (v === undefined || v === null) ? "" : String(v);
  }); });
  var use = [];
  cols.forEach(function(c, ci){ if (!rows.length || cells.some(function(x){ return x[ci] !== ""; })) use.push(ci); });
  var items = cells.map(function(x, ri){
    var row = el("tr"), key = [];
    use.forEach(function(ci){
      var v = x[ci], td = el("td", cols[ci][2] ? {"class":cols[ci][2]} : null);
      if (v instanceof Node){ td.appendChild(v); key.push((v.textContent || "").toLowerCase()); }
      else { td.textContent = v; key.push(v.toLowerCase()); }
      row.appendChild(td);
    });
    tb.appendChild(row);
    return {tr:row, key:key, i:ri};
  });
  function sortBy(k){
    dir = by === k ? -dir : 1; by = k;
    items.sort(function(a, b){ return dir * a.key[k].localeCompare(b.key[k], undefined, {numeric:true}) || a.i - b.i; });
    items.forEach(function(it){ tb.appendChild(it.tr); });
    heads.forEach(function(h, hi){ h.setAttribute("aria-sort", hi === k ? (dir > 0 ? "ascending" : "descending") : "none"); });
  }
  use.forEach(function(ci, k){
    var h = el("th", {scope:"col"}, T(cols[ci][0]));
    if (rows.length > 1 && !fixed){
      h.setAttribute("aria-sort", "none"); h.setAttribute("tabindex", "0");
      h.addEventListener("click", function(){ sortBy(k); });
      h.addEventListener("keydown", function(ev){ if (ev.key === "Enter" || ev.key === " "){ ev.preventDefault(); sortBy(k); } });
    }
    heads.push(h); tr.appendChild(h);
  });
  t.style.setProperty("--tc", use.length);
  var th = el("thead"); th.appendChild(tr); t.appendChild(th);
  t.appendChild(tb); w.appendChild(t); w.items = items; return w;
}
/* a filter over the rows of a table, with the count of what is shown */
function filtered(holder, tw){
  if (tw.items.length < 2){ holder.appendChild(tw); return; }
  var tools = el("div", {"class":"tools"}), f = el("span", {"class":"field"}), inp = el("input", {type:"search", "class":"in", placeholder:T("Filter"), "aria-label":T("Filter"), autocomplete:"off", spellcheck:"false"});
  var cnt = el("p", {"class":"cnt"});
  function run(){
    var q = inp.value.trim().toLowerCase(), n = 0;
    tw.items.forEach(function(it){ var on = !q || it.key.join(" ").indexOf(q) >= 0; it.tr.classList.toggle("hid", !on); if (on) n++; });
    cnt.textContent = n + " / " + tw.items.length;
  }
  inp.addEventListener("input", run);
  put(f, icon("search"), inp); tools.appendChild(f);
  put(holder, tools, cnt, tw); run();
}
function stat(holder, value, label, note, cls){
  var c = el("div", {"class":"card stat"}), big = String(value);
  put(c, put(el("div", {"class":"l"}), el("span", null, T(label))), el("div", {"class":"n" + (big.length > 9 ? " s" : "") + (cls ? " " + cls : "")}, big));
  if (note) c.appendChild(el("div", {"class":"d"}, note));
  holder.appendChild(c); return c;
}
function head(sec, title, sub){
  var h = el("header", {"class":"vh"}); h.appendChild(el("h1", null, title));
  if (sub) h.appendChild(el("p", {"class":"sub"}, sub));
  sec.appendChild(h); return h;
}
function block(sec, title, sub){
  var b = el("div", {"class":"blk"}); if (title) b.appendChild(el("h2", null, T(title)));
  if (sub) b.appendChild(el("p", {"class":"sub", style:"margin:-4px 0 12px"}, sub));
  sec.appendChild(b); return b;
}
function nr(text){ return el("span", {"class":"nr"}, text); }
function none(holder, text){ holder.appendChild(el("div", {"class":"empty"}, text)); }
function countsTable(c, order){
  var rws = (order || Object.keys(obj(c))).filter(function(k){ return own(c, k); }).map(function(k){ return {k:k.replace(/_/g, " "), v:c[k]}; });
  return table([["Counts","k"],["",function(r){ return str(r.v); },"num"]], rws);
}

var BUILD = D.build === "internal" || D.build === "external" ? D.build : "repository", INNER = BUILD === "internal";
var BANNER = {
 internal:"Internal build: who holds each account, and the account identifiers, are inside. For the named owners, not to be forwarded, never in a repository.",
 repository:"Repository build: providers and counts. No identity, no address, no account identifier, no organisation, resource or domain name, no finding detail.",
 external:"External build: kinds of provider and open facts only."};
var TOT = obj(D.totals), PROVS = arr(D.providers), FC = obj(D.finding_counts);
var ORGS = [], RES = [];
if (INNER) PROVS.forEach(function(p){ arr(p.organisations).forEach(function(o){ ORGS.push({p:p, o:o}); arr(o.resources).forEach(function(r){ RES.push({p:p, o:o, r:r}); }); }); });
function openFindings(){ return SEV.reduce(function(t, s){ return t + num(FC[s]); }, 0); }

/* ---- the views ---- */
function overview(sec){
  var h = head(sec, D.perimeter ? D.perimeter : "Stack map", "Stack map, state at " + str(D.generated) + (D.oldest ? ". Oldest verification " + D.oldest + "." : "."));
  h.appendChild(el("p", {"class":"banner " + BUILD}, BANNER[BUILD]));
  if (BUILD !== "external"){                                  /* what needs attention comes first; the names of providers beside it */
    var at = block(sec, "Needs attention"), nOpen = openFindings();
    if (INNER){
      var open = arr(D.findings).filter(function(f){ return f && f.state === "open"; }).slice(0, 6);
      if (open.length){
        var ul = el("ul", {"class":"card att"});
        open.forEach(function(f){
          var li = el("li"), a = el("div", {"class":"a"}), w = el("span", {"class":"w"});
          put(w, str(f.what), el("small", null, T("Owner to decide") + ": " + str(f.owner)));
          put(a, sevTag(f.severity), w, arr(f.providers).length ? put(el("span", {"class":"pv", title:T("Provider")}), chips(f.providers)) : null);
          li.appendChild(a); ul.appendChild(li);
        });
        at.appendChild(ul);
        if (nOpen > open.length) at.appendChild(el("p", {"class":"sub", style:"margin-top:8px"}, "The first " + open.length + " of " + nOpen + " open findings, by severity. The others are in the Findings view."));
      } else none(at, "No open finding about structure.");
    } else {
      var card0 = el("div", {"class":"card"}), wait = PROVS.filter(function(p){ return p.status === "candidate" || p.status === "not recognised"; });
      card0.appendChild(el("p", {"class":"lead-n"}, nOpen ? nOpen + " open findings about structure: " + SEV.map(function(s){ return s + " " + num(FC[s]); }).join(", ") + ". The rows, and the providers each is about, are in the internal build." : "No open finding about structure."));
      if (wait.length){
        card0.appendChild(el("p", {"class":"sub", style:"margin-top:12px"}, "Seen only in traces, waiting for the owner's answer:"));
        card0.appendChild(put(el("div", {style:"margin-top:8px"}), chips(wait.map(function(p){ return p.label; }))));
      }
      at.appendChild(card0);
    }
  }
  var st = el("div", {"class":"stats"}); sec.appendChild(put(el("div", {"class":"blk"}), st));
  stat(st, num(TOT.providers), "Providers", arr(D.kinds).length + " kinds");
  stat(st, num(TOT.organisations), "Organisations", "organisations and accounts");
  stat(st, num(TOT.resources), "Resources", "projects, sites, zones, stores");
  if (BUILD !== "external"){
    stat(st, num(TOT.domains), "Domains", obj(D.domain_counts).expiring ? obj(D.domain_counts).expiring + " close to expiry" : "none close to expiry");
    stat(st, num(TOT.connectors), "Connectors", num(obj(D.connector_counts).could_write) + " could write, writes made " + num(obj(D.connector_counts).writes_made));
    stat(st, openFindings(), "Findings", SEV.map(function(s){ return s + " " + num(FC[s]); }).join(", "), num(FC.critical) + num(FC.high) ? "neg" : "");
    stat(st, num(obj(D.identity_counts).administrators), "Administrators", "list not read in " + num(obj(D.identity_counts).administrators_not_read) + " of " + num(obj(D.identity_counts).organisations) + " organisations");
  } else stat(st, num(TOT.products), "Products", "products and businesses");
  stat(st, num(TOT.not_read), "Not read", "sources that could not be read");
  var k2 = block(sec, "By kind of provider");
  var kcols = [["Kind","kind"],["Providers","providers","num"]];
  if (BUILD !== "external") kcols.push(["Name",function(k){ return chips(PROVS.filter(function(p){ return p.kind === k.kind; }).map(function(p){ return p.label; })); }]);
  kcols.push(["Organisations","organisations","num"],["Resources","resources","num"]);
  var kt = table(kcols, arr(D.kinds)); kt.classList.add("fit"); k2.appendChild(kt);
  var ev = block(sec, "Evidence by level", "A provider is in use only when it was observed or declared. Seen only in traces, it is a candidate until the owner confirms.");
  var card = el("div", {"class":"card"}), barEl = el("div", {"class":"evbar"}), ks = el("div", {"class":"evk"}), lv = obj(D.levels), total = 0;
  LEVELS.forEach(function(l){ total += num(lv[l]); });
  LEVELS.forEach(function(l){
    var n = num(lv[l]);
    if (n) barEl.appendChild(el("i", {"class":l, style:"flex:" + n + " 1 0", title:l + ": " + n}));
    var k = el("div"); put(k, el("b", null, n), lvTag(l)); ks.appendChild(k);
  });
  put(card, total ? barEl : null, ks); ev.appendChild(card);
}
function providers(sec){
  head(sec, T("Providers"), PROVS.length + " providers, by kind. Each with its organisations or accounts, how it was discovered and its level.");
  if (!PROVS.length){ none(sec, "No provider in the model."); return; }
  var wrap = el("div"), last = null; sec.appendChild(wrap);
  PROVS.forEach(function(p){
    if (p.kind !== last){
      last = p.kind;
      var same = PROVS.filter(function(x){ return x.kind === p.kind; }).length;
      wrap.appendChild(put(el("div", {"class":"kindh"}), el("h2", null, str(p.kind)), el("span", {"class":"m"}, same)));
    }
    var d = el("details", {"class":"card prov"}), s = el("summary"), os = arr(p.organisations);
    if (os.length) d.open = true;                            /* the tree of a provider that was read stands open */
    var nOrg = INNER ? os.length : num(p.organisations), nRes = INNER ? os.reduce(function(t, o){ return t + arr(o.resources).length; }, 0) : num(p.resources);
    put(s, icon("chevron"), el("b", null, str(p.label)), lvTag(p.level), tag(str(p.status), p.status === "in use" ? "st-use" : p.status === "candidate" || p.status === "not recognised" ? "warn" : ""),
        el("span", {"class":"sp"}), el("span", {"class":"m"}, nOrg + " org, " + nRes + " res" + (p.inside && p.inside !== "read" ? ", inside " + (p.inside === "no organisation read" ? "not read" : str(p.inside)) : "")));
    d.appendChild(s);
    var inn = el("div", {"class":"in2"}), meta = el("div", {"class":"meta"});
    var srcs = INNER ? arr(p.sources).map(function(x){ return str(x.source) + (x.ref ? " (" + x.ref + ")" : "") + " " + str(x.date); }) : arr(p.sources).map(str);
    put(meta, el("span", null, "shown by: " + (srcs.join("; ") || "none")), el("span", null, "verified " + str(p.verified)),
        el("span", null, "billing " + str(p.billing)), el("span", null, "personal data " + str(p.personal_data)), p.domain ? el("span", null, str(p.domain)) : null);
    inn.appendChild(meta);
    if (p.note) inn.appendChild(el("p", {"class":"sub", style:"margin-top:8px"}, str(p.note)));
    if (INNER){
      var tree = el("ul", {"class":"tree"});
      if (!os.length) tree.appendChild(el("li", {"class":"none"}, "No organisation read: " + str(p.status) + "."));
      os.forEach(function(o){
        var li = el("li"), line = el("div", {"class":"o"});
        put(line, el("b", null, str(o.label)), o.kind ? el("span", {"class":"m"}, str(o.kind)) : null, lvTag(o.level), o.region ? tag(str(o.region)) : null,
            o.account_ref ? el("span", {"class":"m"}, str(o.account_ref)) : null, el("span", {"class":"m"}, o.administrators_read === "read" ? num(o.administrators) + " administrators, list read in full" : "administrators not read"));
        li.appendChild(line);
        var ul = el("ul"), rs = arr(o.resources);
        if (!rs.length) ul.appendChild(el("li", {"class":"none"}, o.inside === "read" ? "Nothing inside." : "Inside not read."));
        rs.forEach(function(r){
          var ri = el("li"), rl = el("div", {"class":"r"});
          put(rl, el("span", {"class":"k"}, str(r.kind)), el("span", {"class":"nm"}, str(r.label)), tag(r.product ? str(r.product) : "no product", r.product ? "" : "warn"),
              r.region ? el("span", {"class":"m"}, str(r.region)) : null, r.created ? el("span", {"class":"m"}, "since " + str(r.created)) : null);
          ri.appendChild(rl); ul.appendChild(ri);
        });
        li.appendChild(ul); tree.appendChild(li);
      });
      inn.appendChild(tree);
    } else inn.appendChild(el("p", {"class":"sub", style:"margin-top:8px"}, nOrg + " organisations, " + (p.by_kind ? str(p.by_kind) : "no resource") + ". Names are in the internal build."));
    d.appendChild(inn); wrap.appendChild(d);
  });
  var b = block(sec, "Providers");
  filtered(b, table([["Provider","label"],["Kind","kind"],["Level",function(p){ return lvTag(p.level); },"nw"],["Status","status"],
    ["Organisations",function(p){ return INNER ? arr(p.organisations).length : num(p.organisations); },"num"],
    ["Resources",function(p){ return INNER ? arr(p.organisations).reduce(function(t, o){ return t + arr(o.resources).length; }, 0) : num(p.resources); },"num"],
    ["Shown by",function(p){ return chips(INNER ? arr(p.sources).map(function(x){ return x.source; }).filter(function(x, i, a){ return a.indexOf(x) === i; }) : p.sources); }],
    ["Billing","billing"],["Personal data","personal_data"],["Verified","verified","nw"]], PROVS));
}
function inside(sec){
  head(sec, T("Inside each organisation"), ORGS.length + " organisations, " + RES.length + " resources: projects, sites, zones, applications, data stores, by name.");
  var b = block(sec, "Organisations");
  filtered(b, table([["Provider",function(x){ return x.p.label; }],["Organisation",function(x){ return x.o.label; }],["Kind",function(x){ return x.o.kind; }],
    ["Account",function(x){ return x.o.account_ref; },"src"],["Region",function(x){ return x.o.region; }],["Plan",function(x){ return x.o.plan; }],["Billing",function(x){ return x.o.billing; }],
    ["Inside",function(x){ return x.o.inside; }],["Resources",function(x){ return x.o.inside === "read" ? arr(x.o.resources).length : arr(x.o.resources).length || ""; },"num"],
    ["Administrators",function(x){ return x.o.administrators_read === "read" ? num(x.o.administrators) : nr("not read"); },"num"],["Level",function(x){ return lvTag(x.o.level); },"nw"],["Verified",function(x){ return x.o.verified; },"nw"],
    ["Source",function(x){ return x.o.source; },"src"]], ORGS));
  var c = block(sec, "Resources");
  if (!RES.length) none(c, "No resource in the model.");
  else filtered(c, table([["Provider",function(x){ return x.p.label; }],["Organisation",function(x){ return x.o.label; }],["Kind",function(x){ return x.r.kind; }],
    ["Name",function(x){ return x.r.label; }],["Product",function(x){ return x.r.product || "no product"; }],["Region",function(x){ return x.r.region; }],
    ["Environment",function(x){ return x.r.environment === "not read" ? nr("not read") : str(x.r.environment); }],
    ["Exposure",function(x){ return x.r.exposure === "not read" ? "" : str(x.r.exposure); }],
    ["Level",function(x){ return lvTag(x.r.level); },"nw"],["Verified",function(x){ return x.r.verified; },"nw"],["Source",function(x){ return x.r.source; },"src"]], RES));
}
function matrix(sec){
  var mx = obj(D.matrix), prods = arr(mx.products), pv = arr(mx.providers), cell = Object.create(null);
  arr(mx.cells).forEach(function(c){ cell[c[0] + "|" + c[1]] = c; });
  head(sec, T("Product by provider"), "Each cell names the organisation that holds the product's resources at that provider. An empty cell is a fact only where the inside was read: where it was not, the cell says so.");
  if (!pv.length){ none(sec, "No provider in the model."); return; }
  var w = el("div", {"class":"tw"}), t = el("table", {"class":"mx"}), thead = el("thead"), tr = el("tr"), tb = el("tbody");
  tr.appendChild(el("th", {scope:"col"}, T("Product")));
  pv.forEach(function(p){
    var th = el("th", {scope:"col"}, str(p.label)); th.appendChild(el("small", null, str(p.kind)));
    if (p.inside && p.inside !== "read") th.appendChild(el("small", {"class":"nr"}, p.inside === "partly read" ? num(p.unread) + " not read inside" : p.inside === "not read" ? "inside not read" : str(p.inside)));
    tr.appendChild(th);
  });
  thead.appendChild(tr); t.appendChild(thead);
  prods.forEach(function(pr, pi){
    if (pi === prods.length - 1 && !pv.some(function(_, vi){ return cell[pi + "|" + vi]; })) return;
    var row = el("tr"); row.appendChild(el("td", {"class":"mxh"}, str(pr)));
    pv.forEach(function(p, vi){
      var td = el("td"), c = cell[pi + "|" + vi];
      if (c){
        var box = el("div", {"class":"cell"});
        if (INNER) arr(c[2]).forEach(function(h){ put(box, el("b", null, str(h.organisation)), el("span", null, arr(h.resources).join(", "))); });
        else put(box, el("b", null, num(c[2]) + (num(c[2]) === 1 ? " organisation" : " organisations")), el("span", null, num(c[3]) + (num(c[3]) === 1 ? " resource" : " resources")));
        td.appendChild(box);
      } else if (p.inside && p.inside !== "read") td.appendChild(nr(p.inside === "partly read" ? "partly read" : "not read"));
      row.appendChild(td);
    });
    tb.appendChild(row);
  });
  t.style.setProperty("--tc", pv.length + 1); t.appendChild(tb); w.appendChild(t); sec.appendChild(w);
}
function domains(sec){
  var dc = obj(D.domain_counts);
  head(sec, T("Domains"), num(dc.total) + " domains. Close to expiry means within " + num(dc.expiry_days) + " days of " + str(D.generated) + ".");
  if (!INNER){ sec.appendChild(countsTable(dc, ["total","expiring","expired","renewing_automatically","automatic_renewal_not_read","no_zone","registered_elsewhere"])); return; }
  if (!arr(D.domains).length){ none(sec, "No domain in the model: the owner named none, or none was read."); return; }
  filtered(sec, table([["Domain","name"],["Product","product"],
    ["Registrar",function(d){ return str(d.registrar) + (d.registrar_account ? " / " + d.registrar_account : ""); }],
    ["Zone served by",function(d){ return str(d.zone) + (d.zone_account ? " / " + d.zone_account : ""); }],["Mail handled by","mail"],
    ["Expiry",function(d){
      var c = el("div"); put(c, d.expiry ? (d.soon ? tag(str(d.expiry), "late") : str(d.expiry)) : nr("not read"));
      c.appendChild(el("small", null, (d.expiry ? str(d.days_left) + " days left, " : "") + "automatic renewal " + str(d.auto_renew)));
      return c; },"wh2"],
    ["Records reveal",function(d){ return arr(d.reveals).length ? chips(d.reveals) : ""; }],["Level",function(d){ return lvTag(d.level); },"nw"],["Verified","verified","nw"],["Source","source","src"]], arr(D.domains)));
}
function identities(sec){
  var ic = obj(D.identity_counts);
  head(sec, T("Identities and administrators"), "Who holds each account: its owners, its administrators and the address it is registered under. " + num(ic.identities) + " read; the list of administrators was read in full in " + num(ic.administrators_read) + " of " + num(ic.organisations) + " organisations. Who can reach what, person by person, is kept by onboarding-ops, not here.");
  if (!INNER){
    sec.appendChild(el("p", {"class":"banner"}, "Who administers what, and which address an account hangs on, is in the internal build only. Here: counts."));
    sec.appendChild(put(el("div", {"class":"blk"}), countsTable(ic, ["identities","organisations","administrators_read","administrators_not_read","administrators","outside_own_domains","single_administrator"]))); return;
  }
  if (!ORGS.length){ none(sec, "No organisation in the model: nothing to administer was read."); return; }
  var b = block(sec, "Administrators"), at = table([["Provider",function(x){ return x.p.label; }],["Organisation",function(x){ return x.o.label; }],
    ["Administrators read",function(x){ return x.o.administrators_read === "read" ? "read in full" : nr("not read"); }],
    ["Administrators",function(x){ return x.o.administrators_read === "read" ? num(x.o.administrators) : nr(num(x.o.administrators) ? num(x.o.administrators) + " traced, the list not read" : "not read"); },"num"]], ORGS);
  at.classList.add("fit"); b.appendChild(at);
  var c = block(sec, "Holders of each account", "Organisation by organisation, in the order of the page. This table does not sort or filter by address: it is not a list of what a person can reach.");
  var held = [];
  ORGS.forEach(function(x){
    var mine = arr(D.identities).filter(function(i){ return i && i.org === x.o.id; });
    mine.forEach(function(i){ held.push({p:x.p, o:x.o, i:i}); });
    if (!mine.length) held.push({p:x.p, o:x.o, i:null});
  });
  c.appendChild(table([["Provider",function(x){ return x.p.label; }],["Organisation",function(x){ return x.o.label; }],
    ["Role",function(x){ return x.i ? x.i.role : ""; }],
    ["Address",function(x){ return x.i ? str(x.i.address) : nr(x.o.administrators_read === "read" ? "none read" : "not read"); },"src"],
    ["On own domain",function(x){ return !x.i ? "" : x.i.own === "no" ? tag("no", "warn") : str(x.i.own); }],
    ["Level",function(x){ return x.i ? lvTag(x.i.level) : ""; },"nw"],["Verified",function(x){ return x.i ? x.i.verified : ""; },"nw"],
    ["Source",function(x){ return x.i ? x.i.source : ""; },"src"]], held, null, true));
}
function environments(sec){
  var ec = obj(D.environment_counts), ev = obj(D.environments), envs = arr(ev.envs), prods = arr(ev.products), cell = Object.create(null);
  head(sec, T("Environments"), "Where each thing runs: production, staging, preview, development, test, or shared by all. \"not read\" is a resource whose environment no source showed. Non-production resources that use a production one: " + num(ec.non_production_using_production) + ".");
  arr(ev.cells).forEach(function(c){ cell[c[0] + "|" + c[1]] = c[2]; });
  var rowsE = [];
  prods.forEach(function(p, pi){ if (envs.some(function(e, ei){ return own(cell, pi + "|" + ei); })) rowsE.push({label:str(p), pi:pi}); });
  var b = block(sec, "Product by environment");
  if (!rowsE.length) none(b, "No resource in the model.");
  else {
    var cols = [["Product","label"]];
    envs.forEach(function(e, ei){ cols.push([str(e), function(r){ var v = cell[r.pi + "|" + ei]; return v === undefined ? "" : INNER ? chips(v) : str(v); }, INNER ? "" : "num"]); });
    b.appendChild(table(cols, rowsE, null, true));
  }
  var c = block(sec, "Containers", "Images, registries, the services that run them, clusters.");
  if (!INNER) c.appendChild(countsTable(obj(D.container_counts)));
  else if (!arr(D.containers).length) none(c, "No container in the model: none was read.");
  else filtered(c, table([["Provider","provider"],["Organisation","organisation"],["Kind","kind"],["Name","label"],["Product","product"],
    ["Environment",function(x){ return x.environment === "not read" ? nr("not read") : str(x.environment); }],["Exposure",function(x){ return x.exposure === "not read" ? nr("not read") : str(x.exposure); }],
    ["Uses",function(x){ return arr(x.uses).length ? chips(x.uses) : ""; }],["Level",function(x){ return lvTag(x.level); },"nw"],["Verified","verified","nw"]], arr(D.containers)));
  if (!INNER) return;
  var d = block(sec, "What uses what", "A service and the data store, the image or the queue it is bound to. A non-production side bound to a production one is marked.");
  if (!arr(D.links).length) none(d, "No binding in the model: none was read.");
  else filtered(d, table([["Resource","from"],["Environment","from_env"],["Uses","to"],["Environment",function(x){ return x.crossing ? tag(str(x.to_env), "warn") : str(x.to_env); }]], arr(D.links)));
}
function network(sec){
  var nc = obj(D.network_counts);
  head(sec, T("Network"), "Which address answers with what, and what stands in front of it, as read at the provider or in the configuration: no address is opened, nothing is scanned. " + num(nc.routes) + " routes; non-production open to anyone: " + num(nc.non_production_open_to_anyone) + ".");
  if (!INNER){ sec.appendChild(countsTable(nc)); return; }
  var b = block(sec, "Routes");
  if (!arr(D.routes).length) none(b, "No route in the model: none was read.");
  else filtered(b, table([["Host","host","src"],["Resource","resource"],["Product","product"],["Environment",function(r){ return r.environment === "not read" ? nr("not read") : str(r.environment); }],
    ["Protection",function(r){ return r.open ? tag("none", "warn") : str(r.protection); }],["Level",function(r){ return lvTag(r.level); },"nw"],["Verified","verified","nw"],["Source","source","src"]], arr(D.routes)));
  var c = block(sec, "Exposure", "How each resource can be reached, where a source showed it: public (anyone), protected (a sign-in or an access rule), private (not from the internet).");
  if (!arr(D.exposed).length) none(c, "No exposure was read.");
  else filtered(c, table([["Provider","provider"],["Organisation","organisation"],["Resource","resource"],["Environment","environment"],
    ["Exposure",function(r){ return r.exposure === "public" && r.personal_data === "yes" ? tag("public", "warn") : str(r.exposure); }],["Personal data","personal_data"]], arr(D.exposed)));
}
function access(sec){
  var ac = obj(D.access_counts);
  head(sec, T("Roles and machine access"), "What each role may do and how many hold it, organisation by organisation; then every key, token, service account and installed application, by name and never by value. " + num(ac.roles) + " roles and " + num(ac.machine_access) + " machine identities read; the role list was read in full in " + num(ac.role_list_read) + " of " + num(ac.organisations) + " organisations. Who holds which role, person by person, is kept by onboarding-ops.");
  if (!INNER){
    sec.appendChild(el("p", {"class":"banner"}, "The names of roles, keys and what they reach are in the internal build only. Here: counts."));
    sec.appendChild(put(el("div", {"class":"blk"}), countsTable(ac))); return;
  }
  var a = block(sec, "Organisations"), at = table([["Provider",function(x){ return x.p.label; }],["Organisation",function(x){ return x.o.label; }],
    ["Role list read",function(x){ return x.o.role_list === "read" ? "read in full" : nr("not read"); }],
    ["Two-step sign-in",function(x){ return x.o.two_step === "not enforced" ? tag("not enforced", "warn") : x.o.two_step === "not read" ? nr("not read") : str(x.o.two_step); }]], ORGS);
  at.classList.add("fit"); a.appendChild(at);
  var b = block(sec, "Roles");
  if (!arr(D.roles).length) none(b, "No role in the model: none was read.");
  else filtered(b, table([["Provider","provider"],["Organisation","organisation"],["Role","role"],["Grants",function(r){ return chips(r.grants); }],["Scope","scope"],
    ["People",function(r){ return str(r.people); },"num"],["Outsiders",function(r){ return num(r.outsiders) && r.privileged ? tag(str(r.outsiders), "warn") : str(r.outsiders); },"num"],
    ["Machines",function(r){ return str(r.machines); },"num"],["Level",function(r){ return lvTag(r.level); },"nw"],["Verified","verified","nw"],["Source","source","src"]], arr(D.roles)));
  var c = block(sec, "Machine access", "Access held by no person. The name as the provider shows it and where it is kept: the value is never read.");
  if (!arr(D.machines).length) none(c, "No key, token or service account in the model: none was read.");
  else filtered(c, table([["Provider","provider"],["Organisation","organisation"],["Kind","kind"],["Name","label"],
    ["Attention",function(k){ var s = el("span", {"class":"chips"}); arr(k.attention).forEach(function(x){ s.appendChild(tag(str(x), "warn")); }); return arr(k.attention).length ? s : ""; }],
    ["Grants",function(k){ return chips(k.grants); }],
    ["Reaches",function(k){ return chips(k.reaches); }],["Environment",function(k){ return arr(k.environments).join(", "); }],["Kept in","kept_in"],
    ["Last used",function(k){ return k.last_used ? str(k.last_used) : nr("not read"); },"nw"],["Expires",function(k){ return k.expires ? str(k.expires) : nr("none read"); },"nw"],
    ["Level",function(k){ return lvTag(k.level); },"nw"]], arr(D.machines)));
}
function connectors(sec){
  var cc = obj(D.connector_counts);
  head(sec, T("Connectors"), num(cc.total) + " connectors in the session: " + num(cc.signed_in) + " signed in, " + num(cc.not_signed_in) + " installed and not signed in. Writes made through them: " + num(cc.writes_made) + ".");
  if (!INNER){ sec.appendChild(countsTable(cc, ["total","signed_in","not_signed_in","could_write","outside_perimeter","writes_made"])); return; }
  if (!arr(D.connectors).length){ none(sec, "No connector in the model."); return; }
  filtered(sec, table([["Connector",function(c){ return c.in_perimeter === "no" ? nr(str(c.label)) : str(c.label); }],
    ["Provider",function(c){ var d = el("div"); put(d, str(c.provider), c.kind ? el("small", {"class":"k2"}, str(c.kind)) : null); return d; }],["State","state"],["Signed in as","signed_in_as","src"],
    ["Reaches",function(c){ return arr(c.reaches).length ? chips(c.reaches) : ""; }],
    ["Access level",function(c){ return c.access === "read and write" ? tag(c.write_needed ? "read and write: " + c.write_needed : "read and write", c.write_needed ? "" : "warn") : str(c.access); }],
    ["In the perimeter",function(c){ return c.in_perimeter === "no" ? tag("no", "warn") : str(c.in_perimeter); }],["Writes made",function(c){ return num(c.writes_made); },"num"],
    ["Level",function(c){ return lvTag(c.level); },"nw"],["Verified","verified","nw"]], arr(D.connectors)));
}
function findings(sec){
  head(sec, T("Findings"), "Findings about structure, computed from the model, each with its evidence and level beneath it. A finding the owner answered \"wanted so\" is a decision, not a defect.");
  var st = el("div", {"class":"stats"}); sec.appendChild(put(el("div", {"class":"blk"}), st));
  SEV.forEach(function(s){ stat(st, num(FC[s]), s, "open", (s === "critical" || s === "high") && num(FC[s]) ? "neg" : ""); });
  if (!INNER){ sec.appendChild(el("p", {"class":"banner"}, "The rows, their evidence and their owners are in the internal build. Recorded as decisions: " + num(FC.wanted_so) + ".")); return; }
  var open = arr(D.findings).filter(function(f){ return f && f.state === "open"; }), b = block(sec, "Findings");
  if (!open.length) none(b, "No open finding about structure.");
  else {
    var ft = table([["Id","id","idc"],["Severity",function(f){ return sevTag(f.severity); },"nw"],
      ["What",function(f){ var d = el("div"); put(d, str(f.what) + (f.heuristic ? " (a comparison, to confirm)" : ""), el("small", null, str(f.evidence)), lvTag(f.level)); return d; },"wh"],
      ["Provider",function(f){ return arr(f.providers).length ? chips(f.providers) : ""; }],["Owner to decide","owner"],["Proposed remedy","remedy","wd2"]], open);
    ft.classList.add("fit"); filtered(b, ft);
  }
  var dec = arr(D.decisions), c = block(sec, "Recorded as decisions");
  if (!dec.length) none(c, "No decision recorded.");
  else c.appendChild(table([["What",function(d){ var f = arr(D.findings).filter(function(x){ return x.id === d.finding; })[0]; return f ? f.what : str(d.finding); },"wd"],
    ["Decision","decision","nw"],["Why","why","wd2"],["By","by"],["Date","date","nw"],["Status","stands"]], dec));
  var sd = arr(D.said), e = block(sec, "Said against read");
  if (!sd.length) none(e, "No statement of the owner was recorded to compare.");
  else e.appendChild(table([["What","what","wd"],["About",function(s){ return s.field; }],["Said","said"],["Read","read"],
    ["Result",function(s){ return s.result === "differs" ? tag("differs", "late") : str(s.result); },"nw"]], sd));
}
function notread(sec){
  head(sec, T("Not read"), "Every provider or source that could not be read, and what would make it readable. No token is created or asked for.");
  var nr = arr(D.not_read);
  if (!nr.length) none(sec, "Nothing is listed as not read.");
  else sec.appendChild(table([["Source","source"],["Kind","kind"],["Why not","why","wd2"],["What would make it readable","would_need","wd"]], nr));
  if (INNER){
    var b = block(sec, "Read in this run");
    b.appendChild(table([["Source","source"],["Kind","kind"],["Reached by","reached_by"],["Date","date","nw"],["Messages listed",function(s){ return str(s.messages); },"num"],
      ["Bodies opened",function(s){ return str(s.bodies_opened); },"num"]], arr(D.read)));
    var lk = arr(D.lookups), c = block(sec, "Third-party lookups", "A lookup that sends a domain name to a third-party service happens only on the owner's go, and is listed here.");
    if (!lk.length) none(c, "None made.");
    else c.appendChild(table([["Service","service"],["Sent","sent","src"],["Go","go"],["Date","date","nw"]], lk));
  } else {
    var rc = obj(D.read_counts), b2 = block(sec, "Read in this run");
    b2.appendChild(countsTable(rc));
  }
}

var VIEWS = [["overview","Overview","now",overview,""]];
if (BUILD !== "external"){
  VIEWS.push(["providers","Providers","structure",providers,num(TOT.providers)]);
  if (INNER) VIEWS.push(["inside","Inside each organisation","structure",inside,num(TOT.resources)]);
  VIEWS.push(["matrix","Product by provider","structure",matrix,num(TOT.products)], ["environments","Environments","structure",environments,""],
    ["domains","Domains","structure",domains,num(TOT.domains)], ["network","Network","structure",network,num(obj(D.network_counts).routes)],
    ["identities","Identities and administrators","access",identities,num(obj(D.identity_counts).identities)],
    ["access","Roles and machine access","access",access,num(obj(D.access_counts).roles) + num(obj(D.access_counts).machine_access)],
    ["connectors","Connectors","access",connectors,num(TOT.connectors)],
    ["findings","Findings","attention",findings,openFindings()], ["notread","Not read","attention",notread,num(TOT.not_read)]);
}
var GROUPS = [["now","Now"],["structure","Structure"],["access","Access"],["attention","Attention"]];
var main = document.getElementById("main"), tabs = document.getElementById("tabs"), sections = {}, navOf = {}, current = null;
document.getElementById("pname").textContent = D.perimeter ? String(D.perimeter) : "Stack map";
document.getElementById("pmeta").textContent = str(D.generated) + " · " + BUILD;
GROUPS.forEach(function(gp){
  var vs = VIEWS.filter(function(v){ return v[2] === gp[0]; }); if (!vs.length) return;
  var box = el("div", {"class":"grp"}); box.appendChild(el("div", {"class":"grp-l"}, T(gp[1])));
  vs.forEach(function(v){
    var b = el("button", {type:"button", "class":"nv" + (v[4] === 0 ? " zero" : ""), "data-v":v[0], title:T(v[1])});
    put(b, icon(v[0]), el("span", {"class":"nm"}, T(v[1])), v[4] === "" ? null : el("span", {"class":"ct"}, v[4]));
    b.addEventListener("click", function(){ show(v[0]); });
    box.appendChild(b); navOf[v[0]] = b;
    var s = el("section", {"data-v":v[0], "aria-label":T(v[1])}); sections[v[0]] = s; main.appendChild(s);
    v[3](s);
  });
  tabs.appendChild(box);
});
function show(v, quiet){
  if (typeof v !== "string" || !own(sections, v)) v = "overview";
  var changed = current !== v, k; current = v;
  for (k in navOf){ if (k === v) navOf[k].setAttribute("aria-current", "page"); else navOf[k].removeAttribute("aria-current"); }
  for (k in sections) sections[k].classList.toggle("on", k === v);
  if (changed){
    sections[v].classList.remove("enter"); void sections[v].offsetWidth; sections[v].classList.add("enter");
    if (!quiet && typeof window.scrollTo === "function"){ try { window.scrollTo(0, 0); } catch (e) {} }
  }
  if (!quiet){ try { history.replaceState(null, "", "#" + v); } catch (e) {} }
}
(function(){
  var foot = document.getElementById("sbfoot"), seg = el("div", {"class":"seg", role:"group", "aria-label":T("Theme")});
  [["light","sun","Light"],["dark","moon","Dark"],["auto","auto","Auto"]].forEach(function(x){
    var b = el("button", {type:"button", "aria-pressed":"false", title:T(x[2])}); put(b, icon(x[1]), el("span", null, T(x[2])));
    b.addEventListener("click", function(){ mode = x[0]; applyTheme(); });
    themeButtons.push([b, x[0]]); seg.appendChild(b);
  });
  foot.appendChild(seg); applyTheme();
})();
document.getElementById("foot").textContent = "Stack map of " + str(D.generated) + ", " + BUILD + " build. Built from the stack model; every figure is computed from it. The page makes no network request and updates at the next run: nothing is edited in it.";
show((location.hash || "").slice(1) || "overview", true);
window.addEventListener("hashchange", function(){ show((location.hash || "").slice(1) || "overview", true); });
window.addEventListener("beforeprint", function(){
  Array.prototype.forEach.call(document.querySelectorAll("details"), function(d){ d.open = true; });
  printing = true; applyTheme();
});
window.addEventListener("afterprint", function(){ printing = false; applyTheme(); });
})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- a made-up model, and the self test

def sample() -> dict:
    """A made-up perimeter. No real provider, company, person or domain."""
    g = "2027-01-01"

    def ev(level, source, verified=g):
        return {"level": level, "source": source, "verified": verified}

    return {
        "perimeter": "Example Group", "generated": g, "lang": "en",
        "own_domains": ["example.com"], "personal_domains": ["mail.example.test"], "data_regions": ["EU"],
        "region_families": {"EU": ["eu-*"], "US": ["us-*"]}, "expiry_days": 60,
        "products": [{"id": "alpha", "label": "Product Alpha", "kind": "product", "owner": "the lead of Product Alpha"},
                     {"id": "beta", "label": "Product Beta", "kind": "product"},
                     {"id": "company", "label": "Company-wide", "kind": "shared"}],
        "providers": [
            {"id": "prov-r", "label": "Provider R", "kind": "registrar", "billing": "yes", "personal_data": False,
             "seen_in": [{"source": "provider export", "ref": "the list of domains", "date": g}, {"source": "public records", "ref": "registration data", "date": g}],
             **ev("declared", "the owner's export of the domain list")},
            {"id": "prov-a", "label": "Provider A", "kind": "name service and edge", "domain": "provider-a.test", "billing": "yes", "personal_data": False,
             "seen_in": [{"source": "connector", "ref": "who am I, list of accounts", "date": g}, {"source": "public records", "ref": "name servers", "date": g}],
             **ev("observed", "connector: list of accounts and zones")},
            {"id": "prov-h", "label": "Provider H", "kind": "hosting and compute", "billing": "unknown",
             "seen_in": [{"source": "repository", "ref": "deploy configuration", "date": g}], **ev("declared", "repository alpha: deploy configuration")},
            {"id": "prov-m", "label": "Provider M", "kind": "monitoring", "billing": "yes", "personal_data": True, "separation": "per product",
             "seen_in": [{"source": "connector", "ref": "who am I, list of organisations", "date": g}, {"source": "repository", "ref": "a vendor library", "date": g},
                         {"source": "owner", "date": g}], **ev("observed", "connector: organisations and projects")},
            {"id": "prov-w", "label": "Provider W", "kind": "workspace and mail", "domain": "provider-w.test", "personal_data": True,
             "seen_in": [{"source": "public records", "ref": "mail exchangers", "date": g}, {"source": "owner", "date": g}],
             **ev("declared", "mail exchangers of example.com")},
            {"id": "prov-x", "label": "provider-x.test", "kind": "analytics", "domain": "provider-x.test", "billing": "yes",
             "seen_in": [{"source": "mailbox", "ref": "3 invoices, 1 welcome", "date": g}], **ev("notified", "notifications_to_services.py on mailbox 1")},
            {"id": "prov-d", "label": "Provider D", "kind": "design", "seen_in": [{"source": "owner", "date": g}], **ev("said", "the owner, in this run")},
        ],
        "organisations": [
            {"id": "org-r1", "provider": "prov-r", "label": "Organisation R1", "kind": "account", "inside": "read", "billing": "yes", **ev("declared", "the owner's export")},
            {"id": "org-a1", "provider": "prov-a", "label": "Organisation 1", "account_ref": "acct-0001", "inside": "read", "administrators": "read", "billing": "yes",
             "role_list": "read", "two_step": "not enforced",
             **ev("observed", "connector: list of accounts")},
            {"id": "org-a2", "provider": "prov-a", "label": "Organisation 2", "account_ref": "acct-0002", "inside": "read", "administrators": "read",
             **ev("observed", "connector: list of accounts")},
            {"id": "org-h1", "provider": "prov-h", "label": "Organisation H1", "inside": "not read", **ev("declared", "repository alpha: deploy configuration")},
            {"id": "org-m1", "provider": "prov-m", "label": "Organisation M1", "region": "eu-central", "inside": "read", "administrators": "read", "billing": "yes",
             "role_list": "read", "two_step": "enforced",
             **ev("observed", "connector: list of organisations")},
            {"id": "org-m2", "provider": "prov-m", "label": "Organisation M2", "region": "us-east", "inside": "read", **ev("observed", "connector: list of organisations")},
            {"id": "org-m3", "provider": "prov-m", "label": "Organisation M3", "region": "eu-west", "inside": "read", "administrators": "read", "billing": "yes",
             **ev("observed", "connector: list of organisations")},
        ],
        "resources": [
            {"id": "res-a1-z1", "organisation": "org-a1", "kind": "zone", "label": "example.com", "product": "alpha", **ev("observed", "connector: zones")},
            {"id": "res-a1-s1", "organisation": "org-a1", "kind": "site", "label": "alpha-web", "product": "alpha", "created": "2026-03-02",
             "environment": "production", "exposure": "public", "uses": ["res-a1-d2"], **ev("observed", "connector: sites")},
            {"id": "res-a1-d1", "organisation": "org-a1", "kind": "data store", "label": "scratch-store", "product": "", **ev("observed", "connector: data stores")},
            {"id": "res-a2-z1", "organisation": "org-a2", "kind": "zone", "label": "example.test", "product": "beta", **ev("observed", "connector: zones")},
            {"id": "res-h1-a1", "organisation": "org-h1", "kind": "application", "label": "alpha-api", "product": "alpha", **ev("declared", "repository alpha: deploy configuration")},
            {"id": "res-m1-p1", "organisation": "org-m1", "kind": "project", "label": "alpha-web", "product": "alpha", **ev("observed", "connector: projects")},
            {"id": "res-m1-p2", "organisation": "org-m1", "kind": "project", "label": "beta-api", "product": "beta", **ev("observed", "connector: projects")},
            {"id": "res-m2-p1", "organisation": "org-m2", "kind": "project", "label": "beta-web", "product": "beta", **ev("observed", "connector: projects")},
            {"id": "res-r1-d1", "organisation": "org-r1", "kind": "registration", "label": "example.com", "product": "alpha", **ev("declared", "the owner's export")},
            {"id": "res-a1-s2", "organisation": "org-a1", "kind": "site", "label": "alpha-web-staging", "product": "alpha", "environment": "staging",
             "exposure": "public", "uses": ["res-a1-d2"], **ev("observed", "connector: sites and their bindings")},
            {"id": "res-a1-d2", "organisation": "org-a1", "kind": "data store", "label": "alpha-data", "product": "alpha", "environment": "production",
             "exposure": "private", "personal_data": True, **ev("observed", "connector: data stores")},
            {"id": "res-h1-c1", "organisation": "org-h1", "kind": "container service", "label": "alpha-worker", "product": "alpha", "environment": "production",
             "uses": ["res-h1-i1"], **ev("declared", "repository alpha: deploy configuration")},
            {"id": "res-h1-i1", "organisation": "org-h1", "kind": "container image", "label": "alpha-worker-image", "product": "alpha",
             **ev("declared", "repository alpha: build file")},
        ],
        "domains": [
            {"name": "example.com", "product": "alpha", "registrar": "prov-r", "registrar_organisation": "org-r1", "zone": "prov-a", "zone_organisation": "org-a1",
             "mail": "prov-w", "expiry": "2027-01-20", "auto_renew": "off", "reveals": ["prov-w", "prov-m"],
             **ev("observed", "connector: zone; resolver: mail exchangers and text records")},
            {"name": "example.org", "product": "company", "registrar": "prov-r", "registrar_organisation": "org-r1", "zone": "none", "mail": "none",
             "expiry": "2027-02-10", "auto_renew": "on", **ev("declared", "the owner's export of the domain list")},
            {"name": "example.test", "product": "beta", "registrar": "elsewhere", "zone": "prov-a", "zone_organisation": "org-a2", "mail": "none", "expiry": "",
             **ev("observed", "connector: zone; not in the registrar's list")},
        ],
        "identities": [
            {"organisation": "org-a1", "address": "owner@example.com", "role": "owner", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-a1", "address": "ops@example.com", "role": "administrator", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-a2", "address": "person@mail.example.test", "role": "owner", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-m1", "address": "ops@example.com", "role": "administrator", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-m1", "address": "dev@example.com", "role": "administrator", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-m3", "address": "former@example.test", "role": "owner", **ev("observed", "connector: owners and administrators")},
            {"organisation": "org-r1", "address": "owner@example.com", "role": "account", **ev("notified", "mailbox 1: renewal notices")},
        ],
        "routes": [
            {"host": "www.example.com", "resource": "res-a1-s1", "protection": "none", **ev("observed", "connector: routes of the zone")},
            {"host": "staging.example.com", "resource": "res-a1-s2", "protection": "none", **ev("observed", "connector: routes of the zone")},
        ],
        "roles": [
            {"organisation": "org-a1", "role": "Super administrator", "grants": ["everything"], "scope": "the whole account", "people": 2, "outsiders": 0,
             "machines": 0, **ev("observed", "connector: members and roles")},
            {"organisation": "org-a1", "role": "Developer", "grants": ["read", "write", "deploy"], "scope": "the whole account", "people": 3, "outsiders": 0,
             "machines": 1, **ev("observed", "connector: members and roles")},
            {"organisation": "org-m1", "role": "Admin", "grants": ["everything"], "people": 4, "outsiders": 1, **ev("observed", "connector: members and roles")},
            {"organisation": "org-m1", "role": "Viewer", "grants": ["read"], "people": 1, "outsiders": 0, **ev("observed", "connector: members and roles")},
        ],
        "machine_access": [
            {"id": "key-a1-deploy", "organisation": "org-a1", "kind": "api token", "label": "deploy-everywhere", "grants": ["everything"],
             "kept_in": "pipeline secrets of the code host", "created": "2025-06-01", "last_used": "2026-06-01",
             **ev("observed", "connector: list of tokens, names and scopes")},
            {"id": "key-a1-zones", "organisation": "org-a1", "kind": "api token", "label": "read-the-zone", "grants": ["read"], "reaches": ["res-a1-z1"],
             "last_used": g, "expires": "2027-01-15", **ev("observed", "connector: list of tokens, names and scopes")},
        ],
        "stale_days": 90,
        "connectors": [
            {"id": "conn-a", "label": "Connector A", "provider": "prov-a", "state": "signed in", "signed_in_as": "ops@example.com", "organisations": ["org-a1", "org-a2"],
             "access": "read and write", "in_perimeter": "yes", "writes_made": 0, **ev("observed", "who am I")},
            {"id": "conn-m", "label": "Connector M", "provider": "prov-m", "state": "signed in", "signed_in_as": "ops@example.com",
             "organisations": ["org-m1", "org-m2", "org-m3"], "access": "read", "in_perimeter": "yes", "writes_made": 0, **ev("observed", "who am I")},
            {"id": "conn-h", "label": "Connector H", "provider": "prov-h", "state": "not signed in", "access": "unknown", "in_perimeter": "yes", "writes_made": 0,
             **ev("observed", "the session's list of connectors")},
            # outside the perimeter: counted, with the kind of its provider. No label, no address, nothing it reaches
            {"id": "conn-z", "kind": "workspace and mail", "state": "signed in", "access": "read", "in_perimeter": "no", "writes_made": 0,
             **ev("observed", "the session's list of connectors")},
        ],
        "findings": [],
        "decisions": [{"finding": "several-organisations:prov-a", "decision": "wanted so", "by": "the owner", "date": g,
                       "why": "two domains in two organisations, for practical reasons"}],
        "said": [{"what": "Provider M holds two organisations and three projects", "date": g, "provider": "prov-m", "organisations": 2, "resources": 3,
                  "resource_kind": "project"}],
        "sources_read": [
            {"source": "Connector A", "kind": "connector", "reached_by": "connector", "date": g},
            {"source": "Connector M", "kind": "connector", "reached_by": "connector", "date": g},
            {"source": "repository alpha", "kind": "repository", "reached_by": "working copy", "date": g},
            {"source": "records of example.com and example.test", "kind": "public records", "reached_by": "the system's resolver", "date": g},
            {"source": "mailbox 1", "kind": "mailbox", "reached_by": "connector", "date": g, "searches": 5, "messages": 14, "bodies_opened": 0},
            {"source": "the registrar's list of domains", "kind": "provider export", "reached_by": "export file", "date": g},
            {"source": "the owner", "kind": "owner", "reached_by": "in the session", "date": g},
        ],
        "sources_not_read": [
            {"source": "Provider H", "kind": "connector", "why": "the connector is installed and not signed in", "would_need": "the owner signing it in, or an export of its projects"},
            {"source": "provider-x.test", "why": "no connector", "would_need": "the owner saying whether it is his, then an export or reading it out"},
        ],
        "lookups": [{"service": "registration data service", "sent": "example.com", "go": "the owner, in this run", "date": g}],
        "run": {"unattended": False, "mailboxes_read": 1, "bodies_opened": 0, "third_party_lookups": 1, "identities_in_repository": 0,
                "sign_in_or_enumeration_attempts": 0, "writes_through_connectors": 0},
    }


def counted_lines(m: dict) -> list[str]:
    """The lines of the self-check that belong to this mode, counted from the model."""
    findings, _ = findings_of(m)
    sev = severity_counts(findings)
    lv = {x: sum(1 for p in rows(m, "providers") if p["level"] == x) for x in LEVELS}
    run = m["run"]
    conns = rows(m, "connectors")
    dated = sorted(str(x.get("verified")) for key in ("providers", "organisations", "resources", "domains", "identities", "connectors", "routes", "roles", "machine_access") for x in rows(m, key))
    reads = {k: sum(1 for s in rows(m, "sources_read") if s.get("kind") == k) for k in SOURCE_LEVEL}
    looks = [safe(x["service"], 60) for x in rows(m, "lookups") if x.get("date") == m["generated"]]
    return [
        f"stack map: providers {len(rows(m, 'providers'))} (" + ", ".join(f"{k} {lv[k]}" for k in LEVELS) + f"), organisations {len(rows(m, 'organisations'))}, "
        f"resources {len(rows(m, 'resources'))}, domains {len(rows(m, 'domains'))}, identities {len(rows(m, 'identities'))}, connectors {len(conns)} "
        f"(outside the perimeter {sum(1 for c in conns if c['in_perimeter'] == 'no')}), "
        f"findings open {sum(sev[s] for s in SEVERITIES)} (" + ", ".join(f"{s} {sev[s]}" for s in SEVERITIES) + f"), wanted so {sev['wanted_so']}, "
        f"not read {len(rows(m, 'sources_not_read'))}, oldest verification {dated[0] if dated else 'none'}",
        f"stack map sources: connectors {reads['connector']}, repositories {reads['repository']}, public records {reads['public records']}, "
        f"exports {reads['provider export'] + reads['trace export']}, said rows {len(rows(m, 'said'))}; mailboxes read {run['mailboxes_read']}, "
        f"bodies opened {run['bodies_opened']} (must be 0); third-party lookups {run['third_party_lookups']}, each with the owner's go: {', '.join(looks) or 'none'}",
        f"stack map limits: identities written to a repository {run['identities_in_repository']} (must be 0); sign-in or enumeration attempts "
        f"{run['sign_in_or_enumeration_attempts']} (must be 0); connectors that could write {sum(1 for c in conns if c['access'] == 'read and write')}, "
        f"writes made through them {run['writes_through_connectors']} (must be 0)",
        "stack map access: environments " + (", ".join(f"{e} {sum(1 for r in rows(m, 'resources') if (r.get('environment') or 'not read') == e)}"
                                                        for e in (*ENVIRONMENTS, "not read")
                                                        if any((r.get("environment") or "not read") == e for r in rows(m, "resources"))) or "none")
        + f"; routes {len(rows(m, 'routes'))}; roles {len(rows(m, 'roles'))}, role list read in "
        f"{sum(1 for o in rows(m, 'organisations') if o.get('role_list') == 'read')} of {len(rows(m, 'organisations'))} organisations; "
        f"two-step sign-in not read in {sum(1 for o in rows(m, 'organisations') if not o.get('two_step'))}; machine access {len(rows(m, 'machine_access'))}",
    ]


def render(m: dict, build: str, said: list[dict] | None = None) -> tuple[str, dict]:
    D = view_data(m, build, said)
    if build != "internal":
        refuse_leak(build, "build", leak_check(m, D))
    title = "Stack map" if build == "external" else f"{m['perimeter']}: stack map"
    lang = m.get("lang", "en")
    parts = {"TITLE": re.sub(r"[<>&]", "", title), "DATA": embed(D), "LANG": lang if LANG.fullmatch(str(lang)) else "en"}
    return re.sub(r"__(TITLE|DATA|LANG)__", lambda k: parts[k.group(1)], PAGE), D   # one pass: model text is never re-scanned


def selftest() -> None:
    import contextlib
    import io
    import os
    import shutil

    n = 0

    def ok(cond, what):
        nonlocal n
        if not cond:
            sys.exit(f"selftest FAILED: {what}")
        n += 1
        print(f"ok   {what}")

    def changed(change) -> dict:
        x = sample()
        change(x)
        return x

    def bad(change, needle, what):
        P = validate(changed(change))
        ok(any(needle in p for p in P), f"refused: {what}")

    def stops(fn) -> str:
        """What a call refuses with, '' when it goes through."""
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn()
        except SystemExit as e:
            return str(e.code) if e.code not in (None, 0) else ""
        return ""

    m = sample()
    ok(validate(m) == [], "the made-up model validates")
    F, S = findings_of(m)
    kinds = {f["kind"] for f in F}
    ok({"said-read", "empty-organisation", "product-split", "shared-organisation", "unmapped-resource", "domain-no-zone", "zone-no-registration",
        "domain-expiry", "single-administrator", "outside-identity", "personal-address", "several-organisations", "billed-no-use", "region-mismatch",
        "connector-write", "unrecognised-service"} <= kinds, "findings computed: sixteen kinds from the made-up model")
    ok([s["result"] for s in S] == ["differs", "agrees"], "said against read: two organisations said, three read; three projects said and read")
    ok(any(f["id"] == "empty-organisation:org-m3" for f in F) and any(f["id"] == "product-split:beta/prov-m" for f in F),
       "the first probe is caught: an empty organisation, and one product's project inside another product's organisation")
    ok(next(f for f in F if f["id"] == "several-organisations:prov-a")["state"] == "wanted so", "a finding answered 'wanted so' is a decision, not a defect")
    ok(next(f for f in F if f["kind"] == "domain-expiry")["severity"] == "high", "a domain 19 days from expiry is high")
    ok(status_of(m["providers"][5]) == "candidate" and status_of(m["providers"][6]) == "said, not read" and status_of(m["providers"][0]) == "in use",
       "nothing is in use unless observed or declared; seen only in mail is a candidate")

    bad(lambda x: x["providers"][0].update(note="token=abcd1234efgh5678ijkl"), "secret", "a value that looks like a secret")
    bad(lambda x: x["sources_read"][4].update(body="Dear customer"), "message never enters", "a body key")
    bad(lambda x: x["providers"][0].update(note="line one\nline two"), "line break", "a line break in a value")
    bad(lambda x: x["providers"][0].update(note="x" * 401), "looks like a message body", "a text long enough to be a message")
    bad(lambda x: x["providers"][0].update(owner_name="someone"), "not part of the schema", "a key outside the schema")
    bad(lambda x: x["providers"][5].update(level="observed"), "does not follow", "a level above what the sources prove")
    bad(lambda x: x["resources"][0].pop("source"), "no source", "an entry with no source")
    bad(lambda x: x["identities"][0].update(verified="01.01.2027"), "YYYY-MM-DD", "a date that is not YYYY-MM-DD")
    bad(lambda x: x["run"].update(bodies_opened=1), "must be 0", "a body opened")
    bad(lambda x: x["sources_read"][4].update(bodies_opened=2), "must be 0", "a mailbox row with bodies opened")
    bad(lambda x: x["connectors"][0].update(writes_made=1), "writes_made must be 0", "a write made through a connector")
    bad(lambda x: x["run"].update(sign_in_or_enumeration_attempts=1), "must be 0", "a sign-in or enumeration attempt")
    bad(lambda x: x["run"].update(identities_in_repository=1), "must be 0", "an identity written to a repository")
    bad(lambda x: x["lookups"].clear(), "third_party_lookups", "a third-party lookup that is counted and not listed")
    bad(lambda x: x["lookups"][0].update(go=""), "no go", "a third-party lookup with no go from the owner")
    bad(lambda x: x["run"].update(unattended=True), "unattended run reads no mailbox", "an unattended run that read a mailbox")
    bad(lambda x: x["organisations"][3].update(inside="read", level="said"), "cannot be 'read'", "an inside read from the owner's word")
    bad(lambda x: x.pop("run"), "no run", "a model with no counted lines")
    bad(lambda x: x["decisions"].append({"finding": "domain-expiry:example.com", "decision": "wanted so", "by": "the owner", "date": "2027-01-01", "why": "x"}),
        "does not become wanted", "a decision on a domain close to expiry")
    ok(not any("@" in f["id"] or "@" in f["what"] or "@" in f["evidence"] for f in F), "no finding names an address: in its id, its sentence or its evidence")
    ok(validate(view_data(m, "repository")) != [], "a reduced model is refused as input")

    secrets = ["owner@example.com", "ops@example.com", "person@mail.example.test", "former@example.test", "acct-0001", "Organisation 1",
               "Organisation M3", "alpha-web", "scratch-store"]
    page_i, Di = render(m, "internal")
    page_r, Dr = render(m, "repository")
    page_x, Dx = render(m, "external")
    ok(all(s in page_i for s in secrets), "internal build: identities, account identifiers and names inside")
    ok(not any(s in page_r for s in secrets) and "example.com" not in page_r and "Provider A" in page_r,
       "repository build: providers and counts; no identity, no address, no account identifier, no organisation or resource name")
    ok(Dr["finding_counts"] == severity_counts(F) and "findings" not in Dr, "repository build: findings counted by severity, no row")
    ok(not any(s in page_x for s in secrets) and not any(p["label"] in page_x for p in m["providers"]) and "Example Group" not in page_x
       and "Product Alpha" not in page_x and "providers" not in Dx, "external build: kinds of provider and open facts only")
    for page in (page_i, page_r, page_x):
        ok("default-src 'none'" in page and not re.search(r"""(src|href)\s*=\s*["']?https?:""", page) and "@import" not in page and "url(" not in page,
           "the page makes no network request: a policy forbids it and nothing in it points elsewhere")
    leaky = copy.deepcopy(Dr)
    leaky["providers"][0]["label"] = "owner@example.com"
    ok(leak_check(m, leaky) != [], "the leak check finds an address slipped into a reduced build")

    # [1] the labels are searched like every other text, and a label names nothing
    bad(lambda x: x.update(labels={"Overview": "admin: owner@example.com acct-0001"}), "labels['Overview']", "[1] a label that carries an address and an account identifier")
    bad(lambda x: (x["organisations"][3].update(label="Harbour Account"), x.update(labels={"Overview": "Harbour Account"})), "repeats an organisation's name",
        "[1] a label that repeats a name of the model")
    bad(lambda x: x.update(labels={"Providers": "Provider A"}), "repeats a provider's name", "[1] a label that repeats a name the external build may not show")
    for build in ("repository", "external"):
        slipped = copy.deepcopy(view_data(m, build))
        slipped["labels"] = {"Overview": "admin: owner@example.com acct-0001"}
        ok({"an address (in labels.Overview)", "an identity (in labels.Overview)", "an account identifier (in labels.Overview)"} <= set(leak_check(m, slipped)),
           f"[1] the leak search reads the labels of the {build} build: an address and an identifier there are found")
    tr = changed(lambda x: x.update(labels={"Overview": "Panoramica", "Providers": "Fornitori"}))
    ok(validate(tr) == [] and "Panoramica" in render(tr, "external")[0], "[1] a translation of a fixed word is accepted and shown")

    # [2] a name inside a sentence, a label or a kind stops a reduced build
    inside = {
        "a sentence of sources_not_read": lambda x: x["sources_not_read"][0].update(why="the zone example.test and the site alpha-web could not be listed"),
        "the perimeter": lambda x: x.update(perimeter="Example Group, home of example.test"),
        "a provider's label": lambda x: x["providers"][1].update(label="Provider A with the site alpha-web"),
        "a product's label": lambda x: x["products"][0].update(label="Product Alpha on scratch-store"),
        "a resource's kind": lambda x: x["resources"][1].update(kind="site under mail.example.com"),
    }
    for where, change in inside.items():
        x = changed(change)
        ok(validate(x) == [] and "name" in stops(lambda: render(x, "repository")) and "nothing written" in stops(lambda: render(x, "repository")),
           f"[2] a domain or a resource named inside {where} stops the repository build")
    ok(leaks_in("served under mail.example.com today", banned_values(m, "repository")) == ["a domain's name"]
       and leaks_in("the api of beta", banned_values(changed(lambda x: x["resources"][1].update(label="api")), "repository")) == [],
       "[2] a domain is found inside any text; a resource name from five characters up, a shorter one as a whole value only")

    # [3] seven kinds of value, eight spellings each: folded on both sides before comparing
    spellings = [
        ("in capitals", lambda v: v.upper()),
        ("with a soft hyphen", lambda v: v[:2] + "\u00ad" + v[2:]),
        ("with a zero-width space", lambda v: v[:3] + "\u200b" + v[3:]),
        ("with spaces between the characters", lambda v: " ".join(v)),
        ("with a no-break space inside", lambda v: v[:2] + "\u00a0" + v[2:]),
        ("percent-encoded", lambda v: "".join(f"%{b:02X}" for b in v.encode("utf-8"))),
        ("in full-width characters", lambda v: "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in v)),
        ("as character references", lambda v: "".join(f"&#{ord(c)};" for c in v)),
    ]
    obf = changed(lambda x: x["connectors"][0].update(signed_in_as="svc-deploy-77"))
    values = [("an identity", "former@example.test", "an identity"), ("an address the model does not list", "someone@elsewhere.test", "an address"),
              ("who a connector is signed in as", "svc-deploy-77", "who a connector is signed in as"), ("an account identifier", "acct-0002", "an account identifier"),
              ("an organisation's name", "Organisation M3", "an organisation's name"), ("a resource's name", "scratch-store", "a resource's name"),
              ("a domain's name", "example.test", "a domain's name")]
    for what, value, found in values:
        missed = []
        for how, spell in spellings:
            D = copy.deepcopy(view_data(obf, "repository"))
            D["not_read"][0]["why"] = "see " + spell(value) + " for it"
            if not any(x.startswith(found) for x in leak_check(obf, D)):
                missed.append(how)
        ok(not missed, f"[3] {what} is found in a reduced build in all eight spellings" + (f" (missed: {', '.join(missed)})" if missed else ""))
    ok(fold("Ow\u00adner\uff20Exam\u200bple.com")[1] == "owner@example.com" and fold("owner%2540example.com")[1] == "owner@example.com"
       and fold("owner (at) example (dot) com")[1] == "owner@example.com", "[3] one folded form: invisible characters, full-width forms, escapes of escapes, spelled-out signs")
    bad(lambda x: x["sources_not_read"][0].update(why="see ow\u00adner for it"), "invisible character", "[3] a format character (a soft hyphen) in any text")
    bad(lambda x: x["providers"][0].update(note="zero\u200bwidth"), "invisible character", "[3] a zero-width space in any text")
    bad(lambda x: x["providers"][0].update(note="owner%40example.com"), "percent-escape", "[3] a percent-escape in any text")
    bad(lambda x: x["providers"][0].update(note="owner\uff20example.com"), "stands in for @", "[3] a full-width @ in any text")
    spaced = changed(lambda x: x["sources_not_read"][0].update(why="ask f o r m e r @ e x a m p l e . t e s t about it"))
    ok(validate(spaced) == [] and "an identity" in stops(lambda: render(spaced, "repository")), "[3] an identity spelled with spaces passes the check and stops the build")

    # [4] every table of a reduced tier goes through the same search
    addr = changed(lambda x: x["providers"][1].update(label="Provider A owner@example.com"))
    for view in ("providers", "matrix", "suppliers", "processors"):
        ok("an address" in stops(lambda: table(addr, view, "repository")), f"[4] --table {view} is refused when a provider's label carries an address")
    nr_ = changed(lambda x: x["sources_not_read"][0].update(why="ask owner@example.com to sign it in"))
    ok("an address" in stops(lambda: table(nr_, "not-read", "repository")), "[4] --table not-read is refused when a reason carries an address")
    reg = changed(lambda x: x["organisations"][4].update(region="eu-central", plan="plan of alpha-web"))
    reg2 = changed(lambda x: (x["region_families"].update({"EU": ["eu-*", "zone of scratch-store"]}), x["organisations"][4].update(region="zone of scratch-store")))
    ok(validate(reg2) == [] and "a resource's name" in stops(lambda: table(reg2, "processors", "repository")),
       "[4] --table processors is refused when a region names a resource: the printed text is searched too")
    ok(not stops(lambda: table(m, "providers", "repository")) and not stops(lambda: table(m, "kinds", "external")) and validate(reg) == [],
       "[4] the tables of the made-up model go through")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        (repo / ".git").mkdir(parents=True)
        ok(in_vcs_tree(repo / "docs" / "stack-map.html") and not in_vcs_tree(Path(tmp) / "internal" / "stack-map.html"),
           "a path inside a repository is recognised: the internal build and the full model are refused there")

    old = json.loads(json.dumps(sample()).replace("2027-01-01", "2026-12-01"))
    old["resources"][6]["organisation"] = "org-m2"           # beta-api was in M2, and moved to M1
    old["providers"] = [p for p in old["providers"] if p["id"] != "prov-x"]
    old["organisations"] = [o for o in old["organisations"] if o["id"] != "org-m3"]
    old["identities"] = [x for x in old["identities"] if x["organisation"] != "org-m3"]
    old["connectors"][1]["organisations"] = ["org-m1", "org-m2"]
    old["sources_not_read"] = old["sources_not_read"][:1]
    ok(validate(old) == [], "the older made-up model validates")
    d, di = diff_md(old, m, False), diff_md(old, m, True).replace("\\", "")
    ok("appeared: provider-x.test" in di and "appeared: Organisation M3" in di and "moved: project beta-api, from Organisation M2 to Organisation M1" in di,
       "diff: what appeared, and what moved between organisations")
    ok("changed severity 1" in d, "diff: a domain that came closer to its expiry changed severity")
    ok(len(compare_said(Index(m), m["said"] + m["said"])) == 2, "said against read: the same statement given twice is compared once")
    ok("former@example.test" not in d and "former@example.test" in di, "diff: identities are rows only with --internal")

    # [5] --diff and --said at the default tier: counts, never a name
    named = ["Organisation M3", "Organisation M2", "beta-api", "example.com", "example.test", "provider-x.test", "Connector", "Provider M", "Product Beta"]
    ok(not any(x in d for x in named) and "## Organisations" in d and "- appeared 1: the rows are in the internal output" in d and "stack diff: appeared" in d,
       "[5] --diff without --internal prints counts: no provider, organisation, resource, domain or connector name")
    sd, sdi = said_md(m, [], False), said_md(m, [], True)
    ok(not any(x in sd for x in named) and "how many organisations a provider holds" in sd and "differs" in sd and "Provider M" in sdi,
       "[5] --said without --internal prints what each statement is about as a kind, and the result: the names only with --internal")

    # [6] every text field is typed: a plain line, bounded, with nothing of a message or a secret in it
    bad(lambda x: x["providers"][0].update(note=["Dear customer,", "your order has shipped"]), "one plain line of text", "[6] a body as a list of lines in note")
    bad(lambda x: x["providers"][0]["seen_in"][0].update(ref=["Your invoice 12", "Welcome aboard"]), "one plain line of text", "[6] a list of subjects in a source reference")
    bad(lambda x: x["sources_not_read"][0].update(why=["line one", "line two"]), "one plain line of text", "[6] a list of lines in why")
    bad(lambda x: x["providers"][0].update(note="Dear customer, " * 14), "looks like a message body", "[6] a one-line body of 210 characters: a sentence holds 200")
    bad(lambda x: x["providers"][0].update(label="Dear customer, thank you for your order. It shipped today and will arrive on Friday morning."), "a label or a reference holds at most 80",
        "[6] a sentence where a label belongs: a short field holds 80")
    bad(lambda x: x["providers"][0]["seen_in"][0].update(ref="x" * 81), "at most 80", "[6] a reference longer than a reference")
    bad(lambda x: x["providers"][0].update(note="one\u2028two"), "line separator", "[6] a line separator character")
    bad(lambda x: x["providers"][0].update(note="one\u2029two"), "paragraph separator", "[6] a paragraph separator character")
    bad(lambda x: x["providers"][5]["seen_in"][0].update(ref="Your invoice for November, Welcome aboard"), "kinds and counts", "[6] subjects in the reference of a mailbox sighting")
    bad(lambda x: x["providers"][0].update(note="Subject: Your invoice for November"), "header of a message", "[6] a subject line in a note")
    bad(lambda x: x["providers"][0].update(note="-----BEGIN PGP PRIVATE KEY BLOCK-----"), "looks like a secret", "[6] a private key header of another kind")
    bad(lambda x: x["providers"][0].update(note="-----BEGIN OPENSSH PRIVATE KEY-----"), "looks like a secret", "[6] a private key header")
    bad(lambda x: x["providers"][0].update(note="reach it at admin:tulip7@db.provider-a.test"), "looks like a secret", "[6] user:password@host with no scheme")
    bad(lambda x: x["providers"][0].update(note="pwd=tulip7"), "looks like a", "[6] pwd= and a short value")
    bad(lambda x: x["providers"][0].update(note="password: tulip"), "looks like a password", "[6] password: and a word")
    bad(lambda x: x["providers"][0].update(note="Authorization header Bearer abcdefgh12345678"), "looks like a secret", "[6] a bearer token")
    bad(lambda x: x["providers"][0].update(note="https://provider-a.test/account/reset?token=abc"), "looks like a sign-in, reset or one-time link", "[6] a reset link")
    bad(lambda x: x["providers"][0].update(note="the code is 493021"), "looks like a one-time code", "[6] a one-time code")
    bad(lambda x: x["organisations"][1].update(provider=["prov-a"]), "short identifier", "[6] a list where an identifier belongs, refused and not a crash")
    ok(validate(changed(lambda x: x["providers"][0].update(note="the code host lists 2026 integrations; see https://provider-a.test/docs"))) == [],
       "[6] a plain sentence with a year and a plain link is accepted")

    # [7] what the file itself shows about the run
    def quiet(x):                                           # an unattended model: nothing but connectors read today
        x["run"].update(unattended=True, mailboxes_read=0, third_party_lookups=0)
        x["sources_read"] = [s for s in x["sources_read"] if s["kind"] == "connector"]
        x["lookups"].clear()
        for p in x["providers"]:
            for s in p["seen_in"]:
                if s["source"] != "connector":
                    s["date"] = "2026-12-01"
        x["identities"][6]["verified"] = x["decisions"][0]["date"] = x["said"][0]["date"] = "2026-12-01"
    ok(validate(changed(quiet)) == [], "[7] an unattended model that read connectors only validates")
    bad(lambda x: (quiet(x), x["providers"][5]["seen_in"][0].update(date="2027-01-01")), "seen in a mailbox on 2027-01-01",
        "[7] unattended, a provider seen in a mailbox today and no mailbox row")
    bad(lambda x: (quiet(x), x["decisions"][0].update(date="2027-01-01")), "an unattended run records none", "[7] unattended, a decision dated today")
    bad(lambda x: (quiet(x), x["sources_read"].append({"source": "repository alpha", "kind": "repository", "date": "2027-01-01"})),
        "the connectors already listed and nothing else", "[7] unattended, a source that is not a connector")
    bad(lambda x: (x["sources_read"][4].update(date="2026-12-31"), x["run"].update(mailboxes_read=0)), "dated 2026-12-31",
        "[7] a mailbox row dated the day before the model")
    bad(lambda x: x["lookups"][0].update(sent="owner@example.com"), "sent must be a domain name", "[7] a third-party lookup whose sent holds an address")
    bad(lambda x: x["lookups"][0].update(go="no"), "go is 'no'", "[7] a third-party lookup whose go is no")
    bad(lambda x: x["lookups"][0].update(go="not given"), "go is 'not given'", "[7] a third-party lookup whose go was not given")
    bad(lambda x: x["sources_read"][4].update(messages=0), "list 0 messages", "[7] a provider seen in a mailbox that listed no message")
    bad(lambda x: x["providers"][0].update(verified="2027-01-02"), "after the date of the model", "[7] a reading dated after the model")
    ok("No check can know whether a body was opened" in __doc__, "[7] the docstring says what no check can know")

    # [9] findings that alarmed by design
    ids = {f["id"] for f in F}
    ok("several-organisations:prov-m" not in ids and "several-organisations:prov-a" in ids,
       "[9] several organisations are not a finding where the owner wants one per product; elsewhere they are")
    ok("billed-no-use:prov-x" in ids and "billed-no-use:prov-x" not in {f["id"] for f in findings_of(changed(lambda x: x["providers"][5].update(recognised="yes")))[0]},
       "[9] billed and not used is not raised once the owner confirmed the service")
    traced = changed(lambda x: x["identities"][6].update(role="owner"))
    ok("single-administrator:org-r1" not in {f["id"] for f in findings_of(traced)[0]}
       and next(o for p in view_data(traced, "internal")["providers"] for o in p["organisations"] if o["id"] == "org-r1")["administrators_read"] == "not read",
       "[9] one traced owner is not a single administrator: the list was not read, and the build says 'not read'")
    ok("single-administrator:org-r1" in {f["id"] for f in findings_of(changed(lambda x: (x["identities"][6].update(role="owner"), x["organisations"][0].update(administrators="read"))))[0]}
       and {"single-administrator:org-a2", "single-administrator:org-m3"} <= ids, "[9] a single administrator is raised where the list was read in full")
    bad(lambda x: x["organisations"][0].update(administrators="read", level="notified", inside="not read"), "administrators cannot be 'read'",
        "[9] a list of administrators 'read' at the level of a trace")
    ok("domain-expiry:example.org" not in ids and "domain-expiry:example.com" in ids,
       "[9] a domain 40 days from its date with automatic renewal read as on is no finding; one with it off is")
    late = findings_of(changed(lambda x: x["domains"][1].update(expiry="2026-12-30")))[0]
    ok(next(f for f in late if f["id"] == "domain-expiry:example.org")["severity"] == "critical", "[9] past its date although automatic renewal is on: critical")
    bad(lambda x: x["domains"][2].update(auto_renew="on", level="said"), "auto_renew cannot be 'on'", "[9] automatic renewal 'on' from the owner's word")
    ok("region-mismatch:org-m2:us-east" in ids and not any(i.startswith("region-mismatch:org-m1") or i.startswith("region-mismatch:org-m3") for i in ids),
       "[9] a region is compared by the family the model declares: eu-central and eu-west are inside EU, us-east is not")
    bad(lambda x: x["organisations"][4].update(region="ap-south"), "is in no family of region_families", "[9] a region the model places in no family")
    byname = findings_of(changed(lambda x: x.pop("region_families")))[0]
    ok(sum(1 for f in byname if f["kind"] == "region-mismatch") == 3, "[9] with no family declared the comparison is by name, and the evidence says so")

    # [10] the perimeter and the identities, as the references now say
    bad(lambda x: x["connectors"][3].update(signed_in_as="person@mail.example.test"), "outside the perimeter is counted", "[10] a connector outside the perimeter with its address")
    bad(lambda x: x["connectors"][3].update(label="Connector Z", organisations=["org-a1"]), "outside the perimeter is counted", "[10] a connector outside the perimeter with its name and what it reaches")
    bad(lambda x: x["connectors"][3].pop("kind"), "kind must be one of", "[10] a connector outside the perimeter with no kind of provider")
    cz = Di["connectors"][3]
    ok(cz["in_perimeter"] == "no" and cz["kind"] == "workspace and mail" and cz["signed_in_as"] == "" and cz["reaches"] == [] and "@" not in json.dumps(cz),
       "[10] a connector outside the perimeter is shown as its provider kind only")
    bad(lambda x: x["identities"][1].update(role="member"), "a member is a person with access", "[10] an identity with the role member")
    ok([x["org"] for x in Di["identities"]] == ["org-r1", "org-a1", "org-a1", "org-a2", "org-m1", "org-m1", "org-m3"] and "held, null, true" in PAGE
       and all(x["role"] in ROLES for x in Di["identities"]),
       "[10] the holders of each account are listed organisation by organisation, in a table that does not sort or filter by address")
    refs = Path(__file__).resolve().parent.parent / "references"
    if (refs / "safe-operation.md").is_file() and (refs / "stack-map.md").is_file() and (refs / "stack-model.md").is_file():
        so, sm, mo = ((refs / f).read_text(encoding="utf-8") for f in ("safe-operation.md", "stack-map.md", "stack-model.md"))
        ok("The one thing an unattended run may write" not in so and "Two things an unattended run may write" in so, "[10] safe-operation: two things an unattended run may write, not one")
        ok("Mode I departs here" in so and "what no check can know" in so.lower(), "[10] safe-operation: the departure on addresses is stated where the rule is, and section 9 says what no check can know")
        ok("not opened, not listed" not in sm and "with the kind of its provider" in sm and "values returned unasked" in sm and "proposals" in sm,
           "[10] stack-map: a connector outside the perimeter is counted with its kind; a snippet returned unasked is not kept; hand-over rows are proposals")
        ok("`member`" not in mo.split("Identity `role`")[1].split("\n")[0].split("never")[0] and "onboarding-ops" in mo and "--restricted" in mo and "auto_renew" in mo
           and "region_families" in mo, "[10] stack-model: no role member, members belong to onboarding-ops; the alias and the new fields are written")
    else:
        ok(True, "[10] the references are not beside this script: their wording is not checked here")

    # [11] the page, the flags, the paths
    ok(PAGE.index('block(sec, "Needs attention")') < PAGE.index('stat(st, num(TOT.providers)') and all(f["providers"] for f in Di["findings"] if f["kind"] == "empty-organisation"),
       "[11] the Overview opens with what needs attention, each finding with its providers beside it")
    ok("Provider" in PAGE[PAGE.index("function overview(sec){"):PAGE.index("function providers(sec){")] and "providers" not in Dx and "findings" not in Dr,
       "[11] provider names beside a finding are in the internal build only; the repository build names providers by kind, the external none")
    ok('[["Id","id","idc"]' in PAGE and ".fit table{min-width:0}" in PAGE, "[11] the Findings table starts with the id and fits its frame")
    mxp = {p["label"]: p["inside"] for p in Di["matrix"]["providers"]}
    ok(len(mxp) == len(m["providers"]) and mxp["Provider H"] == "not read" and mxp["provider-x.test"] == "no organisation read" and mxp["Provider A"] == "read"
       and "not read" in table(m, "matrix", "repository"), "[11] the matrix has a column for every provider, and says 'not read' in words where nothing was read inside")
    ti = table(m, "identities", "internal")
    ok("Organisation H1 | not read |  | not read" in ti.replace("\\", "") and "Organisation M2 | not read" in ti.replace("\\", ""),
       "[11] organisations whose administrators were not read are in the identities view, in words")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "internal"
        work.mkdir()
        src = work / "stack-map.json"
        src.write_text(json.dumps(m), encoding="utf-8")
        (work / "a-folder").mkdir()
        msg = stops(lambda: main([str(src), str(work / "a-folder"), "--internal"]))
        ok("is a folder" in msg and "Traceback" not in msg, "[11] an output path that is a folder is refused in plain words")
        ok(not stops(lambda: main([str(src), str(work / "map.html"), "--restricted"])) and "owner@example.com" in (work / "map.html").read_text(encoding="utf-8"),
           "[11] --restricted is accepted as another word for --internal")
        saidf = work / "said.json"
        saidf.write_text(json.dumps([{"what": "one organisation at Provider A", "provider": "prov-a", "organisations": 1}]), encoding="utf-8")
        ok("--said does not go with --external" in stops(lambda: main([str(src), "--said", str(saidf), "--external"])), "[5] --said with --external is refused, not accepted in silence")
        says = lambda out_: (lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=out_))
        ok(inside_repository(work / "map.html", run=says("true\nfalse\n")) and not inside_repository(work / "map.html", run=says("false\nfalse\n")),
           "[11] where no marker shows, git's own answer decides whether a folder is a repository")
        if shutil.which("git"):                             # a repository named only by GIT_DIR: no marker on disk anywhere near the output
            bare = Path(tmp) / "elsewhere"
            for sub in ("objects", "refs/heads"):
                (bare / sub).mkdir(parents=True)
            (bare / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            keep = {k: os.environ.get(k) for k in ("GIT_DIR", "GIT_WORK_TREE")}
            os.environ["GIT_DIR"] = str(bare)
            os.environ.pop("GIT_WORK_TREE", None)
            try:
                msg = stops(lambda: main([str(src), str(work / "first.html"), "--internal"]))
                wrote = (work / "first.html").exists()
            finally:
                for k, v in keep.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
            ok(not wrote and "repository" in msg, "[11] with GIT_DIR set and no marker on disk, the internal page is not written: git itself is asked first")
        else:
            ok(True, "[11] git is not installed here: the question to git is proven with a stand-in only")

    # the hand-over to onboarding-ops: the typed columns of its Systems tab, in its words
    t = table(m, "systems", "internal")
    head, rows_ = [c.strip() for c in t.splitlines()[0].strip("|").split("|")], [[c.strip() for c in ln.strip("|").split("|")] for ln in t.splitlines()[2:] if ln.startswith("|")]
    ok("Provider A (Organisation 1)" in t.replace("\\", "") and "provider-x.test" not in t.replace("\\", ""),
       "hand-over to onboarding-ops: proposed Systems rows, and no candidate among them")
    ok(head == SYSTEMS_COLUMNS and len(head) == 12 and all(len(r) == 12 for r in rows_),
       "[hand-over] --table systems prints the twelve typed columns of the Systems tab, every cell filled")
    theirs = ("directory", "single sign-on", "mail and files", "chat", "code", "finance", "people records", "password manager", "device management",
              "customer data", "AI tool", "other", TO_FILL)
    ok(all(r[2] in theirs for r in rows_) and all(r[7] == TO_FILL and r[5] == TO_FILL and r[6] == TO_FILL for r in rows_) and SYSTEM_KIND["AI and automation"] == "AI tool"
       and any(r[3] == "owner@example.com" and r[4] == "ops@example.com" for r in rows_) and all(r[3] != "" for r in rows_) and "its owner accepts each" in t,
       "[hand-over] Kind in that tab's words, Data (the highest tier allowed) left to fill, never yes or no; the rows are proposals")
    book = Path(__file__).resolve().parent.parent.parent / "onboarding-ops" / "references" / "register-workbook.md"
    if book.is_file():
        line = next((ln for ln in book.read_text(encoding="utf-8").splitlines() if ln.startswith("| `Systems` |")), "")
        ok([c.strip() for c in line.split("|")[2].split(",")] == SYSTEMS_COLUMNS, "[hand-over] the columns are the ones register-workbook.md of onboarding-ops lists today")
    else:
        ok(True, "[hand-over] onboarding-ops is not installed beside this skill: its column list is not compared here")
    ok("owner@example.com" not in table(m, "providers", "repository") + table(m, "findings", "repository") + table(m, "connectors", "repository"),
       "tables at the repository tier carry counts")
    # environments, containers, roles, machine access, network
    fid = {f["id"]: f for f in F}
    ok(fid["environment-crossing:res-a1-s2/res-a1-d2"]["severity"] == "high" and "environment-crossing:res-a1-s1/res-a1-d2" not in fid,
       "[environments] staging bound to a production data store with personal data is high; production using production is nothing")
    ok(fid["open-non-production:staging.example.com"]["severity"] == "medium" and "open-non-production:www.example.com" not in fid,
       "[network] a staging address with nothing in front of it is a finding; a public production address is not")
    ok(fid["two-step-off:org-a1"]["severity"] == "high" and "two-step-off:org-m1" not in fid,
       "[access] two-step sign-in not required where production runs is high; enforced is nothing; not read is not a finding")
    ok("wide-role:org-m1" in fid and fid["wide-role:org-m1"]["heuristic"] and "wide-role:org-a1" not in fid and "outsider-privileged:org-m1/Admin" in fid,
       "[access] four of five people able to do everything, and an outside account among them; two of five is not a finding")
    ok({"machine-wide:key-a1-deploy", "machine-crossing:key-a1-deploy", "machine-stale:key-a1-deploy", "machine-expiry:key-a1-zones"} <= set(fid)
       and "machine-stale:key-a1-zones" not in fid and fid["machine-expiry:key-a1-zones"]["severity"] == "medium",
       "[access] a key that can do everything, reaches production and staging and sat idle 214 days; a read key expiring in 14 days")
    ok(not any(f["kind"] == "machine-stale" for f in findings_of(changed(lambda x: x["machine_access"][0].pop("last_used")))[0]),
       "[access] last use not read is not called idle")
    bad(lambda x: x["resources"][1].update(environment="prod"), "environment must be one of", "[environments] an environment outside the fixed list")
    bad(lambda x: x["resources"][1].update(uses=["res-nowhere"]), "uses names", "[environments] a binding to a resource that is not in the model")
    bad(lambda x: x["resources"][8].update(exposure="public", level="said"), "exposure cannot be set", "[network] an exposure below level declared")
    bad(lambda x: x["routes"][0].update(resource="res-nowhere"), "a route names the resource", "[network] a route to nothing")
    bad(lambda x: x["routes"].append(dict(x["routes"][0])), "listed twice", "[network] the same host twice")
    bad(lambda x: x["roles"][0].update(grants=["root"]), "grants holds words of a fixed list", "[access] a grant outside the fixed list")
    bad(lambda x: x["roles"][0].update(outsiders=5), "outsiders are counted among people", "[access] more outsiders than people")
    bad(lambda x: x["machine_access"][1].update(reaches=["res-m1-p1"]), "a resource of the same organisation", "[access] a key that reaches another organisation's resource")
    bad(lambda x: x["machine_access"][0].update(kind="password"), "kind must be one of", "[access] a machine identity of no listed kind")
    bad(lambda x: x["machine_access"][0].update(note="token=abcd1234efgh5678ijkl"), "secret", "[access] the value of a key is refused wherever it is typed")
    bad(lambda x: x["organisations"][0].update(two_step="enforced", level="notified", source="mailbox 1"), "two_step cannot be set", "[access] two-step sign-in stated from a trace")
    bad(lambda x: x["organisations"][0].update(role_list="read", level="notified", source="mailbox 1"), "role_list cannot be 'read'", "[access] a role list 'read' from a trace")
    page_in, _ = render(m, "internal")
    page_repo, D_repo = render(m, "repository")
    ok("deploy-everywhere" in page_in and "staging.example.com" in page_in and "Super administrator" in page_in,
       "[builds] the internal build names keys, hosts and roles")
    ok(not any(w in page_repo for w in ("deploy-everywhere", "read-the-zone", "staging.example.com", "alpha-web-staging", "Super administrator", "pipeline secrets"))
       and D_repo["access_counts"]["machine_access"] == 2 and not any(k in D_repo for k in ("machines", "routes", "roles", "links", "containers")),
       "[builds] the repository build holds counts: no key, host, role, resource name or place a key is kept")
    page_out, D_out = render(m, "external")
    ok(not any(k in D_out for k in ("access_counts", "network_counts", "environment_counts", "environments")), "[builds] the external build carries none of it")
    t_env, t_mach = table(m, "environments", "repository"), table(m, "machines", "internal")
    ok("staging" in t_env and "alpha-web-staging" not in t_env and "deploy-everywhere" in t_mach and "idle" in t_mach and "the whole organisation" in t_mach,
       "[tables] environments as counts at the repository tier; machine access by name inside, with what needs attention")
    ok("deploy-everywhere" not in table(m, "machines", "repository") + table(m, "roles", "repository") + table(m, "network", "repository"),
       "[tables] roles, machines and network print counts without --internal")
    t_serv = table(m, "services", "repository")
    ok("Provider A" in t_serv and "Organisation 1" not in t_serv and "finance-ops" in t_serv and "price" in t_serv,
       "[hand-over] --table services: names, kind, billed and status for the cost register of finance-ops; no price is kept here")
    older = changed(lambda x: (x["machine_access"].pop(), x["routes"].pop(), x["resources"][1].update(environment="staging")))
    dm = diff_md(older, m, True)
    ok("read-the-zone" in dm and "staging.example.com" in dm and "environment staging to production" in dm and "read-the-zone" not in diff_md(older, m, False),
       "[diff] a new key, a new route and a changed environment are reported; names only with --internal")
    named = changed(lambda x: (x["resources"][2].update(label="production"), x["resources"][3].update(label="staging")))
    ok(stops(lambda: render(named, "repository")) == "" and "production" in table(named, "environments", "repository"),
       "[builds] a dataset or a project called production or staging does not stop the repository build: a fixed word of the page is not a name")
    ok(any("secret" in p or "key" in p for p in validate(changed(lambda x: x["machine_access"][0].update(label="sk_live_" + "a1B2c3D4" * 4)))),
       "[access] a key pasted where its name belongs is refused")
    wanted = changed(lambda x: x["decisions"].append({"finding": "environment-crossing:res-a1-s2/res-a1-d2", "decision": "wanted so", "by": "the owner",
                                                    "date": x["generated"], "why": "staging reads a masked copy served by the production store"}))
    ok(validate(wanted) == [] and next(f for f in findings_of(wanted)[0] if f["kind"] == "environment-crossing")["state"] == "wanted so",
       "[environments] the owner may answer 'wanted so' to a new finding: its id is a valid reference")
    ok(any(line.startswith("stack map access: environments production 3, staging 1, not read") for line in counted_lines(m)),
       "[self-check] the counted line of environments, roles and machine access")
    ok(not any(ch in json.dumps(sample(), ensure_ascii=False) + PAGE + __doc__ for ch in ("\u2014", "\u2013")), "no em dash and no en dash in the page, the sample or the docstring")
    print(f"selftest: {n} checks passed")


# ---------------------------------------------------------------- command line

def load(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"{what} not found: {safe(path)}")
    except json.JSONDecodeError as e:
        sys.exit(f"{what} is not valid JSON: {safe(path)} ({safe(e)})")
    except (RecursionError, MemoryError):
        sys.exit(f"{what} is nested too deep to read: {safe(path)}")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"{what} cannot be read: {safe(path)} ({safe(e)})")


def stop(src, problems: list[str]) -> None:
    print(f"{len(problems)} problem(s) in {safe(src)}, nothing built:")
    for p in problems:
        print("  " + safe(p, 400))
    sys.exit(1)


def full_model(path: Path, what: str) -> dict:
    if path.is_symlink():
        sys.exit("an input is a symbolic link: it could point at a file that is not the perimeter's. Nothing built")
    if path.is_dir():
        sys.exit(f"{what} is a folder: give the file ({safe(path)})")
    m = load(path, what)
    problems = validate(m)
    if problems:
        stop(path, problems)
    if inside_repository(path):
        sys.exit(f"{what} sits inside a repository (by a marker on disk, or by git's own word, which follows GIT_DIR): it holds identities "
                 "and account identifiers. Move it beside the internal dossier of the perimeter; a repository gets the repository build, "
                 "which holds counts")
    return m


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", nargs="?", help="the stack model, a JSON file beside the internal dossier of the perimeter")
    ap.add_argument("out", nargs="?", help="the page to write (.html), or the reduced model of the same build (.json)")
    ap.add_argument("--out", dest="out_opt", metavar="FILE", help="the same as the second argument")
    ap.add_argument("--check", action="store_true", help="validate only; prints the counted lines of the self-check")
    ap.add_argument("--internal", "--restricted", dest="internal", action="store_true",
                    help="the internal build: everything, identities included; never written inside a repository. --restricted, the word of "
                         "the system page, means the same")
    ap.add_argument("--external", action="store_true", help="the external build: kinds of provider and open facts only")
    ap.add_argument("--table", metavar="VIEW", choices=TABLES, help="print one view as a Markdown table: " + ", ".join(TABLES))
    ap.add_argument("--diff", metavar="OLD_MODEL", help="print what appeared, what went and what moved between organisations since an older model: "
                                                        "counts, and the names only with --internal")
    ap.add_argument("--said", metavar="FILE", help="a JSON list of the owner's statements: compared with what was read; alone it prints the comparison "
                                                   "(the statements and the names only with --internal), with a page or --table findings the differences "
                                                   "become findings. Not with --external")
    ap.add_argument("--sample", action="store_true", help="print a made-up model")
    ap.add_argument("--selftest", action="store_true", help="prove the script on a made-up model")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return
    if a.sample:
        sys.stdout.write(json.dumps(sample(), indent=2, ensure_ascii=False) + "\n")
        return
    if not a.model:
        sys.exit("give the stack model, or --sample, or --selftest")
    if a.internal and a.external:
        sys.exit("--internal and --external exclude each other")
    if a.out and a.out_opt:
        sys.exit("give the output once: as the second argument or with --out")
    if a.said and a.external:
        sys.exit("--said does not go with --external: what the owner said and what was read are not open facts. Without a flag it prints "
                 "what each statement is about and the result; with --internal, the statements and the names")
    out_arg = a.out or a.out_opt
    build = "internal" if a.internal else "external" if a.external else "repository"

    src = Path(a.model).expanduser()
    m = full_model(src, "the stack model")
    said: list[dict] = []
    if a.said:
        sp = Path(a.said).expanduser()
        if sp.is_symlink():
            sys.exit("an input is a symbolic link. Nothing built")
        said = load(sp, "the said file")
        P: list[str] = []
        if not isinstance(said, list) or any(not isinstance(x, dict) for x in said):
            sys.exit("the said file is a JSON list of statements")
        body_walk(said, "said", P)
        secrets_walk(said, "said", P)
        if not P:
            check_said(P, "said", said)
        if P:
            stop(sp, P)

    if a.check:
        print(f"ok   {safe(src)}, perimeter {safe(m['perimeter'], 80)}, state at {m['generated']}")
        for line in counted_lines(m):                       # the three lines of the self-check, to copy as they are
            print(line)
        return
    if a.diff:
        old = full_model(Path(a.diff).expanduser(), "the older model")
        if str(old.get("generated")) > str(m.get("generated")):
            sys.exit("the older model is dated after this one: give the two the other way round")
        if a.external:
            sys.exit("--diff does not go with --external: a change in the structure is not an open fact")
        sys.stdout.write(diff_md(old, m, a.internal))
        return
    if a.table:
        if said:
            m = dict(m, said=rows(m, "said") + said)
        sys.stdout.write(table(m, a.table, build))
        return
    if a.said and not out_arg:
        sys.stdout.write(said_md(m, said, a.internal))
        return
    if not out_arg:
        sys.exit("give the page to write, or --check, --table VIEW, --diff OLD_MODEL, --said FILE")

    out = Path(out_arg).expanduser()
    if out.is_symlink():
        sys.exit("the output path is a symbolic link: nothing written")
    if out.is_dir():
        sys.exit(f"the output path is a folder: give the file to write, such as {safe(out / 'stack-map.html')}. Nothing written")
    if build == "internal" and inside_repository(out):
        sys.exit("the internal build holds identities, administrators and account identifiers: it is never written inside a repository.\n"
                 "This folder is one by a marker on disk, or by git's own word (it follows GIT_DIR and GIT_WORK_TREE where they are set).\n"
                 "Write it beside the internal dossier of the perimeter")
    page, D = render(m, build, said)
    tail = (f"providers {D['totals']['providers']}, organisations {D['totals']['organisations']}, resources {D['totals']['resources']}"
            + ("" if build == "external" else f", domains {D['totals']['domains']}, identities {D['identity_counts']['identities']}, "
               f"connectors {D['totals']['connectors']}, findings open {sum(D['finding_counts'][s] for s in SEVERITIES)}")
            + f", not read {D['totals']['not_read']}")
    as_model = out.suffix.lower() == ".json"
    if as_model and build == "internal":
        sys.exit("the internal model is the stack model itself: a .json output is the reduced model of the repository or the external build")
    keep = {k: v for k, v in D.items() if k not in ("labelKeys", "levelNames", "severityNames")}
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(keep, indent=2, ensure_ascii=False) + "\n" if as_model else page, encoding="utf-8")
    except OSError as e:
        sys.exit(f"the output cannot be written: {safe(out)} ({safe(e)}). Nothing else was changed")
    print(f"ok   {safe(out)}: {build} " + (f"model, {tail}" if as_model else f"build, {tail}, {len(page) // 1024} KB"))


if __name__ == "__main__":
    main()
