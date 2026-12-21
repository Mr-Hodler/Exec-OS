"""Visual mutation: does the suite that guards the interface notice when the interface breaks?
Each mutant is one defect injected into the running page (a style or a script added before the page's own code):
an element placed over the title, one state's colour made equal to another's, a monospace font on a button, an
action shown on the wrong state, a text three times longer. Each mutant must make at least one check fail.
A mutant that survives is a hole in the suite, exactly as for code. Standard library only: it runs other commands.
The checks are either scripts of the browser kit of app-quality-ops (KIT_DIR: its scripts folder), run on a copy of
the config whose init_js carries the mutant, or the project's own e2e command, which must add the file named in
VISUAL_MUTANT_JS as an init script of its pages (VISUAL_MUTANT_ID is the mutant's id).
The run starts without a mutant: every check must pass first, or a kill would prove nothing.
Config, block "visual_mutation": checks (kit scripts with their arguments, e.g. "overlap.py", "layout.py fold"),
or command (the project's e2e command, a list or a string); timeout_s (900 per command); mutants, each with an
"id" and one "kind":
  {"kind": "cover", "target": "<selector>"}                        an opaque block exactly over the target
  {"kind": "same_colour", "target": "<selector>", "like": "<selector>"}   target takes the other's colours
  {"kind": "font", "target": "<selector>", "value": "monospace"}   another font family on the target
  {"kind": "show", "target": "<selector>", "html": "<button ...>"} an element added inside the target
  {"kind": "long_text", "target": "<selector>", "times": 3}        the target's text repeated
  {"kind": "raw", "css": "...", "js": "..."}                       any other style or script
  KIT_CONFIG=kit.config.json [KIT_DIR=<app-quality-ops/scripts>] python3 visual_mutation.py"""
import json, os, shlex, subprocess, sys, tempfile

CONFIG = os.environ.get("KIT_CONFIG", "kit.config.json")
C = json.load(open(CONFIG))
M = C.get("visual_mutation") or {}
KIT = os.environ.get("KIT_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "app-quality-ops", "scripts")
TIMEOUT = int(M.get("timeout_s", 900))

def script(m):
    """The JavaScript of one mutant. It is applied when the document is ready and again whenever the page changes,
    once per element, and it marks the document when it found its target, so that a mutant that never applied is
    told apart from one that survived."""
    j = json.dumps; kind = m.get("kind", "raw"); t = j(m.get("target", ""))
    css = m.get("css", "") + (f"{m['target']} {{ font-family: {m.get('value', 'monospace')} !important; }}" if kind == "font" else "")
    each = {"cover": "const r = e.getBoundingClientRect(), d = document.createElement('div'); d.setAttribute('data-kit-cover', ''); "
                     "d.style.cssText = `position:absolute;left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${r.height}px;background:#808080;z-index:2147483647`; document.body.append(d);",
            "same_colour": f"const o = document.querySelector({j(m.get('like', ''))}); if (!o) return false; const s = getComputedStyle(o); "
                           "e.style.setProperty('background-color', s.backgroundColor, 'important'); e.style.setProperty('color', s.color, 'important'); e.style.setProperty('border-color', s.borderColor, 'important');",
            "show": f"e.insertAdjacentHTML('beforeend', {j(m.get('html', ''))});",
            "long_text": f"e.textContent = Array({int(m.get('times', 3))}).fill(e.textContent.trim()).join(' ');",
            "font": "", "raw": ""}[kind]
    return f"""(() => {{ const ID = {j(m['id'])}, CSS = {j(css)}, T = {t};
  const once = e => {{ if (e.hasAttribute('data-kit-mutated')) return true; {each} e.setAttribute('data-kit-mutated', ''); return true; }};
  const apply = () => {{ if (!document.body) return; let hit = !T;
    if (CSS && !document.getElementById('kit-mutant-css')) {{ const s = document.createElement('style'); s.id = 'kit-mutant-css'; s.textContent = CSS; document.head.append(s); }}
    if (T) for (const e of document.querySelectorAll(T)) hit = once(e) || hit;
    if (hit && !window.__kitRaw) {{ window.__kitRaw = true; {m.get('js', '') if kind == 'raw' else ''} }}
    if (hit) document.documentElement.setAttribute('data-kit-mutant', ID); }};
  let due = false; const soon = () => {{ if (due) return; due = true; requestAnimationFrame(() => {{ due = false; apply(); }}); }};
  document.addEventListener('DOMContentLoaded', () => {{ apply(); new MutationObserver(soon).observe(document.documentElement, {{ childList: true, subtree: true }}); }});
  addEventListener('load', apply); }})();"""

def commands(tmp, m=None):
    """(label, argv, env) of every check, for one mutant or for the baseline."""
    env = {**os.environ, "KIT_LEDGER": os.devnull, "PYTHONDONTWRITEBYTECODE": "1"}
    if M.get("command"):
        if m: path = os.path.join(tmp, "mutant.js"); open(path, "w").write(script(m)); env.update(VISUAL_MUTANT_JS=path, VISUAL_MUTANT_ID=m["id"])
        cmd = M["command"]; return [(cmd if isinstance(cmd, str) else " ".join(cmd), shlex.split(cmd) if isinstance(cmd, str) else cmd, env)]
    cfg = CONFIG
    if m: cfg = os.path.join(tmp, "kit.config.json"); json.dump({**C, "init_js": (C.get("init_js") or "") + "\n" + script(m)}, open(cfg, "w"))
    return [(c, [sys.executable, os.path.join(KIT, c.split()[0])] + c.split()[1:], {**env, "KIT_CONFIG": cfg}) for c in M.get("checks", [])]

def run(argv, env):
    try: r = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=TIMEOUT); return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired: return 1, f"FAIL timed out after {TIMEOUT} s"

def main():
    mutants = M.get("mutants") or []
    if not mutants or not (M.get("checks") or M.get("command")): print("FAIL not checked: the config has no visual_mutation.mutants, or neither checks nor command"); return 2
    with tempfile.TemporaryDirectory() as tmp:
        base = commands(tmp)
        for label, argv, env in base:
            code, out = run(argv, env)
            if code:
                print(f"baseline is not green: {label} fails without any mutant (exit {code}). Fix it or leave it out first: a kill by a check that already fails proves nothing.")
                print("\n".join("  " + l for l in out.strip().splitlines()[-6:])); return 2
        print(f"baseline: {len(base)} check{'s' if len(base) != 1 else ''} green without a mutant")
        killed = survived = idle = 0
        for m in mutants:
            by = why = ""; applied = bool(M.get("command"))   # the project's own command does not report it
            for label, argv, env in commands(tmp, m):
                code, out = run(argv, env); applied = applied or f"mutant {m['id']} applied" in out
                if code: by = label; why = next((l for l in out.splitlines() if l.startswith(("FAIL", "DECIDE"))), "").strip(); break
            if by: killed += 1; print(f"killed   {m['id']} by {by}" + (f": {why[:160]}" if why else ""))
            elif not applied: idle += 1; print(f"idle     {m['id']}: its target matched nothing on any page, so nothing was tested: fix the mutant")
            else: survived += 1; print(f"survived {m['id']}: no check failed. A hole in the suite: the interface can break this way and stay green")
        print(f"visual mutation: mutants {len(mutants)} · killed {killed} · survived {survived} · idle {idle}")
        return 1 if survived or idle else 0

sys.exit(main())
