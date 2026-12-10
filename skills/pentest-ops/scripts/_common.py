"""Shared helpers for the browser tests. Config in kit.config.json (path in KIT_CONFIG)."""
import asyncio, ipaddress, json, os, re, socket, sys, urllib.error, urllib.request
from collections import Counter
from urllib.parse import urlsplit
C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
CHROME = os.environ.get("CHROME")  # optional path to a system Chrome
DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True}

# Target guard. Every script that WRITES or stresses (stored_injection.py, monkey.py, offline.py, and
# api_attack.test.mjs with the same rule in JavaScript) calls guard() before it touches anything.
# Read-only scripts (a11y_axe.py, perimeter.sh) do not: they may run against a real address by design.
# A name is a label, not a property, so no name opens anything. Automatic only for a target that is provably
# this machine: localhost, an address in 127.0.0.0/8, ::1, or a name whose EVERY address from the system
# resolver is loopback. Any other host, staging included, runs only when the operator names it for that one run
# (KIT_ALLOW_HOST=<host> on the command), after the owner confirmed the four facts of a test environment
# (references/scope-and-consent.md). A host in production_hosts is refused always; KIT_ALLOW_HOST cannot open it.
TARGETS = set()  # hosts of app_url and api_url, filled by guard(): the only hosts a writing script talks to
PINS = {}        # name -> the loopback address the guard saw; launch() pins it in Chromium (see launch)

def norm(h):
    return h.strip().lower().strip("[]").rstrip(".")

def loopback(addr):
    """True for an address of this machine: 127.0.0.0/8, ::1, or 127.x written as IPv4-mapped IPv6."""
    try: a = ipaddress.ip_address(addr.split("%")[0])
    except ValueError: return False
    if a.version == 6 and a.ipv4_mapped: a = a.ipv4_mapped
    return a.is_loopback

def resolve(host):
    """Every address the system resolver gives for host, in its order; [] when it gives none."""
    try: return list(dict.fromkeys(ai[4][0] for ai in socket.getaddrinfo(host, None)))
    except (OSError, UnicodeError): return []

def host_verdict(url, allow="", production=(), resolver=None):
    """(verdict, host, why, pin) for one target URL. verdict is "ok", "override" or "refuse". Case does not count.
    ok: provably this machine; pin is the loopback address the resolver gave for a name, "" for a literal or localhost.
    override: not this machine, named exactly by `allow` (KIT_ALLOW_HOST). refuse: everything else."""
    if not isinstance(url, str) or not re.fullmatch(r"[\x21-\x7e]+", url) or "\\" in url:
        return "refuse", "", "is not a plain ASCII URL", ""
    try:
        u = urlsplit(url); u.port; host = (u.hostname or "").lower()
    except ValueError:
        return "refuse", "", "does not parse", ""
    if u.scheme not in ("http", "https"): return "refuse", host, "is not http or https", ""
    if "@" in u.netloc: return "refuse", host, "carries a user name or a password", ""
    if host.endswith("."): host = host[:-1]
    if host != "::1" and not re.fullmatch(r"[a-z0-9.-]+", host): return "refuse", host, "has no plain host name", ""
    if re.search(r"(^|\.)(0x[0-9a-f]*|\d+)$", host) and not re.fullmatch(r"((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(?!$)|$)){4}", host):
        return "refuse", host, "has no plain host name", ""   # a short or numeric spelling of an address, which a browser rewrites
    if host in {norm(h) for h in production if isinstance(h, str)}:
        return "refuse", host, "is listed in production_hosts in the kit config", ""
    allowed = host in {norm(h) for h in allow.split(",")}
    if host == "::1" or re.fullmatch(r"[\d.]+", host):   # a literal address: nothing to resolve
        if loopback(host): return "ok", host, "", ""
        return ("override", host, "", "") if allowed else ("refuse", host, "is an address that is not this machine", "")
    if host == "localhost": return "ok", host, "", ""
    addrs = (resolver or resolve)(host)
    if not addrs: return "refuse", host, "does not resolve: the system resolver gives no address for it", ""
    if all(loopback(a) for a in addrs): return "ok", host, "", addrs[0]
    if allowed: return "override", host, "", ""
    return "refuse", host, f"resolves to {next(a for a in addrs if not loopback(a))}, which is not this machine", ""

def target_hosts():
    return {norm(urlsplit(C[k]).hostname or "") for k in ("app_url", "api_url") if isinstance(C.get(k), str)}

def guard(script):
    """Stop unless every target in the config (app_url, api_url) is this machine or named by KIT_ALLOW_HOST."""
    prod = C.get("production_hosts", [])
    if not isinstance(prod, list) or not all(isinstance(h, str) for h in prod):
        sys.exit(f"refused: {script}: production_hosts in the kit config must be a list of host names.")
    allow = os.environ.get("KIT_ALLOW_HOST", "")
    if allow: print(f"note: KIT_ALLOW_HOST read by {script}: {json.dumps(allow)} (set on the command, never in a shell profile)")
    told = set()
    for key in ("app_url", "api_url"):
        if key not in C: continue
        verdict, host, why, pin = host_verdict(C[key], allow, prod)
        if verdict == "refuse":
            hint = (" A production host is never a target for a script that writes; KIT_ALLOW_HOST does not open it." if "production_hosts" in why
                    else " Start the local copy, or map the name to 127.0.0.1 in the hosts file." if why.startswith("does not resolve")
                    else f" Automatic only on this machine (a local copy). Another host runs only when the operator names it for this one run, KIT_ALLOW_HOST={host} on the command, after the owner confirmed the four facts of a test environment (scope-and-consent.md)." if "not this machine" in why
                    else "")
            sys.exit(f"refused: {script} writes or stresses its target, and {key} {why}" + (f" (host {host})" if host else "") + "." + hint)
        if pin: PINS[host] = pin
        if verdict == "override" and host not in told:
            told.add(host); print(f"note: {script} writes to {host}, a host that is not this machine, by the operator's choice (KIT_ALLOW_HOST); "
                                  "the owner confirmed for it the four facts of a test environment (own database, payments in test mode, "
                                  "messages to a sandbox or nowhere, no real person's data). This line goes in the run record.")
    TARGETS.update(target_hosts())

