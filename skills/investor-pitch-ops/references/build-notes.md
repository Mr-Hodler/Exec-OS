<!-- MIRROR of RealEstate-OS `skills/investor-teaser/references/build-notes.md` at commit 6f1953c, synced 2026-11-04. Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below (business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is installed, otherwise follow the routing table in the Exec-OS skill that cites this file. -->

# Build notes — PDF and HTML deliverables

Hard-won mechanics. These are not preferences; each one cost a wrong delivery at least once.

## Page-flow engines split content in specific ways

- **Flex containers do not fragment across pages.** In HTML-to-PDF renderers (WeasyPrint and similar), a multi-column flex block that doesn't fit jumps *entirely* to the next page, leaving a hole. Any multi-column layout that must break across pages is built with `<table>` and `vertical-align: top`, not flex. Use flex only inside a block that is guaranteed to fit on one page.
- **Long tables** need `thead` repetition and row-level `break-inside: avoid`, or a row splits across the page break.
- Keep a figure and its caption in the same `break-inside: avoid` wrapper, or they separate.

## Assert the page count in the build

Any text edit can change pagination. The build step must **assert the expected number of pages and fail if it doesn't match** — otherwise a two-page teaser ships as three and nobody notices until the recipient opens it.

```python
from pypdf import PdfReader
pages = len(PdfReader(out).pages)
assert pages == EXPECTED, f"pagination changed: {pages} pages, expected {EXPECTED}"
```

Treat the expected count as part of the spec, updated deliberately — not as a value you read off the output.

## Measure overflow, don't guess it

When content spills, measure how much instead of trimming blindly: render at low DPI and scan for the last non-blank row.

```bash
pdftoppm -r 60 -png out.pdf page      # then scan rows with numpy for the last ink
```

One second of measurement replaces several rounds of cut-and-check.

## Verify global replacements on the render, not the source

Renaming a party or a term across a document leaves grammatical wreckage — verbs, articles and agreements still matching the old word. `grep -c "old term"` proves the string is gone; it says nothing about whether the sentences still parse. **Read the rendered output**, or have the verification pass do it (`deal-validator` Mode B, check 7).

## Self-contained output

Single file, no external assets. Charts as base64 PNG (matplotlib) or inline SVG; fonts either system-safe or embedded. A teaser that renders differently on the recipient's machine is a teaser you cannot control.
