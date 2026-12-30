#!/usr/bin/env python3
"""Safety net guard: three hard rules of the Safety net mode, checkable without a network.

  target   Refuse a test target that is not provably a test host. A target is an address or a database
           connection string. It passes only when every host in it is this machine (localhost or a loopback
           address, written literally) or is named exactly in the list of test hosts. It is an allow-list:
           nothing is guessed from a name, no wildcard, no name is resolved. A target that cannot be read
           is refused. A host enters the list only after the owner confirmed the four facts of a test
           environment for it (pentest-ops/references/scope-and-consent.md).
  diff     Scan the added lines of a unified diff, before a pull request, for addresses that should not be
           in code, fixtures, logs or snapshots: hosts in addresses, email domains, IP addresses, and
           credentials written inside an address. Reserved documentation names (example.com, .test,
           .example, .invalid, localhost, the documentation IP ranges) pass; a host that is public on purpose
           is declared with --public. Added binary files (screenshots, snapshots) are listed: they are looked
           at by eye. Secrets are not searched here: that is the scan of security-audit-ops/references/secrets.md.
  text     The same search on every line of plain files: the text of a pull request, a log, a snapshot.
  event    Read a made-up error event (JSON) after the project's scrub, the way it would leave the application,
           and fail if something of the closed list is still in it. The test builds a raw event that holds one
           of each kind, runs the project's scrub on it, writes the result to a file and gives it here.
           Seen by shape, in any text of the event (a text that holds JSON is opened): an email address; a
           phone-like number (a plus sign and 8 to 15 digits, digits grouped by spaces, dashes or brackets,
           or 9 to 15 digits in a row); an address with parameters (anything after ? in an address or a
           path, a key=value after ? or # anywhere);
           a cookie header written as text; a bearer or basic credential; a token in the three-part signed
           shape; a pair of decimal coordinates.
           Seen by the name of the key, when its value is not empty and not a removal mark: cookies; the
           authorisation headers; a key that names a token, a secret, a password, an API key or a session
           identifier; latitude, longitude and coordinates; the content of a request or a response (body,
           payload, form, and data, json, text or content under request or response); the query string; the
           IP address of a client; the user block. A list of two decimal numbers in range is read as coordinates.
           Seen because the test says so: --planted and --planted-file name the made-up values put in the
           raw event (the name, the postal address, the price, the note, the product's own identifier), and
           none may be found anywhere, in any case, percent-encoded or as a number; --empty-key names keys
           that must be absent or empty; --keep names what must still be there (the error type, the version),
           because a scrub that removes everything proves nothing, and an event with no value is refused.
           NOT seen: a name, a postal address, a price or a free-text note that is not on the planted list;
           an identifier inside a path; a phone number written with dots; a token with no known shape
           under a key with a neutral name; a value encoded (base64, compressed) or a number formatted
           another way; anything in a real event that the made-up one does not hold. It proves the scrub
           on the event it is given, not on every event. Values are never printed unless --show is given.

Hosts are masked in the output unless --show is given, so that a private address does not end in a log.
A private test host is never written in the repository: the list comes from a file outside it (--allow-file)
or from a variable of the pipeline (TEST_HOSTS, comma separated).

  python3 safety_net_guard.py target --env DATABASE_URL --env APP_URL [--allow-file <file>] [--allow h1,h2]
  python3 safety_net_guard.py target http://localhost:8080
  git diff <base>...HEAD | python3 safety_net_guard.py diff [--public-file <file>] [--public h1,h2] [--show]
  python3 safety_net_guard.py text <pull request description> [<log> ...] [--public-file <file>]
  python3 safety_net_guard.py event <scrubbed event.json> [...] --planted-file <made-up values, one per line>
          [--empty-key k1,k2] [--keep exception,release] [--allow-path p1,p2] [--marker <text>] [--show]
  python3 safety_net_guard.py --selftest

Exit: 0 nothing refused or found, 1 a target refused, an address found or something left in an event,
2 wrong use. Standard library only."""
import argparse, contextlib, io, ipaddress, json, os, re, sys, urllib.parse