# Deny by default on the way out. HTTP from Python: only to a target host, a redirect followed only on GET or HEAD
# and only to the same host. The guard's lookup and this request's lookup are seconds apart: not pinned, by choice.
REDIRECTS_REFUSED = []

class _SameHostRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        src, dst, m = norm(urlsplit(req.full_url).hostname or ""), norm(urlsplit(newurl).hostname or ""), req.get_method()
        why = "the request is not GET or HEAD" if m not in ("GET", "HEAD") else "another host" if dst != src else ""
        if why:
            line = f"refused redirect: {code} on {m} {src} to {dst or newurl[:60]} ({why})"
            print(line); REDIRECTS_REFUSED.append(line)
            raise urllib.error.HTTPError(req.full_url, code, line, headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_OPENER = urllib.request.build_opener(_SameHostRedirect)

def http(rq, timeout=30):
    """Open one urllib Request, only to a host in TARGETS (empty until guard() ran, so nothing passes before it)."""
    if norm(urlsplit(rq.full_url).hostname or "") not in TARGETS:
        raise urllib.error.URLError(f"refused: {rq.full_url[:80]} is not on a target host")
    return _OPENER.open(rq, timeout=timeout)

class Egress:
    """Deny by default on the way out of the browser. Requests to the target hosts pass; GET requests to a host in
    external_hosts (fonts, a CDN, an identity provider's static files) pass; every other request is aborted, counted
    and listed by host and method in report(). Top-level navigation to a host that is not a target is aborted
    whatever the method. nav_only (read-only scripts): only that navigation is aborted, everything else passes."""
    def __init__(self, nav_only=False):
        self.nav_only, self.targets, self.blocked = nav_only, target_hosts(), Counter()
        self.external = {norm(h) for h in C.get("external_hosts", []) if isinstance(h, str)}
        self.production = {norm(h) for h in C.get("production_hosts", []) if isinstance(h, str)}

    def decide(self, url, method, top_nav):
        u = urlsplit(url)
        if u.scheme in ("data", "blob", "about"): return "pass"   # never leaves the browser
        host = norm(u.hostname or "")
        if u.scheme in ("http", "https") and host in self.targets: return "pass"
        if top_nav: return "block"
        if self.nav_only: return "pass"
        return "pass" if method == "GET" and u.scheme in ("http", "https") and host in self.external else "block"

    def _note(self, url, method):
        self.blocked[(norm(urlsplit(url).hostname or "") or url[:40], method)] += 1

    async def _route(self, route):
        rq = route.request
        try: top = rq.is_navigation_request() and rq.frame.parent_frame is None
        except Exception: top = False   # a service worker request has no frame
        if self.decide(rq.url, rq.method, top) == "pass": await route.fallback()
        else: self._note(rq.url, rq.method); await route.abort("blockedbyclient")

    async def _ws(self, ws):
        if norm(urlsplit(ws.url).hostname or "") in self.targets: ws.connect_to_server()
        else: self._note(ws.url, "WEBSOCKET"); await ws.close()

    async def attach(self, cx):
        """Register after the script's own routes: it runs first, and what passes falls back to them."""
        await cx.route(re.compile(r".*"), self._route)
        if not self.nav_only and hasattr(cx, "route_web_socket"): await cx.route_web_socket(re.compile(r".*"), self._ws)

    def report(self):
        """Print what was blocked. False when the test copy called a host in production_hosts: a finding, not noise."""
        prod = [] if self.nav_only else sorted({h for h, _ in self.blocked if h in self.production})
        print(f"egress: {sum(self.blocked.values())} requests blocked" + (" (top-level navigation away from the target only)" if self.nav_only else ""))
        for (h, m), n in sorted(self.blocked.items()): print(f"  blocked {m} {h}: {n}")
        for h in prod: print(f"FAIL the test copy calls production: {h}")
        return not prod

async def launch(p):
    kw = {"args": ["--no-sandbox"]}
    # Pin what the guard checked: Chromium maps each verified loopback name to the address the guard saw,
    # so a second lookup cannot land elsewhere.
    if PINS: kw["args"].append("--host-resolver-rules=" + ", ".join(f"MAP {h} {f'[{a}]' if ':' in a else a}" for h, a in PINS.items()))
    if CHROME: kw["executable_path"] = CHROME
    return await p.chromium.launch(**kw)

async def open_app(b, ctx, egress, role=None, route="", bypass_csp=False):
    """New context and page, egress control attached, identity headers on API calls only, page errors collected."""
    cx = await b.new_context(**ctx, accept_downloads=True, bypass_csp=bypass_csp)  # only axe needs this, to inject its script
    if role:
        hdr = C["roles"][role]["headers"]
        async def add(r):
            await r.continue_(headers={**r.request.headers, **hdr})
        await cx.route(C["api_url"].rstrip("/") + "/**", add)
    await egress.attach(cx)
    pg = await cx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append((getattr(e, "stack", None) or str(e))[:300]))
    pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
    if C.get("init_js"): await pg.add_init_script(C["init_js"])
    await pg.goto(C["app_url"] + route)
    await pg.wait_for_function(C["ready_js"], timeout=120000)
    return cx, pg, errs
