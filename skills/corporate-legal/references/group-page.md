# The group page: building the proposal

**Read this before** running `scripts/build_group_page.py`, filling its data file, or delivering the page it builds. What the page must say is in `group-proposal.md`.

## 1. The script

One JSON file in, one HTML page out. Standard library only; the same data gives the same bytes.

| Step | Command | Rule |
|---|---|---|
| The shape to fill | `--template` | every key, every allowed word, every label |
| An example | `--sample` | an invented group, filled |
| Build | `--data group.json --out corporate-group-proposal.html` | refuses to replace a file without `--force`; prints the sections, the words, the amounts marked illustrative, the open decisions and, per chart, the ownership lines that cross |
| Test | `--selftest`, plus `--render --keep <dir>` | the render opens the page in Chromium where Playwright is installed: desktop, phone, dark, PDF |

## 2. The data

- **Head:** `title`, `subject`, `status` (`state`, `revision`, `date`, `prepared_by`, `for`, `validation`), `language`, `accent` (one colour as `#RRGGBB`, the issuer's where a brand exists), `labels`.
- **One object per section**, in the order of `group-proposal.md` §2: `current`, `cost`, `target`, `companies`, `roles`, `money_flow`, `pay`, `before_after`, `protections`, `brand`, `unchanged`, `sequence`, `decisions`. A section left out is not printed. Each takes an `intro` and `notes`.
- **`current` and `target`:** `owners` (people and outside holders), `entities` (`id`, `name`, `form`, `seat`, `role`, `does`, `income`, and `status`: `existing`, `new`, `changed`, `later`, `closes`), `holdings` (`owner`, `entity`, `pct`, and `kind`: `control`, `minority`, `contract`), `unowned`, `outside`. On `current`, `source` says where ownership was read and when.
- `companies` without rows is filled from `target`.
- **`money_flow.steps`:** `title`, `text`, `from`, `to`, `amount`, `source`. **`before_after.rows`:** `item`, then `today` and `with_group`, or `unchanged`.
- **`sequence.phases`:** `name`, `entry`, `exit`, and `steps` (`what`, `act`, `filing`, `owner`, `due`, `depends_on`, `status`, `irreversible`), copied from the `Restructuring` tab: a `phase gate` row gives the phase, the other rows its steps.
- **`decisions.rows`:** `decision`, `options`, `who`, `by`, `status`.
- **End:** `next` (five lines at most, each with owner and date), `counsel_must_confirm` (seven at most), `sources`.

**Refused, with the reason:** an unknown key; an em or en dash; a holding that names an unknown id, or holdings that form a circle; an open decision without `who` and `by`; more than seven boxes on one level, or more than five levels.

`labels` replaces any heading, column title or fixed sentence, the notice and the closing line included, to write the page in the reader's language. A translated notice still says: proposal, to verify with a lawyer and a tax adviser, illustrative figures fix nothing.

## 3. What it draws

Every chart is drawn twice, wide and narrow; the page shows the one that fits the screen and prints the wide one.

| Chart | Wide | Narrow |
|---|---|---|
| **Structure**, today and proposed | boxes by level, holders above what they hold; each line in its own lane, the percentage beside it | one box per row, indented under its main holder, every holder written in the box |
| **Money flow** | numbered steps down the page: who pays whom, the amount, one line of why | the same |
| **Before and after** | the item, then today and with the group side by side; what is unchanged across both | the item above the two columns |

- A company: name, form, seat, role. `new` or `changed`: a heavier border in the accent, and the word. `later` or `closes`: a dashed border, and the word. A person or outside holder: rounded corners.
- Lines: ownership solid, a minority holding dashed, a contract without shares dotted. With three holders or more, they are written in the box.
- **Apart, under the chart:** what has no owner today; what stays outside the group.
- A line says where today's ownership was read, or that it was not checked; the proposed chart says it is a proposal.
- Tables keep their column widths; on a phone each row becomes a labelled block.

The look is fixed: Arial, ink and one accent, sentence case, no label above a heading; light or dark by the reader's setting, always light in print. No script, no link, nothing loaded (`standards/safe-operation.md` R7).

## 4. Before it is delivered

1. **Read the build report.** Over 2,400 words: cut text, not sections. Lines that cross: look at the chart; put like companies in one box ("Project companies, one per project"), or draw the lower part as its own page.
2. **Open it at desktop and at phone width.** No clipped text, no box on a box, no sideways scroll.
3. **Print it to PDF**, A4, from the browser or with Chromium (`standards/print-and-build.md`). Count the pages: one per section at most, no heading alone at the foot of a page.
4. **Read the charts in greyscale**: new, later and the kinds of line must still tell apart.
5. Run line 11 of the short checklist of `standards/verification.md`.

The page is a draft in the restricted folder. The user shares it.

## Checks for this file

- [ ] Built from a data file kept beside the page; nothing edited in the HTML by hand.
- [ ] The build report read: words, illustrative amounts, crossing lines.
- [ ] Looked at on desktop, on a phone width and as PDF; pages counted.
- [ ] No script, link or outside resource in the page.