NAME = re.compile(r"^[a-z0-9_]([a-z0-9_-]*[a-z0-9_])?(\.[a-z0-9_]([a-z0-9_-]*[a-z0-9_])?)*$")
RESERVED_NAMES = ("example.com", "example.org", "example.net")
RESERVED_SUFFIXES = (".example", ".test", ".invalid", ".localhost")
DOC_NETS = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")]
PLACEHOLDER = re.compile(r"[$<>{}%*]|^x+$|^(password|pass|secret|changeme|test|dummy|fake)$", re.I)
URL = re.compile(r"[a-z][a-z0-9+.-]*://[^\s\"'<>)\]`,]+", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
KEYVAL = re.compile(r"(?i)(?:^|[;\s])(?:host|hostaddr|server|data source|address|addr|network address)\s*=\s*([^;\s]+)")
QUERY_HOST = re.compile(r"(?i)[?&;]host(?:addr)?=([^&;#]+)")
SETTING = re.compile(r"(?i)(?<![A-Za-z0-9])[A-Za-z0-9_.-]*(?:host|hostname|hostaddr|server|endpoint|data source)[A-Za-z0-9_.-]*\s*[=:]\s*[\"']?([A-Za-z0-9_.\[\]:-]+)")
IPV6 = re.compile(r"(?<![\w:.])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?![\w:.])")


def norm(host):
    return host.strip().strip("[]").rstrip(".").lower()


def ip(host):
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        return None


def this_machine(host):
    a = ip(host)
    return host == "localhost" or bool(a and a.is_loopback)


def valid(host):
    return bool(ip(host) or NAME.match(host))


def mask(host, show=False):
    return host if show or this_machine(host) else f"{host[:1]}***({len(host)} characters)"


def split_authority(auth):
    """(hosts, userinfo) of the part between :// and the path. Several hosts may be separated by commas."""
    auth = auth.split(";")[0]
    user, _, rest = auth.rpartition("@")
    hosts = []
    for part in rest.split(","):
        part = part.strip()
        if not part:
            continue
        if part.startswith("["):
            hosts.append(part[1:].split("]")[0])
        elif part.count(":") > 1:
            hosts.append(part)                      # a bare IPv6 address
        else:
            hosts.append(part.split(":")[0])
    return hosts, user


def hosts_of(target):
    """(hosts, error). An empty list with no error means a file or a memory database on this machine."""
    t = target.strip().strip("\"'")
    if not t:
        return [], "the target is empty"
    if t.lower().startswith("jdbc:"):
        t = t[5:]
    if t == ":memory:":
        return [], None
    hosts = []
    m = re.match(r"^[a-z][a-z0-9+.-]*://([^/?#]*)", t, re.I)
    if m:
        if "\\" in m.group(1):
            return [], "the target has a backslash before its path: parsers disagree on its host"
        hosts, _ = split_authority(m.group(1))
        if m.group(1) and not hosts:
            return [], "the target names no host that can be read"
        for q in QUERY_HOST.findall(t):
            hosts += [h for h in q.split(",") if h and not h.startswith("/")]
        if not hosts and not re.match(r"^(sqlite|file)", t, re.I):
            return [], "the target names no host: the driver would take it from its environment"
    elif KEYVAL.search(t):
        for v in KEYVAL.findall(t):
            v = re.sub(r"(?i)^(tcp|np|lpc):", "", v)
            hosts += [h.split(":")[0] if h.count(":") == 1 else h
                      for h in v.split(",") if h and not h.isdigit() and not h.startswith("/")]
    elif re.match(r"^(\[[0-9a-fA-F:.]+\]|[A-Za-z0-9_.-]+)(:\d+)?$", t) or ip(t):
        hosts, _ = split_authority(t)
    elif re.match(r"^(sqlite|file):", t, re.I):
        return [], None
    else:
        return [], "the target cannot be read as an address or a connection string"
    hosts = [norm(h) for h in hosts]
    bad = [h for h in hosts if not valid(h)]
    if bad:
        return [], "the target holds a host that is not a literal name or address"
    return hosts, None


def read_list(inline, path, env=None):
    """Exact host names and addresses. A wildcard, a path or a port is a mistake, and stops the run."""
    raw = []
    for chunk in inline or []:
        raw += chunk.split(",")
    if env and os.environ.get(env):
        raw += os.environ[env].split(",")
    if path:
        with open(path, encoding="utf-8") as f:
            raw += [line.split("#")[0] for line in f]
    out = set()
    for entry in raw:
        entry = entry.strip()
        if not entry:
            continue
        host = norm(entry)
        if not valid(host):
            print(f"wrong use: an entry of the list is not an exact host name or address "
                  f"(no wildcard, no scheme, no port, no path): entry {len(out) + 1}", file=sys.stderr)
            sys.exit(2)
        out.add(host)
    return out


def verdict(host, allow):
    if this_machine(host):
        return True, "this machine"
    if host in allow:
        return True, "on the list of test hosts"
    return False, "not on the list of test hosts"


def check_targets(targets, allow, show=False, out=print):
    """targets: (label, value). The value is never printed: it may hold credentials."""
    refused = 0
    for label, value in targets:
        hosts, err = hosts_of(value)
        if err:
            refused += 1
            out(f"refused: {label}: {err}")
            continue
        if not hosts:
            out(f"ok: {label}: a file or a memory database on this machine")
            continue
        bad = [h for h in hosts if not verdict(h, allow)[0]]
        if bad:
            refused += 1
            out(f"refused: {label}: {', '.join(mask(h, show) for h in bad)} is not on the list of test hosts")
        else:
            out(f"ok: {label}: {', '.join(f'{mask(h, show)} ({verdict(h, allow)[1]})' for h in hosts)}")
    out(f"targets: {len(targets)} | allowed {len(targets) - refused} | refused {refused} (must be 0)")
    return refused


def harmless(host, public):
    if this_machine(host) or host in public:
        return True
    a = ip(host)
    if a:
        return a.is_unspecified or any(a in n for n in DOC_NETS if n.version == a.version)
    return host in RESERVED_NAMES or host.endswith(tuple("." + n for n in RESERVED_NAMES)) or host.endswith(RESERVED_SUFFIXES)


def scan_line(text, public):
    """(kind, host) for every address in one added line that is neither reserved nor declared public."""
    found, rest = [], text
    for m in URL.finditer(text):
        rest = rest.replace(m.group(0), " ")
        am = re.match(r"^[a-z][a-z0-9+.-]*://([^/?#]*)", m.group(0), re.I)
        hosts, user = split_authority(am.group(1))
        hosts = [norm(h) for h in hosts if valid(norm(h))]
        password = user.partition(":")[2]
        if password and not PLACEHOLDER.search(password) and not all(this_machine(h) for h in hosts):
            found.append(("credentials in an address", hosts[0] if hosts else "?"))
        found += [("host in an address", h) for h in hosts if not harmless(h, public)]
    for m in EMAIL.finditer(rest):
        rest = rest.replace(m.group(0), " ")
        if not harmless(norm(m.group(1)), public):
            found.append(("email address", norm(m.group(1))))
    for m in IPV4.finditer(rest):
        a = ip(m.group(0))
        if a and not harmless(m.group(0), public):
            found.append(("IP address", m.group(0)))
    for m in IPV6.finditer(rest):
        a = ip(m.group(0))
        if a and not harmless(m.group(0), public) and ("IP address", m.group(0)) not in found:
            found.append(("IP address", m.group(0)))
    for m in SETTING.finditer(rest):
        h = norm(m.group(1).split(":")[0] if m.group(1).count(":") == 1 else m.group(1))
        if "." in h and not ip(h) and valid(h) and not harmless(h, public) and ("host in a setting", h) not in found:
            found.append(("host in a setting", h))
    return found


def scan_diff(lines, public, show=False, out=print):
    """Reads a unified diff. Returns (findings, binary files added or changed)."""
    path, line_no, added, findings, binaries, pending = "?", 0, 0, 0, [], None
    old_left = new_left = 0                          # lines still expected in the current hunk
    for raw in lines:
        raw = raw.rstrip("\n")
        if old_left > 0 or new_left > 0:             # inside a hunk: the first character decides
            if raw.startswith("+"):
                new_left -= 1
                added += 1
                for kind, host in scan_line(raw[1:], public):
                    findings += 1
                    out(f"{path}:{line_no}: {kind}: {mask(host, show)}")
                line_no += 1
            elif raw.startswith("-"):
                old_left -= 1
            elif not raw.startswith("\\"):
                old_left -= 1
                new_left -= 1
                line_no += 1
            continue
        if raw.startswith("diff --git "):
            pending = raw.split(" b/", 1)[1] if " b/" in raw else None
        elif raw.startswith("+++ "):
            path = raw[6:] if raw.startswith("+++ b/") else raw[4:]
        elif raw.startswith("Binary files ") or raw == "GIT binary patch":
            m = re.search(r" and b/(.+) differ$", raw)
            name = m.group(1) if m else (pending if raw == "GIT binary patch" else None)
            if name and name not in binaries:
                binaries.append(name)
        elif raw.startswith("@@"):
            m = re.match(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", raw)
            if m:
                old_left = int(m.group(1)) if m.group(1) is not None else 1
                line_no = int(m.group(2))
                new_left = int(m.group(3)) if m.group(3) is not None else 1
    for name in binaries:
        out(f"binary, look at it by eye: {name}")
    out(f"diff: added lines {added} | addresses to remove or declare public {findings} (must be 0) | "
        f"binary files to look at by eye {len(binaries)}")
    return findings, binaries


def scan_text(named_lines, public, show=False, out=print):
    """named_lines: (file name, its lines). Every line is scanned. Returns the number of findings."""
    total, findings = 0, 0
    for name, lines in named_lines:
        for n, raw in enumerate(lines, 1):
            total += 1
            for kind, host in scan_line(raw.rstrip("\n"), public):
                findings += 1
                out(f"{name}:{n}: {kind}: {mask(host, show)}")
    out(f"text: lines {total} | addresses to remove or declare public {findings} (must be 0)")
    return findings


# --- event: what is left in a made-up error event after the project's scrub ---------------------------------
REMOVED = re.compile(r"^\W*(?:filtered|redacted|removed|scrubbed|masked|hidden|omitted)?\W*$", re.I)
NOT_A_PHONE = re.compile(r"(?i)[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"            # an identifier, UUID shape
                         r"|\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:[.,]\d+)?)?)?(?:Z|[+-]\d{2}:?\d{2})?"  # a date, a time
                         r"|\b(?=[0-9a-f]*[a-f])[0-9a-f]{12,}\b")                                           # a hash
PHONE = re.compile(r"(?<![\w.])\+?\(?\d[\d ().-]{5,}\d(?!\w)")
TIME_KEY = re.compile(r"^(timestamp|time|ts|date|datetime|received|.*_(at|time|timestamp))$")
COORD_PAIR = re.compile(r"(?<![\d.])(-?\d{1,3}\.\d{3,})\s*[,; ]\s*(-?\d{1,3}\.\d{3,})(?![\d.])")
WITH_PARAMS = re.compile(r"(?:[a-z][a-z0-9+.-]*://|(?<![\w.])/)[^\s\"'<>?#]*(?:\?[^\s\"'<>#]|(?:\?[^\s\"'<>#]*)?#[^\s\"'<>]*=)"
                         r"|\?[^\s\"'<>#=&]+=|^#[^\s\"'<>=]+=", re.I)
COOKIE_TEXT = re.compile(r"(?i)\b(?:set-)?cookie\s*[:=]\s*[^\s=;,]+=[^\s;,]")
CREDENTIAL = re.compile(r"(?i)\b(?:bearer|basic)\s+(?=[A-Za-z0-9._~+/=-]*[0-9+/=])[A-Za-z0-9._~+/=-]{12,}")
SIGNED_TOKEN = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*")
KEY_KINDS = [
    ("cookie", re.compile(r"^(set_)?cookies?$")),
    ("authorisation header", re.compile(r"^(proxy_)?authori[sz]ation$")),
    ("token or secret", re.compile(r"token|secret|passw(or)?d|passphrase|api_?key|session_?id|csrf|xsrf|credential")),
    ("coordinates", re.compile(r"^(lat|latitude|lng|lon|longitude|latlng|lat_lng|lat_lon|coords?|coordinates|geo|geolocation)$")),
    ("content of a request or a response", re.compile(r"^(body|(request|response|req|res|raw|post)_(body|data)|payload|form|form_data)$")),
    ("parameters of an address", re.compile(r"^(query_string|querystring|query_params|search_params|url_params)$")),
    ("IP address of a client", re.compile(r"^(ip|ip_address|ipaddress|remote_addr|remote_address|client_ip|x_forwarded_for|x_real_ip)$")),
    ("data about a person", re.compile(r"^users?$")),
]
UNDER_A_REQUEST = {"data": 4, "json": 4, "text": 4, "content": 4, "query": 5, "params": 5, "search": 5}   # index in KEY_KINDS


def key_name(key):
    return re.sub(r"[\s-]+", "_", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key))).lower()


