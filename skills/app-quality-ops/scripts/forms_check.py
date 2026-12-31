"""Forms: what a person typed is never lost, and an error is found and understood. For each form the config lists,
on every viewport:
  fields    every listed field has a programmatic label (a label element, aria-labelledby or aria-label: a
            placeholder or a title is not one), and the type, the autocomplete and the inputmode the config expects
  submit    the submit control is not disabled before anything is typed
  paste     on the fields marked "paste": a real copy and a real paste by keys; the field must hold the text after it
  failure   the fields are typed with real keys (each one's "invalid" value where it has one, else its "value") and
            the form is sent with a real click; with no "invalid" anywhere, it is sent empty. Then:
            kept     every field typed with a valid value still holds it
            marked   each invalid field has aria-invalid="true"
            error    a text that was not on the page before the submit is tied to the field (aria-describedby,
                     aria-errormessage, or an attribute named in error_attrs) and sits within near_px of it
            focus    the focus is on the first invalid field, or inside the error summary
It SUBMITS forms: it calls the target guard, so it runs by itself only on this machine and never on a host of
production_hosts. Invalid values must be ones the form is meant to refuse.
Config, block "forms": list (each: "name", "route", optional "fixture", "role", "viewports"; "form" (selector);
"submit" (a selector or {"name": "<accessible name>"}; the form's submit button when absent); "summary" (selector of
the error summary); "fields": each {"field": "<selector>", "value", "invalid" ("" leaves it empty), "required",
"type", "autocomplete", "inputmode", "paste", "keep" (false for a field that may be emptied by rule: a password)}),
error_attrs (["aria-describedby", "aria-errormessage"]), near_px (64), summary (the default selector:
"[data-error-summary], .error-summary"), wait_ms (3000, for a control to show).
  KIT_CONFIG=kit.config.json python3 forms_check.py        python3 forms_check.py --selftest"""
import sys
from _proof import selftest, ready
if "--selftest" in sys.argv[1:]: sys.exit(selftest(__file__))
ready("forms_check.py")
import asyncio
from playwright.async_api import async_playwright
from _common import C, launch, guard, settled, Egress
from _visual import LIB, Tally
from _craft import each_item, fresh, find, told, shown, click

guard("forms_check.py")   # submits: this machine, or a host named by KIT_ALLOW_HOST, never production_hosts (see _common.py)
F = C.get("forms") or {}
ATTRS = F.get("error_attrs", ["aria-describedby", "aria-errormessage"])
NEAR, WAIT = int(F.get("near_px", 64)), int(F.get("wait_ms", 3000))
MOD = "Meta" if sys.platform == "darwin" else "Control"
HIGH = " [High by default]"

FIELD = r"""(e) => { const txt = n => (n && n.innerText || '').trim();
  const by = (e.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).map(id => txt(document.getElementById(id))).join(' ').trim();
  const label = [...(e.labels || [])].map(txt).join(' ').trim() || by || (e.getAttribute('aria-label') || '').trim();
  return { label, only: label ? '' : e.getAttribute('placeholder') ? 'a placeholder' : e.title ? 'a title' : 'nothing', type: e.tagName === 'INPUT' ? e.type : e.tagName.toLowerCase(),
    autocomplete: e.getAttribute('autocomplete') || '', inputmode: e.getAttribute('inputmode') || '', required: e.required || e.getAttribute('aria-required') === 'true',
    kind: e.tagName === 'SELECT' ? 'select' : /^(checkbox|radio)$/.test(e.type) ? 'check' : 'text' }; }"""
OFF = "(e) => e.disabled || e.getAttribute('aria-disabled') === 'true'"
VALUE = "(e) => /^(checkbox|radio)$/.test(e.type) ? e.checked : e.value"
# The kit's own scratch field, to put a text on the clipboard with a real copy; removed at once.
CLIP = """(t) => { const x = document.createElement('textarea'); x.id = 'kit-clip'; x.value = t; x.style.cssText = 'position:fixed;left:0;top:0;width:60px;height:24px;z-index:2147483647';
  document.documentElement.append(x); x.focus(); x.select(); }"""
