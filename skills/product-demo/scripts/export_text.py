#!/usr/bin/env python3
"""Export the visible text of a page, tab by tab, for the independent pass.

    python3 -B export_text.py <page>.html <out-folder>

It opens the page in a headless browser with the network off, turns on the page's fast mode where there is one,
and writes one text file per tab: everything a viewer can read on it, with the rows that open on a click opened.
Where the text depends on a choice it writes one more file per choice: per variant on the prototype tab of a page
that compares ways, and per state of the assumption switch. A page of this engine and a page built by hand both
work: tabs are the engine's own, or the elements a hand-built page marks with data-export-tab. Where the page
offers an export (a page built by hand that includes scripts/export_snippet.js), it is written as export.json,
for build_demo.py --check-export.

It reads only the page. It refuses a page that is not a file on disk or is a symbolic link, an output folder that is
a symbolic link, and any request beyond the page itself; it never installs anything (scripts/preflight.py says what
is missing). The reader of the export is someone who did not write the page (references/independent-pass.md).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

MISSING = ("export_text needs a headless browser driver, the Python package 'playwright' with its Chromium, and it is not here. "
           "Run scripts/preflight.py: it says what is missing and how the operator installs it. Nothing was installed.")
TEXT = """(sel) => { const e = document.querySelector(sel); if (!e) return [];
  return String(e.innerText || '').split(/\\n+/).map(s => s.replace(/\\s+/g, ' ').trim()).filter(Boolean); }"""
OPEN = """(sel) => { const e = document.querySelector(sel); if (!e) return 0; let n = 0;
  e.querySelectorAll('[aria-expanded="false"]').forEach(b => { b.click(); n++; }); return n; }"""
HAND = """() => [...document.querySelectorAll('[data-export-tab]')].map(e => {
  const st = e.getAttribute('style'); if (!e.getClientRects().length) e.style.setProperty('display', 'block', 'important');
  const t = String(e.innerText || '').split(/\\n+/).map(s => s.replace(/\\s+/g, ' ').trim()).filter(Boolean);
  if (st === null) e.removeAttribute('style'); else e.setAttribute('style', st);
  return [e.getAttribute('data-export-tab'), t]; })"""


def safe(s, n: int = 200) -> str:
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "…"


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "x"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", help="the page: a file on disk")
    ap.add_argument("out", help="the folder to write the text files into")
    a = ap.parse_args()
    if "://" in a.page:
        sys.exit("the page is a file on disk, not an address: nothing is fetched")
    page = Path(a.page).expanduser()
    if page.is_symlink() or not page.is_file() or page.suffix.lower() not in (".html", ".htm"):
        sys.exit(f"the page is a file on disk ending in .html, and not a symbolic link: {safe(a.page)}")
    out = Path(a.out).expanduser()
    if out.is_symlink():
        sys.exit("the output folder is a symbolic link: nothing written")
    try:
        from playwright.sync_api import sync_playwright, Error as BrowserError
    except ImportError:
        sys.exit(MISSING)
    out.mkdir(parents=True, exist_ok=True)
    url, asked, said, files = page.resolve().as_uri(), [], [], []

    def write(name: str, lines: list) -> None:
        p = out / name
        if p.is_symlink():
            sys.exit(f"an output file is a symbolic link: {safe(p)}")
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files.append((name, sum(len(re.findall(r"[^\W_]+", s)) for s in lines)))

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except BrowserError as e:
            sys.exit(MISSING + f" ({safe(str(e).splitlines()[0], 160)})")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, offline=True, accept_downloads=False, service_workers="block")

        def gate(route):
            if route.request.url == url:
                route.continue_()
            else:
                asked.append(route.request.url)
                route.abort()
        ctx.route("**/*", gate)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: said.append(str(e)))
        pg.on("console", lambda m: said.append(m.text) if m.type == "error" else None)
        pg.goto(url)
        for _ in range(60):
            if pg.evaluate("() => !window.productDemo || window.productDemo.ready === true"):
                break
            pg.wait_for_timeout(50)
        pg.evaluate("() => { if (window.productDemo && typeof window.productDemo.fast === 'function') window.productDemo.fast(true); }")
        engine = pg.evaluate("() => !!window.productDemo")
        states = pg.locator(".asw button").count() if engine else 0

        def engine_tabs(suffix: str) -> None:
            n = pg.locator(".tab").count()
            if n == 0 and pg.locator(".pg").count():       # a deck: one file per page
                for i in range(pg.locator(".pg").count()):
                    lines = pg.evaluate(f"() => String(document.querySelectorAll('.pg')[{i}].innerText || '').split(/\\n+/).map(s => s.replace(/\\s+/g, ' ').trim()).filter(Boolean)")
                    write(f"{i + 1:02d}-page{suffix}.txt", lines)
                return
            if n == 0:
                write(f"01-page{suffix}.txt", pg.evaluate(TEXT, "#app"))
                return
            for i in range(n):
                pg.locator(".tab").nth(i).click()
                pg.wait_for_timeout(80)
                tid = pg.evaluate("() => { const s = document.querySelector('section.on'); return s ? s.getAttribute('data-v') : ''; }") or f"tab{i + 1}"
                pg.evaluate(OPEN, "section.on")
                write(f"{i + 1:02d}-{slug(tid)}{suffix}.txt", pg.evaluate(TEXT, "section.on"))
                cols = pg.locator("section.on .cmpc").count()
                if cols and not suffix:                      # the prototype tab: what each way shows on the left device
                    for k in range(pg.locator("section.on .cmpc").first.locator(".seg button").count()):
                        pg.locator("section.on .cmpc").first.locator(".seg button").nth(k).click()
                        pg.wait_for_timeout(80)
                        name = pg.locator("section.on .cmpc").first.locator(".seg button").nth(k).inner_text()
                        write(f"{i + 1:02d}-{slug(tid)}@{slug(name)}.txt", pg.evaluate(TEXT, "section.on .cmpc .pi"))
                    pg.locator("section.on .cmpc").first.locator(".seg button").first.click()
        if engine:
            engine_tabs("")
            for k in range(1, states):
                pg.locator(".asw button").nth(k).click()
                pg.wait_for_timeout(80)
                engine_tabs("@" + slug(pg.locator(".asw button").nth(k).inner_text()))
            if states:
                pg.locator(".asw button").first.click()
        else:
            got = pg.evaluate(HAND)
            if not got:
                write("01-page.txt", pg.evaluate(TEXT, "body"))
            for i, (tid, lines) in enumerate(got):
                write(f"{i + 1:02d}-{slug(tid or 'tab')}.txt", lines)
        x = pg.evaluate("() => typeof window.productDemoExport === 'function' ? window.productDemoExport() : null")
        if isinstance(x, str):
            (out / "export.json").write_text(x + "\n", encoding="utf-8")
        browser.close()
    write("index.txt", [f"{n}  {w} words" for n, w in files] + ([f"export.json  written: check it with build_demo.py --check-export {out / 'export.json'}"] if isinstance(x, str) else []))
    for n, w in files[:-1]:
        print(f"wrote   {n}  {w} words")
    if isinstance(x, str):
        print(f"wrote   export.json: python3 -B build_demo.py --check-export {safe(out / 'export.json')}")
    if asked or said:
        sys.exit(f"the page asked for {len(asked)} thing(s) beyond itself and raised {len(said)} error(s). First: {safe((asked + said)[0])}")


if __name__ == "__main__":
    main()
