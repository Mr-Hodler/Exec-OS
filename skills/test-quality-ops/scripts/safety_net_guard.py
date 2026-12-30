#!/usr/bin/env python3
"""Safety net guard: two hard rules of the Safety net mode, checkable without a network.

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

Hosts are masked in the output unless --show is given, so that a private address does not end in a log.
A private test host is never written in the repository: the list comes from a file outside it (--allow-file)
or from a variable of the pipeline (TEST_HOSTS, comma separated).

  python3 safety_net_guard.py target --env DATABASE_URL --env APP_URL [--allow-file <file>] [--allow h1,h2]
  python3 safety_net_guard.py target http://localhost:8080
  git diff <base>...HEAD | python3 safety_net_guard.py diff [--public-file <file>] [--public h1,h2] [--show]
  python3 safety_net_guard.py text <pull request description> [<log> ...] [--public-file <file>]
  python3 safety_net_guard.py --selftest

Exit: 0 nothing refused or found, 1 a target refused or an address found, 2 wrong use. Standard library only."""
import argparse, contextlib, io, ipaddress, os, re, sys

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
+const who = "ada@example.com";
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

    body = ["Protects the totals.", "Tested against https://app.corp.internal/login as ada@example.com."]
    lines = []
    ok("plain text is scanned line by line", scan_text([("pr.md", body)], set(), out=lines.append) == 1)
    ok("the text finding carries file and line", lines[0].startswith("pr.md:2: host in an address"))

    failed = [what for what, good in checks if not good]
    for what in failed:
        print("selftest FAILED: " + what)
    if failed:
        return 1
    print(f"selftest: {len(checks)} checks passed")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Safety net guard: test targets on an allow-list, addresses in a diff.")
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
    ap.error("give a command (target, diff or text), or --selftest")


if __name__ == "__main__":
    sys.exit(main())
