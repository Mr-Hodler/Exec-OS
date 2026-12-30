"""The proof of a craft check: the script run on a page with the defects planted, and on its clean twin.
Standard library only, and it does not read the kit config: `<script>.py --selftest` works with no project at all.
  proof/<script>.json          the config block the proof runs with, the routes, and the lines it expects
  proof/<script>.defect.html   the page with the defects planted, one for each expected line
  proof/<script>.clean.html    the same page with every defect repaired
A local server on 127.0.0.1, on a free port, serves the two pages (and answers any write with 204, so a page that
"deletes" has somewhere to send it); it is started here and stopped here. The script is then run twice as a
separate process, once per page, with a config written for the run. The proof holds when:
  defect   the run exits 1, every expected line is printed, and no FAIL or look line is left unexplained
  clean    the run exits 0, with no FAIL and no look line, and it printed the ok lines the proof names
  refusal  for a script that writes or clicks, each run the proof lists under "refusals" (a host of production_hosts,
           an address that is not this machine, an action not marked disposable) exits 1 with the expected words,
           prints no ok line, and the server received no write during it
A proof that cannot run (no Playwright, no browser) says so and exits 1 like every check that was not run."""
import http.server, json, os, re, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
PROOF = os.path.join(HERE, "proof")
INDEX = b"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>proof</title></head><body><main><h1>Proof pages</h1></main></body></html>"

class Pages(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body=b"", kind="text/html; charset=utf-8"):
        self.send_response(code); self.send_header("content-type", kind); self.send_header("content-length", str(len(body)))
        self.send_header("cache-control", "no-store"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        m = re.fullmatch(r"/(defect|clean)/(?:([a-z_]+)\.html)?", self.path.split("?")[0].split("#")[0])
        if not m: return self._send(404, b"not found", "text/plain")
        if not m.group(2): return self._send(200, INDEX)
        path = os.path.join(PROOF, f"{m.group(2)}.{m.group(1)}.html")
        if not os.path.isfile(path): return self._send(404, b"not found", "text/plain")
        self._send(200, open(path, "rb").read())
    writes = 0   # every write the pages sent, counted for the refusals
    def _write(self):
        self.rfile.read(int(self.headers.get("content-length") or 0)); Pages.writes += 1; self._send(204)
    do_POST = do_PUT = do_PATCH = do_DELETE = _write

def need_playwright(script):
    """Stop, as not run, when Playwright is missing: a check that cannot run is never a pass."""
    try: import playwright.async_api  # noqa: F401
    except Exception as e:
        print(f"FAIL not checked: {script} did not run: Playwright is not installed ({type(e).__name__}: {str(e)[:80]}). Install the project's pinned version (references/scripts-guide.md).")
        sys.exit(1)

def ready(script):
    """Before a check imports the kit: Playwright is there and the config can be read. Else: said, and not run."""
    need_playwright(script); path = os.environ.get("KIT_CONFIG", "kit.config.json")
    try: json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"FAIL not checked: {script} did not run: the kit config {path} cannot be read ({type(e).__name__}). Set KIT_CONFIG, or run {script} --selftest for the proof alone.")
        sys.exit(1)

def selftest(script_file):
    name = os.path.splitext(os.path.basename(script_file))[0]; need_playwright(name + ".py --selftest")
    spec = json.load(open(os.path.join(PROOF, name + ".json"), encoding="utf-8"))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    passed, failed = 0, []
    def check(label, cond):
        nonlocal passed
        if cond: passed += 1
        else: failed.append(label)
    def without(node, key):
        return {k: without(v, key) for k, v in node.items() if k != key} if isinstance(node, dict) else [without(v, key) for v in node] if isinstance(node, list) else node
    def run(cfg, tmp, label):
        path = os.path.join(tmp, "kit.config.json"); json.dump(cfg, open(path, "w"))
        env = {k: v for k, v in os.environ.items() if k not in ("KIT_ALLOW_HOST", "KIT_ROUTES")}
        env.update(KIT_CONFIG=path, KIT_LEDGER=os.devnull, PYTHONDONTWRITEBYTECODE="1")
        try: return subprocess.run([sys.executable, "-B", os.path.abspath(script_file)], env=env, capture_output=True, text=True, timeout=int(spec.get("timeout_s", 300)))
        except subprocess.TimeoutExpired: print(f"FAIL not checked: the {label} run did not end within its time"); return None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for variant in ("defect", "clean"):
                cfg = {"app_url": f"http://127.0.0.1:{port}/{variant}/", "api_url": f"http://127.0.0.1:{port}", "production_hosts": [],
                       "ready_js": "() => document.readyState === 'complete'", "settle_ms": 8000, "quiet_ms": 150,
                       "viewports": {"desktop": {"width": 1280, "height": 800}}, **spec["config"]}
                r = run(cfg, tmp, variant)
                if r is None: return 1
                if variant == "defect": base = cfg
                out = r.stdout.splitlines(); bad = [l for l in out if l.startswith(("FAIL ", "DECIDE "))]; looks = [l for l in out if l.startswith("look ")]
                print(f"--- {name}.py on the {variant} page: exit {r.returncode}, {len(bad)} FAIL, {len(looks)} look, {sum(l.startswith('ok ') for l in out)} ok")
                for l in out[-int(spec.get("tail", 6)):]: print("    " + l)
                if r.returncode not in (0, 1) or (not out and r.stderr):
                    print("\n".join("    " + l for l in r.stderr.strip().splitlines()[-6:])); print(f"FAIL not checked: the {variant} run did not complete"); return 1
                if variant == "defect":
                    check("the defect page makes the script exit 1", r.returncode == 1)
                    for want in spec["expect"]:
                        kind, text = ("look ", want[5:]) if want.startswith("look ") else ("FAIL ", want)
                        check(f"planted defect reported: {kind.strip()} ... {text}", any(l.startswith(kind) and text in l for l in out))
                    texts = [(("look ", w[5:]) if w.startswith("look ") else ("FAIL ", w)) for w in spec["expect"]]
                    extra = [l for l in bad + looks if not any(l.startswith(k) and x in l for k, x in texts)]
                    for l in extra[:5]: print("    unexplained: " + l)
                    check("no FAIL or look line on the defect page beyond the planted ones", not extra)
                else:
                    check("the clean twin makes the script exit 0", r.returncode == 0)
                    for l in (bad + looks)[:5]: print("    on the clean twin: " + l)
                    check("no FAIL and no look line on the clean twin", not bad and not looks)
                    for want in spec.get("clean_ok", []): check(f"the clean twin was really checked: ok ... {want}", any(l.startswith("ok ") and want in l for l in out))
            for x in spec.get("refusals", []):
                cfg = without({**base, **x.get("set", {})}, x["drop"]) if x.get("drop") else {**base, **x.get("set", {})}
                before = Pages.writes; r = run(cfg, tmp, "refusal")
                if r is None: return 1
                out = (r.stdout + r.stderr).splitlines(); said = [l for l in out if x["expect"] in l]
                print(f"--- {name}.py with {x['name']}: exit {r.returncode}, writes received {Pages.writes - before}")
                for l in said[:1] or out[-2:]: print("    " + l[:200])
                check(f"refusal with {x['name']}: exit 1, the words {x['expect']!r}, no ok line, no write sent",
                      r.returncode == 1 and bool(said) and not any(l.startswith("ok ") for l in out) and Pages.writes == before)
    finally:
        srv.shutdown(); srv.server_close()
    for label in failed: print(f"FAIL selftest: {label}")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    return 1 if failed else 0