SNAP = "() => {" + LIB + " window.__kitTexts = new Set([...document.querySelectorAll('body *')].filter(e => ownText(e).length && vis(e)).map(e => e.innerText.trim())); }"
AFTER = "(q) => {" + LIB + r"""
  const before = window.__kitTexts || new Set(), box = e => e.getBoundingClientRect();
  const gap = (a, b) => Math.round(Math.hypot(Math.max(0, a.left - b.right, b.left - a.right), Math.max(0, a.top - b.bottom, b.top - a.bottom)));
  const fresh = [...document.querySelectorAll('body *')].filter(e => ownText(e).length && vis(e) && !before.has(e.innerText.trim()));
  const form = document.querySelector(q.form), a = document.activeElement, els = q.fields.map(f => document.querySelector(f.sel));
  const out = { form: !!form && vis(form), focus: !a || a === document.body ? 'nothing (the page body)' : `${name(a)} ${say(a)}`,
    on: els.findIndex(e => e && (e === a || e.contains(a))), first: q.wrong.filter(i => els[i]).sort((i, j) => els[i].compareDocumentPosition(els[j]) & 4 ? -1 : 1)[0], summary: !!(q.summary && a && a.closest && a.closest(q.summary)), fields: [] };
  for (const e of els) { if (!e) { out.fields.push(null); continue; }
    const tied = q.attrs.flatMap(k => (e.getAttribute(k) || '').split(/\s+/).filter(Boolean).map(id => [k, document.getElementById(id)]))
      .filter(([k, n]) => n && vis(n) && n.innerText.trim() && fresh.some(f => n === f || n.contains(f))).map(([k, n]) => ({ by: k, text: n.innerText.trim().slice(0, 60), px: gap(box(n), box(e)) }));
    const near = fresh.filter(f => !e.contains(f) && gap(box(f), box(e)) <= q.near).map(f => f.innerText.trim().slice(0, 60));
    out.fields.push({ value: /^(checkbox|radio)$/.test(e.type) ? e.checked : e.value, invalid: e.getAttribute('aria-invalid'), tied, near,
      bubble: form && !form.noValidate && e.validity && !e.validity.valid ? e.validationMessage : '' }); }
  return out; }"""

async def fill(pg, loc, kind, value):
    """Type one value as a user does: a click and real keys; an option chosen; a box ticked."""
    if kind == "select": await loc.select_option(value)
    elif kind == "check":
        if value: await loc.check()
    else: await loc.click(); await pg.keyboard.type(str(value))