def removed(value, markers=()):
    """True when a value carries nothing: absent, empty, a yes or no, or a removal mark."""
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, str):
        v = value.strip()
        return bool(REMOVED.match(v)) or v.lower() in markers
    if isinstance(value, dict):
        return all(removed(x, markers) for x in value.values())
    if isinstance(value, list):
        return all(removed(x, markers) for x in value)
    return False


def kind_of_key(key, parent):
    k = key_name(key)
    if parent in ("request", "response", "req", "res") and k in UNDER_A_REQUEST:
        return KEY_KINDS[UNDER_A_REQUEST[k]][0]
    for kind, rx in KEY_KINDS:
        if rx.search(k):
            return kind
    return None


def in_text(text, key=""):
    """The kinds seen by shape in one text. An address, a date or a hash is not read as a phone number."""
    kinds = []
    plain = urllib.parse.unquote(text)
    if EMAIL.search(text) or EMAIL.search(plain):
        kinds.append("email address")
    if WITH_PARAMS.search(text):
        kinds.append("address with parameters")
    if COOKIE_TEXT.search(text):
        kinds.append("cookie")
    if CREDENTIAL.search(text) or SIGNED_TOKEN.search(text):
        kinds.append("token or secret")
    for m in COORD_PAIR.finditer(text):
        a, b = abs(float(m.group(1))), abs(float(m.group(2)))
        if (a <= 90 and b <= 180) or (a <= 180 and b <= 90):
            kinds.append("coordinates")
            break
    rest = COORD_PAIR.sub(" ", NOT_A_PHONE.sub(" ", text))
    for m in PHONE.finditer(rest):
        c = m.group(0)
        digits = sum(ch.isdigit() for ch in c)
        marks = {ch for ch in c if not ch.isdigit()}
        if c.startswith("+"):
            hit = 8 <= digits <= 15
        elif not marks:
            hit = 9 <= digits <= 15 and not TIME_KEY.match(key_name(key))
        else:
            hit = 8 <= digits <= 15 and "." not in marks      # with a dot: a version or a decimal number
        if hit:
            kinds.append("phone-like number")
            break
    return kinds


