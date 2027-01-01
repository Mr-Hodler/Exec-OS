# Print and build: how an outward document is rendered and proven

Read by `investor-pitch-ops`, `collateral-pitch-ops`, `investor-relations-ops` and `engineering-stack-report` before producing any PDF, deck or HTML. The page-flow mechanics are the RealEstate-OS build notes, mirrored word for word in `investor-pitch-ops` as `references/build-notes.md`; this file adds the readability floor and the fallbacks that the RealEstate-OS notes assume away.

## Readability floor, printed

A first teaser at 6 to 7 pt in light grey was rejected on sight: unreadable on paper. Minimums, checked on the output:

| Element | Minimum |
|---|---|
| Body text | 8.5 pt |
| Tables | 8 pt |
| Notes | 7.5 pt |
| Sources | 7 pt |
| Grey text | no lighter than `#374151` |

- Dense tables in a sans with tabular figures (Arial or the brand's sans), so columns of numbers align. **Every table has its column widths set**: the long column wide, the short ones narrow; left to the default, rows double in height and the page count breaks.
- **Print the document in greyscale before delivery** and read every chart: a series distinguished only by hue is a series nobody can read on a printer.
- One idea per slide or block, a chart or a stat block instead of a paragraph where the content is a number.

## Documents: the default Google style

Where the issuer has no brand tokens, a memo, a dossier, a letter or a report looks like a file made by hand in Google Docs with the default style: **the built-in styles only (Title or Heading 1, Heading 2, Normal text), Arial 11, left aligned.** No serif body, no justified text. A link is blue (`#1155CC`) and underlined, set on a word (a name, a short label), never a raw URL in a sentence. With a brand, the brand's fonts and text colours replace those, and nothing else changes.

**No AI-style decoration, with or without a brand**, in documents and workbooks alike: no small grey label above a heading (kicker, eyebrow), no spaced capitals, no grey micro title, no coloured section band, no title row above a table, no merged header, no decorative rule. **In a document a table header is bold and has no fill.**

## Workbooks: clean, but designed

A working list or a model looks "nice and well made, not exaggerated":

- **Arial 10, black text. Header row bold on a soft grey-blue fill `#E3E8EF`**, frozen, filter on. **Rows banded white and `#F7F9FB`.**
- **Status and timing columns as soft chips** by conditional format, nothing else coloured: green `#D9EAD3` on `#274E13` (done, answered, now), amber `#FCE8B2` on `#7F6000` (partly, first signal, next), red `#F4CCCC` on `#990000` (late, missed, blocked). No dark band, no coloured tab, no blue text that is not a link.
- **The opening tab is the most important tab, and it depends on what the workbook is for**: the summary of a strategy, a dashboard with the key figures and the first months, a risk overview, a simple roadmap, a pipeline's list of what to do now. A one-page dashboard, usable at a glance: blocks on a grid, numbers by formula, a native chart where a picture says it faster (our own point in the one accent, the rest grey), named for what it shows. The finding goes in a formula cell above the chart, because a chart title linked to a cell is not drawn by every spreadsheet program. Never a legend, an index or a read-first text: those go in a `Notes` tab at the end.
- **File and tab titles say what is inside**; cell and header text as short as the meaning allows.
- **On a file that already exists natively, the look is applied in place** (conditional format, header fill), never by rebuilding it: people may have edited it since.

**No internal id in a document meant for people**: names only.

**Open the rendered file before delivery** and look for anything outside this standard: in a document any fill, in a workbook any colour beyond the header, the banding and the chips, a grey label, an odd font, a merged header. Remove it.

## Page count is part of the spec

Any edit can change pagination. The build **asserts the expected page count and fails if it differs**; the expected count is set deliberately, not read off the output. **A length the reader asked for ("two pages at most") is that expected count**, checked on the exported PDF, never estimated from words.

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

Single file, no external assets at view time. Charts as base64 PNG or inline SVG; fonts system-safe or embedded. The look comes from the issuer's brand tokens where they exist; otherwise a document follows the default Google style above and an HTML page neutral ink and grey, never a colour that reads as a brand choice.
