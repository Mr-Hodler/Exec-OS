# Print and build: how an outward document is rendered and proven

Read by `investor-pitch-ops`, `collateral-pitch-ops`, `investor-management-ops` and `engineering-report` before producing any PDF, deck or HTML. The page-flow mechanics are the RealEstate-OS build notes, mirrored word for word in `investor-pitch-ops` as `references/build-notes.md`; this file adds the readability floor and the fallbacks that the RealEstate-OS notes assume away.

## Readability floor, printed

A first teaser at 6 to 7 pt in light grey was rejected on sight: unreadable on paper. Minimums, checked on the output:

| Element | Minimum |
|---|---|
| Body text | 8.5 pt |
| Tables | 8 pt |
| Notes | 7.5 pt |
| Sources | 7 pt |
| Grey text | no lighter than `#374151` |

- Dense tables in a sans with tabular figures (Source Sans 3 or the brand's sans), so columns of numbers align.
- **Print the document in greyscale before delivery** and read every chart: a series distinguished only by hue is a series nobody can read on a printer.
- One idea per slide or block, a chart or a stat block instead of a paragraph where the content is a number.

## Page count is part of the spec

Any edit can change pagination. The build **asserts the expected page count and fails if it differs**; the expected count is set deliberately, not read off the output.

```python
from pypdf import PdfReader
pages = len(PdfReader(out).pages)
assert pages == EXPECTED, f"pagination changed: {pages} pages, expected {EXPECTED}"
```

## Renderer: WeasyPrint, else Chromium

WeasyPrint is not always installed. Check first; if it is missing, render with Chromium through Playwright, which handles the same HTML and CSS paged media for this purpose:

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(f"file://{html_path}")
    page.pdf(path=out, format="A4", print_background=True,
             margin={"top": "14mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
```

Text from any source is inserted escaped. A renderer runs offline: it fetches nothing but the build folder and inline data, and runs no script from the content.

**Measure the space left, do not guess it.** Before printing, run in the page:

```js
const pages = [...document.querySelectorAll('.page')];
pages.map(p => {
  const last = [...p.querySelectorAll('*')].reduce((m, e) => Math.max(m, e.getBoundingClientRect().bottom), 0);
  const footer = p.querySelector('footer')?.getBoundingClientRect().top ?? p.getBoundingClientRect().bottom;
  return Math.round(footer - last);   // px free above the footer; negative means overflow
});
```

Where neither renderer is available, say so, deliver the HTML, and state which checks were run on the DOM instead (element counts, overflow by the snippet above, placeholders found).

## Decks

- Build with the `pptx` skill, or the Slides artifact type when the session offers it and no file format was named.
- **Every slide is rendered to an image and viewed before the file is saved**; the check prints `slides rendered and viewed: N of N, overlaps fixed: K`.
- A PDF goes beside every pptx, by default.
- The file name names the reader: `investor-deck`, `credit-memo`, `sales-deck`, never `pitch-deck`.

## Self-contained

Single file, no external assets at view time. Charts as base64 PNG or inline SVG; fonts system-safe or embedded. The look comes from the issuer's brand tokens where they exist, otherwise neutral ink and grey, never a colour that reads as a brand choice.