def scan_event(doc, planted=(), empty_keys=(), allow=(), markers=(), keep=()):
    """One event after the scrub. Returns (findings, values read, findings skipped as declared).
    A finding is (path, kind, value). planted: the made-up values of the raw event, as texts."""
    planted_low = [p.lower() for p in planted]
    planted_num = {}
    for i, p in enumerate(planted):
        try:
            planted_num[float(p.replace(",", "."))] = i
        except ValueError:
            pass
    empty = {key_name(k) for k in empty_keys}
    marks = tuple(m.lower() for m in markers)
    found, state = [], {"read": 0, "skipped": 0}

    def add(path, kind, value):
        flat = re.sub(r"\[\d+\]", "", path)
        if any(flat == a or flat.startswith(a + ".") for a in allow):
            state["skipped"] += 1
        elif (path, kind) not in [(p, k) for p, k, _ in found]:
            found.append((path, kind, value))

    def planted_in(text, path):
        low, plain = text.lower(), urllib.parse.unquote(text).lower()
        for i, p in enumerate(planted_low):
            if p in low or p in plain:
                add(path, f"planted value {i + 1}", text)

    def leaf(value, path, key, forced, depth):
        if isinstance(value, bool) or value is None:
            return
        state["read"] += 1
        if isinstance(value, (int, float)):
            if forced and forced != "token or secret":               # a count of tokens is not a token
                add(path, forced, value)
            if float(value) in planted_num:
                add(path, f"planted value {planted_num[float(value)] + 1}", value)
            return
        text = str(value)
        if forced and not removed(text, marks):
            add(path, forced, text)
        planted_in(text, path)
        for kind in in_text(text, key):
            add(path, kind, text)
        if depth < 3 and text.lstrip()[:1] in ("{", "["):           # a text that holds JSON: a body kept as a string
            try:
                walk(json.loads(text), path + "<json>", key, forced, depth + 1)
            except ValueError:
                pass

    def walk(value, path, key, forced, depth=0):
        if isinstance(value, dict):
            named = value.get("name") if isinstance(value.get("name"), str) and "value" in value else None
            for k, v in value.items():
                sub = f"{path}.{k}" if path else str(k)
                planted_in(str(k), sub)
                if EMAIL.search(str(k)):
                    add(sub, "email address", str(k))
                kind = forced or kind_of_key(k, key_name(key))
                if named and k == "value":                           # {"name": "Cookie", "value": "..."}
                    kind = kind or kind_of_key(named, "")
                if key_name(k) in empty and not removed(v, marks):
                    add(sub, "key that must be empty", v)
                walk(v, sub, k, kind, depth)
        elif isinstance(value, list):
            if (len(value) == 2 and all(isinstance(x, float) for x in value) and not forced
                    and all(len(repr(x).split(".")[-1]) >= 3 for x in value)
                    and ((abs(value[0]) <= 90 and abs(value[1]) <= 180) or (abs(value[0]) <= 180 and abs(value[1]) <= 90))):
                forced = "coordinates"
            if len(value) == 2 and isinstance(value[0], str) and isinstance(value[1], str) and not forced:
                forced = kind_of_key(value[0], "")                   # a header kept as ["Cookie", "..."]
                if forced:
                    leaf(value[1], f"{path}[1]", value[0], forced, depth)
                    return
            for i, v in enumerate(value):
                walk(v, f"{path}[{i}]", key, forced, depth)
        else:
            leaf(value, path, key, forced, depth)

    walk(doc, "", "", None)
    for want in keep:
        node = doc
        for part in want.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if removed(node, marks):
            found.append((want, "missing: it must be kept", ""))
    if state["read"] == 0:
        found.append(("(whole event)", "the event holds no value: a scrub that removes everything proves nothing", ""))
    return found, state["read"], state["skipped"]