async def one(v, t, x):
    pg = v["pg"]; who = f"{v['label']}: form {x.get('name') or x['form']}"; fields = x.get("fields") or []
    if not fields: t.fail(f"{who}: not checked: the config lists no fields for it"); return
    if not await fresh(v, t): return
    form = pg.locator(x["form"]).locator("visible=true").first
    if not await shown(form, WAIT): t.fail(f"{who}: not checked: nothing visible matches {x['form']}"); return
    submit = find(form, x["submit"]) if x.get("submit") else form.locator("button:not([type=button]):not([type=reset]), input[type=submit]").locator("visible=true").first
    locs, facts = [], []
    for f in fields:
        loc = pg.locator(f["field"]).first
        if not await loc.count(): t.fail(f"{who}: field {f['field']}: not checked: it is not on the page"); return
        locs.append(loc); facts.append(await loc.evaluate(FIELD))
    # fields: label, type, autocomplete, inputmode
    for f, k in zip(fields, facts):
        me = f"{who}: field {f['field']}"; bad = []
        if not k["label"]: bad.append(f"no programmatic label: it is named by {k['only']} only")
        for key in ("type", "autocomplete", "inputmode"):
            if key in f and k[key] != f[key]: bad.append(f"{key} is {k[key] or 'absent'!r}, the config expects {f[key]!r}")
        for line in bad: t.fail(f"{me}: {line}")
        if not bad: t.ok(f"{me}: labelled {k['label'][:40]!r}" + "".join(f", {key} {k[key]!r}" for key in ("type", "autocomplete", "inputmode") if key in f))
    # submit: never disabled in advance
    if not await submit.count(): t.fail(f"{who}: not checked: the submit control is not found ({told(x['submit']) if x.get('submit') else 'no submit button in the form'})"); return
    if await submit.evaluate(OFF): t.fail(f"{who}: the submit control is disabled before anything is typed: pressed with something missing, it must say what is missing")
    else: t.ok(f"{who}: the submit control is not disabled before anything is typed")
    # paste, by real keys
    for f, k, loc in zip(fields, facts, locs):
        if not f.get("paste") or k["kind"] != "text": continue
        me = f"{who}: field {f['field']}"; text = str(f.get("value") or "kit-paste-7")
        await pg.evaluate(CLIP, text); await pg.keyboard.press(f"{MOD}+C"); await pg.evaluate("() => document.getElementById('kit-clip').remove()")
        err = await click(loc)
        if err: t.fail(f"{me}: paste not checked: the field could not be clicked: {err}"); continue
        await pg.keyboard.press(f"{MOD}+A"); await pg.keyboard.press(f"{MOD}+V"); got = await loc.evaluate(VALUE)
        if not got: t.fail(f"{me}: paste is blocked: after a real paste of {text!r} the field is empty")
        elif "".join(str(got).split()) != "".join(text.split()): t.look(f"{me}: the paste arrived changed: {text!r} was pasted, the field holds {got!r}")
        else: t.ok(f"{me}: paste is allowed")
    # the failed submit
    wrong = [i for i, f in enumerate(fields) if "invalid" in f]; empty = not wrong
    if empty: wrong = [i for i, (f, k) in enumerate(zip(fields, facts)) if f.get("required", k["required"])]
    if not wrong: t.fail(f"{who}: the failed submit not checked: no field has an \"invalid\" value and none is required"); return
    if not await fresh(v, t): return
    typed = {}
    for i, (f, k, loc) in enumerate(zip(fields, facts, locs)):
        val = None if empty else f["invalid"] if i in wrong else f.get("value")
        if val in (None, "", False): continue
        try: await fill(pg, loc, k["kind"], val)
        except Exception as e: t.fail(f"{who}: field {f['field']}: the failed submit not checked: it could not be typed: {str(e).splitlines()[0][:100]}"); return
        if i not in wrong and f.get("keep", True): typed[i] = val
    if await submit.evaluate(OFF): t.fail(f"{who}: the failed submit not checked: with the invalid values in, the submit control is disabled, and nothing says what is missing"); return
    await pg.evaluate(SNAP); err = await click(submit)
    if err: t.fail(f"{who}: the failed submit not checked: the submit control could not be pressed: {err}"); return
    if not await settled(pg, C, where=who): t.bad += 1; return
    r = await pg.evaluate(AFTER, {"form": x["form"], "fields": [{"sel": f["field"]} for f in fields], "wrong": wrong, "attrs": ATTRS, "near": NEAR, "summary": x.get("summary") or F.get("summary", "[data-error-summary], .error-summary")})
    how = "sent empty" if empty else "sent with the invalid values"
    if not r["form"] or any(r["fields"][i] is None for i in range(len(fields))):
        t.fail(f"{who}: not checked: {how}, the form or one of its fields is no longer on the page: were the invalid values accepted?"); return
    for i, val in typed.items():
        me = f"{who}: field {fields[i]['field']}"; got = r["fields"][i]["value"]
        if got == val or (isinstance(val, str) and isinstance(got, str) and "".join(got.split()) == "".join(val.split())): t.ok(f"{me}: {how}, it still holds what was typed")
        elif got in ("", False, None): t.fail(f"{me}: lost what was typed: {how}, {val!r} is gone" + HIGH)
        else: t.look(f"{me}: {how}, what was typed changed: {val!r} became {got!r}")
    if not typed: t.look(f"{who}: kept not checked: {how}, no field held a valid value to keep (give the fields a \"value\", and one an \"invalid\")")
    for i in wrong:
        me = f"{who}: field {fields[i]['field']}"; g = r["fields"][i]
        if g["invalid"] != "true": t.fail(f"{me}: {how}, aria-invalid is not set on the invalid field")
        else: t.ok(f"{me}: {how}, aria-invalid is set")
        if g["tied"]:
            e = min(g["tied"], key=lambda k: k["px"])
            if e["px"] > NEAR: t.fail(f"{me}: the error tied to the field ({e['text']!r}) is {e['px']} px away from it, over {NEAR} px")
            else: t.ok(f"{me}: the error {e['text']!r} is tied to the field by {e['by']} and sits {e['px']} px from it")
        elif g["near"]: t.fail(f"{me}: an error shows near the field ({g['near'][0]!r}) but is not tied to it: none of {', '.join(ATTRS)} points to it")
        elif g["bubble"]: t.fail(f"{me}: no error shows in the page near the field: the only message is the browser's own bubble ({g['bubble'][:50]!r}), which leaves by itself")
        else: t.fail(f"{me}: {how}, no error shows near the field (nothing new within {NEAR} px, nothing tied to it)")
    if r["on"] == r["first"] or r["summary"]: t.ok(f"{who}: after the failed submit the focus is on {'the error summary' if r['summary'] else 'the first invalid field'}: {r['focus']}")
    else: t.fail(f"{who}: after the failed submit the focus is on {r['focus']}, not on the first invalid field ({fields[r['first']]['field']}) nor in an error summary")

async def main():
    t = Tally("forms"); forms = F.get("list") or []
    if not forms: t.fail("not checked: the config declares no forms.list"); return t.done()
    eg = Egress()   # the browser reaches only the targets: other hosts are blocked and listed at the end
    async with async_playwright() as p:
        b = await launch(p)
        async for v in each_item(b, eg, t, forms, "forms"): await one(v, t, v["x"])
        await b.close()
    sent = eg.report(); return t.done() and sent

sys.exit(0 if asyncio.run(main()) else 1)