def scan_events(named_docs, planted=(), empty_keys=(), allow=(), markers=(), keep=(), show=False, out=print):
    """named_docs: (file name, parsed JSON). A list at the top is a list of events. Returns the number of findings."""
    total, read, skipped = 0, 0, 0
    for name, doc in named_docs:
        events = doc if isinstance(doc, list) and all(isinstance(e, dict) for e in doc) and doc else [doc]
        for n, event in enumerate(events):
            label = name if len(events) == 1 else f"{name}[{n}]"
            found, r, s = scan_event(event, planted, empty_keys, allow, markers, keep)
            read, skipped, total = read + r, skipped + s, total + len(found)
            for path, kind, value in found:
                out(f"{label}: {path}: {kind}" + (f": {str(value)[:60]!r}" if show and value != "" else ""))
    out(f"event: files {len(named_docs)} | values read {read} | left after the scrub {total} (must be 0) | "
        f"planted values looked for {len(planted)} | findings on declared paths, skipped {skipped}")
    if not planted:
        out("not looked for: a name, a postal address, a price, a note or an identifier of the product in free text "
            "(name the made-up values with --planted-file)")
    return total


def selftest():
    checks, quiet = [], (lambda *_: None)
    def ok(what, cond):
        checks.append((what, bool(cond)))
    def refused(value, allow=()):
        return check_targets([("t", value)], set(allow), out=quiet) == 1
    ok("localhost address passes", not refused("http://localhost:8080/api"))
    ok("loopback address passes", not refused("http://127.0.0.1:3000"))
    ok("IPv6 loopback passes", not refused("http://[::1]:3000/"))
    ok("unlisted host is refused", refused("https://app.example.com"))
    ok("a host named staging is refused: a name opens nothing", refused("https://staging.app.example.com"))
    ok("listed host passes", not refused("https://stage.app.test/x", ["stage.app.test"]))
    ok("the list is exact: a subdomain of a listed host is refused", refused("https://a.stage.app.test", ["stage.app.test"]))
    ok("a host that only starts like localhost is refused", refused("http://localhost.example.com"))
    ok("a decimal form of loopback is refused: not literal", refused("http://2130706433/"))
    ok("connection string on this machine passes", not refused("postgres://u:p@localhost:5432/app_test"))
    ok("connection string elsewhere is refused", refused("postgres://u:p@db.internal.example:5432/app"))
    ok("a password holding @ does not hide the host", refused("postgres://u:p@ss@db.example.com/app"))
    ok("several hosts: one unlisted refuses all", refused("postgres://u:p@localhost,db.example.com/app"))
    ok("host given in the query is read", refused("postgresql:///app?host=db.example.com"))
    ok("key and value form is read", refused("host=db.example.com port=5432 dbname=app"))
    ok("key and value form on this machine passes", not refused("host=127.0.0.1 port=5432 dbname=app_test"))
    ok("server form with port is read", refused("Server=tcp:db.example.com,1433;Database=app"))
    ok("jdbc form is read", refused("jdbc:postgresql://db.example.com:5432/app"))
    ok("file database passes", not refused("sqlite:///tmp/test.db"))
    ok("memory database passes", not refused(":memory:"))
    ok("a target that cannot be read is refused", refused("some words that are no address"))
    ok("an empty target is refused", refused(""))
    ok("a host with a placeholder is refused", refused("https://${HOST}/api"))
    ok("user name that looks like this machine does not open another host", refused("http://localhost@app.example.com/"))
    ok("an address with only user information is refused", refused("http://user:pw@/x"))
    ok("a database address with no host is refused: the driver would read its environment", refused("postgresql:///app"))
    ok("a bare scheme is refused", refused("redis://"))
    ok("a file database with no host still passes", not refused("sqlite:///tmp/app_test.db"))
    ok("a backslash before the path is refused", refused("http://evil.example.org\\@localhost/"))
    ok("a host in a setting is found", scan_line("DB_HOST=db.corp.internal", set()) == [("host in a setting", "db.corp.internal")])
    ok("a host in a key and value string is found", ("host in a setting", "db.corp.internal") in scan_line("host=db.corp.internal port=5432", set()))
    ok("a setting on this machine is not flagged", scan_line("DB_HOST=localhost", set()) == [])
    ok("a bare IPv6 address is found", any(k == "IP address" for k, _ in scan_line("listen on 2a00:1450:4001:81b::200e today", set())))
    lines = []
    check_targets([("DATABASE_URL", "postgres://user:hunter2@db.private.example.com/app")], set(), out=lines.append)
    ok("the value and the host are not printed", not any("hunter2" in l or "db.private" in l for l in lines))
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            read_list(["*.app.test"], None)
        ok("a wildcard in the list stops the run", False)
    except SystemExit as e:
        ok("a wildcard in the list stops the run, as wrong use", e.code == 2)
    ok("list entries are normalised", read_list(["Stage.App.Test., 10.0.0.5"], None) == {"stage.app.test", "10.0.0.5"})

    def kinds(text, public=()):
        return sorted(k for k, _ in scan_line(text, set(public)))
    ok("reserved names pass", kinds('fetch("https://api.example.com/v1"); mail("ada@example.org")') == [])
    ok("reserved suffix passes", kinds("base = 'http://app.test:8080'") == [])
    ok("documentation addresses pass", kinds("ip = '192.0.2.10' or '203.0.113.7' or '127.0.0.1' or '0.0.0.0'") == [])
    ok("a real host is found", kinds('const base = "https://intranet.corp.internal/api"') == ["host in an address"])
    ok("a host declared public passes", kinds('xmlns="http://www.w3.org/2000/svg"', ["www.w3.org"]) == [])
    ok("an email on a real domain is found", kinds("owner: jane.doe@corp.internal") == ["email address"])
    ok("a private address is found", kinds("DB_HOST=10.20.30.40") == ["IP address"])
    ok("a public address is found", kinds("upstream 8.8.8.8;") == ["IP address"])
    ok("credentials in an address are found",
       kinds("url = 'postgres://app:S3cr3tPw@db.corp.internal/app'") == ["credentials in an address", "host in an address"])
    ok("credentials on this machine pass", kinds("url = 'postgres://app:localpw@localhost/app_test'") == [])
    ok("a placeholder password passes", kinds("url = 'postgres://app:${DB_PASSWORD}@db.example.com/app'") == [])
    ok("an address with a variable host is skipped", kinds("fetch(`https://${host}/api`)") == [])
    diff = """diff --git a/tests/api.test.js b/tests/api.test.js
--- a/tests/api.test.js
+++ b/tests/api.test.js
@@ -1,2 +10,4 @@
 const a = 1;
-const base = "https://old.corp.internal";
+const base = "https://new.corp.internal";
+const who = "person@example.com";
 const b = 2;
diff --git a/tests/shots/home.png b/tests/shots/home.png
new file mode 100644
Binary files /dev/null and b/tests/shots/home.png differ
diff --git a/tests/shots/gone.png b/tests/shots/gone.png
deleted file mode 100644
Binary files a/tests/shots/gone.png and /dev/null differ
""".splitlines()
    lines = []
    found, binaries = scan_diff(diff, set(), out=lines.append)
    ok("only added lines are scanned", found == 1)
    ok("the finding carries file and line", lines[0].startswith("tests/api.test.js:11: host in an address"))
    ok("the host is masked", "corp.internal" not in "\n".join(lines))
    ok("an added binary file is listed, a deleted one is not", binaries == ["tests/shots/home.png"])
    shown = []
    scan_diff(diff, set(), show=True, out=shown.append)
    ok("--show prints the host", "new.corp.internal" in shown[0])
    ok("a clean diff finds nothing", scan_diff(["+++ b/a.js", "@@ -0,0 +1 @@", "+const x = 1;"], set(), out=quiet)[0] == 0)
    tricky = ["--- a/notes.md", "+++ b/notes.md", "@@ -1,2 +1,3 @@", " first", "--- old rule", "+++ see https://wiki.corp.internal/x",
              "+plain", "--- a/next.md", "+++ b/next.md", "@@ -0,0 +1 @@", "+mail ops@corp.internal"]
    lines = []
    found, _ = scan_diff(tricky, set(), out=lines.append)
    ok("an added line that starts like a file header is still scanned", found == 2 and lines[0].startswith("notes.md:2: host in an address"))
    ok("the next file is read after the hunk ends", lines[1].startswith("next.md:1: email address"))

    body = ["Protects the totals.", "Tested against https://app.corp.internal/login as person@example.com."]
    lines = []
    ok("plain text is scanned line by line", scan_text([("pr.md", body)], set(), out=lines.append) == 1)
    ok("the text finding carries file and line", lines[0].startswith("pr.md:2: host in an address"))

    def left(event, **kw):
        return sorted({k for _, k, _ in scan_event(event, **kw)[0]})
    clean = {"event_id": "9f1c2b7a4d3e4f5a8b6c7d8e9f0a1b2c", "timestamp": 1767052800.5, "received": "2026-12-30T10:00:00Z",
             "release": "app@1.4.2+3f2a9c1", "environment": "production", "tags": {"route": "/items/[id]"},
             "exception": {"values": [{"type": "TypeError", "value": "Cannot read properties of undefined (reading 'total')",
                                       "stacktrace": {"frames": [{"filename": "app:///assets/index.js", "lineno": 120, "colno": 14}]}}]},
             "request": {"url": "https://app.example.com/items/[id]", "method": "GET",
                         "headers": {"Cookie": "[Filtered]", "Authorization": "", "Accept": "application/json"}, "data": None},
             "breadcrumbs": [{"category": "navigation", "message": "/items/[id]", "timestamp": 1767052799},
                             {"category": "fetch", "data": {"url": "/api/items", "status_code": 500}}],
             "usage": {"max_tokens": 1000}, "user": {}}
    ok("a scrubbed event passes", left(clean) == [])
    ok("an email is found, reserved domain or not", left({"m": "mail from person@example.com failed"}) == ["email address"])
    ok("a percent-encoded email is found", left({"m": "next=ada%40example.com"}) == ["email address"])
    ok("a phone number with a plus sign is found", left({"m": "call +41 79 555 01 23 now"}) == ["phone-like number"])
    ok("a phone number in groups is found", left({"m": "tel (555) 010-4477"}) == ["phone-like number"])
    ok("a long run of digits is found", left({"m": "invalid 0795550123"}) == ["phone-like number"])
    ok("a date, a version, a hash and an identifier are not phone numbers",
       left({"a": "2026-12-30T10:00:00+01:00", "b": "120.0.6099.109", "c": "3f2a9c1d5e6f7a8b9c0d", "d": "550e8400-e29b-41d4-a716-446655440000"}) == [])
    ok("digits under a time key are a time", left({"timestamp": "1767052800123"}) == [])
    ok("an address with parameters is found", left({"url": "https://app.example.com/search?q=x"}) == ["address with parameters"])
    ok("a path with parameters is found", left({"m": "GET /search?q=x failed"}) == ["address with parameters"])
    ok("a key and value after # is found", left({"url": "https://app.example.com/cb#state=abc"}) == ["address with parameters"])
    ok("a relative address with parameters is found", left({"m": "GET api/items?owner=x"}) == ["address with parameters"])
    ok("a question mark in a sentence is not an address", left({"m": "what?now", "n": "a ? b : c", "o": "x ?? y"}) == [])
    ok("a version with a dash is not a phone number", left({"os": "linux-x64 5.15.0-1052"}) == [])
    ok("an address without parameters passes", left({"url": "https://app.example.com/items/[id]#top"}) == [])
    ok("a cookie header is found by its key", left({"request": {"headers": {"Cookie": "sid=abc123"}}}) == ["cookie"])
    ok("a cookie written as text is found", left({"m": "sent Cookie: sid=abc123"}) == ["cookie"])
    ok("an authorisation header is found", left({"headers": {"Authorization": "Negotiate abc"}}) == ["authorisation header"])
    ok("a header kept as a pair is found", left({"headers": [["Accept", "text/html"], ["Set-Cookie", "sid=abc123"]]}) == ["cookie"])
    ok("a header kept as name and value is found", left({"headers": [{"name": "Cookie", "value": "sid=abc123"}]}) == ["cookie"])
    ok("a bearer credential in a text is found", left({"m": "header was Bearer abcDEF123456xyz"}) == ["token or secret"])
    ok("the words bearer authentication are not a credential", left({"m": "use bearer authentication"}) == [])
    ok("a signed token is found by its shape", left({"m": "got eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhZGEifQ.c2lnbmF0dXJl"}) == ["token or secret"])
    ok("a token is found by the name of its key", left({"context": {"apiKey": "k_made_up_1"}}) == ["token or secret"])
    ok("a count of tokens is not a token", left({"usage": {"max_tokens": 1000}}) == [])
    ok("coordinates are found by key", left({"place": {"lat": 47.3769, "lng": 8.5417}}) == ["coordinates"])
    ok("coordinates are found as a pair in a text", left({"m": "centre 47.376900, 8.541700"}) == ["coordinates"])
    ok("a list of two decimals in range is read as coordinates", left({"centre": [8.5417, 47.3769]}) == ["coordinates"])
    ok("a request body is found", left({"request": {"data": {"amount": 10}}}) == ["content of a request or a response"])
    ok("a response body is found", left({"response_body": "ok done"}) == ["content of a request or a response"])
    ok("data outside a request is not a body", left({"breadcrumbs": [{"data": {"status_code": 500}}]}) == [])
    ok("a query string is found by key", left({"request": {"query_string": "page=2"}}) == ["parameters of an address"])
    ok("a client address is found by key", left({"context": {"ip_address": "203.0.113.7"}}) == ["IP address of a client"])
    ok("a user block is found", left({"user": {"id": 42}}) == ["data about a person"])
    ok("a removal mark is empty", left({"request": {"headers": {"cookie": "[Filtered]"}, "data": "***"}, "user": {"id": None}, "x": "ok"}) == [])
    ok("the project's own mark is empty when declared", left({"x": "ok", "user": "tolto"}, markers=["tolto"]) == [])
    ok("a body kept as a text is opened", "email address" in left({"extra": "{\"contact\": \"person@example.com\"}"}))
    ok("a planted name is found in free text", left({"m": "no deal for Person Example today"}, planted=["person example"]) == ["planted value 1"])
    ok("a planted value is found percent-encoded", left({"m": "/x/Person%20Example"}, planted=["Person Example"]) == ["planted value 1"])
    ok("a planted price is found as a number", left({"extra": {"v": 1250000}}, planted=["Main Street", "1250000"]) == ["planted value 2"])
    ok("a planted value is found in a key", left({"Person Example": 1}, planted=["Person Example"]) == ["planted value 1"])
    ok("without the planted list a name is not seen", left({"m": "no deal for Person Example today"}) == [])
    ok("a key that must be empty is found", left({"extra": {"recordId": "R-17"}}, empty_keys=["record_id"]) == ["key that must be empty"])
    ok("what must be kept and is gone is found", left({"x": "ok"}, keep=["exception.type"]) == ["missing: it must be kept"])
    ok("what must be kept and is there passes", left({"exception": {"type": "TypeError"}}, keep=["exception.type"]) == [])
    ok("an event with no value is refused", len(left({"user": {}, "request": None})) == 1)
    found, _, skipped = scan_event({"user": {"role": "editor", "id": 42}}, allow=["user.role"])
    ok("a declared path is skipped and counted", [p for p, _, _ in found] == ["user.id"] and skipped == 1)
    lines = []
    n = scan_events([("e.json", [{"m": "person@example.com"}, clean])], out=lines.append)
    ok("a list of events is read one by one", n == 1 and lines[0] == "e.json[0]: m: email address")
    ok("the value is not printed", not any("ada@" in l for l in lines))
    ok("the last line counts, and says what was not looked for", lines[-2].startswith("event: files 1 |") and lines[-1].startswith("not looked for"))
    shown = []
    scan_events([("e.json", {"m": "person@example.com"})], show=True, out=shown.append)
    ok("--show prints the value", "person@example.com" in shown[0])

    failed = [what for what, good in checks if not good]
    for what in failed:
        print("selftest FAILED: " + what)
    if failed:
        return 1
    print(f"selftest: {len(checks)} checks passed")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Safety net guard: test targets on an allow-list, addresses in a diff, what is left in a scrubbed error event.")
    ap.add_argument("--selftest", action="store_true", help="run the built-in checks and exit")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("target", help="refuse a target that is not this machine or a listed test host")
    t.add_argument("targets", nargs="*", help="addresses or connection strings (prefer --env: a value on the command is logged)")
    t.add_argument("--env", action="append", default=[], help="name of a variable that holds a target; missing or empty is refused")
    t.add_argument("--allow", action="append", default=[], help="test hosts, comma separated, exact names")
    t.add_argument("--allow-file", help="file of test hosts, one per line, kept outside the repository")
    t.add_argument("--show", action="store_true", help="print hosts in full (never in a pipeline log)")
    d = sub.add_parser("diff", help="scan the added lines of a unified diff for addresses")
    d.add_argument("file", nargs="?", help="the diff; standard input when absent")
    d.add_argument("--public", action="append", default=[], help="hosts that are public on purpose, comma separated")
    d.add_argument("--public-file", help="file of public hosts, one per line, with the reason after #")
    d.add_argument("--show", action="store_true", help="print hosts in full (never in a pipeline log)")
    x = sub.add_parser("text", help="scan every line of plain files (a pull request text, a log, a snapshot)")
    x.add_argument("files", nargs="+")
    x.add_argument("--public", action="append", default=[], help="hosts that are public on purpose, comma separated")
    x.add_argument("--public-file", help="file of public hosts, one per line, with the reason after #")
    x.add_argument("--show", action="store_true", help="print hosts in full (never in a pipeline log)")
    e = sub.add_parser("event", help="read a made-up error event after the scrub: fail if something of the closed list is left")
    e.add_argument("files", nargs="+", help="JSON files: one event after the scrub, or a list of events; - is standard input")
    e.add_argument("--planted", action="append", default=[], help="a made-up value of the raw event that must be gone (repeat)")
    e.add_argument("--planted-file", help="the made-up values of the raw event, one per line: none may be left")
    e.add_argument("--empty-key", action="append", default=[], help="keys that must be absent or empty, comma separated")
    e.add_argument("--keep", action="append", default=[], help="dotted paths that must still hold a value, comma separated")
    e.add_argument("--allow-path", action="append", default=[], help="dotted paths declared as fine, comma separated; counted in the last line")
    e.add_argument("--marker", action="append", default=[], help="the project's own text for a removed value (repeat)")
    e.add_argument("--show", action="store_true", help="print the values found (never in a pipeline log)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd == "target":
        targets = [(f"target {i + 1}", v) for i, v in enumerate(a.targets)] + [(name, os.environ.get(name, "")) for name in a.env]
        if not targets:
            ap.error("give at least one target, or --env NAME")
        return 1 if check_targets(targets, read_list(a.allow, a.allow_file, "TEST_HOSTS"), a.show) else 0
    if a.cmd == "diff":
        public = read_list(a.public, a.public_file)
        if a.file:
            with open(a.file, encoding="utf-8", errors="replace") as f:
                found, _ = scan_diff(f, public, a.show)
        else:
            found, _ = scan_diff(sys.stdin, public, a.show)
        return 1 if found else 0
    if a.cmd == "text":
        named = []
        for name in a.files:
            with open(name, encoding="utf-8", errors="replace") as f:
                named.append((name, f.readlines()))
        return 1 if scan_text(named, read_list(a.public, a.public_file), a.show) else 0
    if a.cmd == "event":
        planted = list(a.planted)
        if a.planted_file:
            with open(a.planted_file, encoding="utf-8") as f:
                planted += [line.strip() for line in f if line.strip()]
        if any(len(p) < 3 for p in planted):
            ap.error("a planted value shorter than three characters would be found everywhere")
        docs = []
        for name in a.files:
            try:
                if name == "-":
                    docs.append(("standard input", json.load(sys.stdin)))
                else:
                    with open(name, encoding="utf-8") as f:
                        docs.append((name, json.load(f)))
            except ValueError:
                ap.error(f"not JSON: {name}")
        split = lambda chunks: [x.strip() for c in chunks for x in c.split(",") if x.strip()]
        return 1 if scan_events(docs, planted, split(a.empty_key), split(a.allow_path), a.marker, split(a.keep), a.show) else 0
    ap.error("give a command (target, diff, text or event), or --selftest")


if __name__ == "__main__":
    sys.exit(main())
