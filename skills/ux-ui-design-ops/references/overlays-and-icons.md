# Overlays and icons

**Read this before** opening anything over the page (a dialog, a panel, a menu, a tooltip, a passing message), and before choosing or reviewing an icon.

## 1. A dialog is the last resort

Tried in this order, and the first that does the job is taken:

| Order | Where | For |
|---|---|---|
| 1 | **In place**: the row, the field or the card changes where it is | light actions (`interaction-rules.md` §2) |
| 2 | **A panel** beside the work, the list still in sight | reading or editing one item among many (`screen-composition.md` §5) |
| 3 | **A page** of its own | long work (`screen-composition.md` §2) |
| 4 | **A dialog** | a decision that must be taken before anything else: the confirmation of an irreversible action (`dangerous-actions.md` §1), a choice without which the task cannot go on |

## 2. Rules of every overlay

| Rule | Check, with the keyboard only |
|---|---|
| **Focus moves in** when it opens: to the first field, or to the safe control | the first Tab after opening lands inside |
| **Focus is held.** In a dialog, Tab stays inside, and the page behind is out of reach for the keyboard and for assistive technology | Tab twenty times |
| **Focus returns to the control that opened it.** If that control is gone, to the nearest place that makes sense | close it: where is the focus? |
| **Escape and an explicit control both close.** A click outside closes only what holds no input. Where something was typed, the guard of `forms.md` §4 answers first | type, then press Escape |
| **One overlay at a time.** Never a dialog on a dialog: the second step replaces the content of the first, or the first closes | every path that opens a second layer |
| **The title uses the words of the control that opened it** (`interface-copy.md` §3) | compared |
| **On a phone a dialog becomes a sheet.** The content scrolls inside, the actions stay in sight, the field in use stays above the keyboard | opened at the phone width, with the longest content |
| **The open item is in the address** (`address-and-locale.md` §1) | reload with the panel open |

## 3. Small layers

- **A tooltip names or hints.** It is never the only place of something needed, never holds a control, and shows on focus as on pointer (`motion-and-speed.md` §3).
- **A message that leaves by itself confirms, and nothing more.** Never an error (`forms.md` §2), never the only way to undo (`dangerous-actions.md` §4). It is announced to assistive technology and covers no control.
- **A menu** closes with Escape, returns the focus, and holds its dangerous entry last and apart (`dangerous-actions.md` §3).

## 4. Icons

| Rule | Check |
|---|---|
| **One family and one weight**, at the sizes of the design system | the icons of a screen side by side: one hand drew them |
| **An icon alone only for the few everybody knows**: close, search, add, menu, back. Every other one goes with its word. The product's own notions have no known picture | cover the words: a person new to the product names each icon. Each one missed gets its word |
| **Never an emoji as an icon.** It changes with the device and ignores the theme and the colour roles | search the visible strings for emoji |
| **An icon-only control has a name for assistive technology**, in the words of its tooltip, and the target size of `accessibility-and-speed.md` §1 | `a11y_axe.py`, then a screen reader |
| **A decorative icon is hidden from assistive technology** | read the screen with a screen reader: no stray picture named |
| **An icon takes the colour of its text role.** It gets its own colour only when it carries a state, with its word | icons with a colour of their own, counted |
| **One icon, one meaning, everywhere** | the icons listed with their meanings: none has two, no meaning has two icons |
| **Icons sit in one column**, in a box of fixed width, at a fixed distance from the word (`hierarchy-and-layout.md` §2) | a line drawn through a list of entries |
| **An icon that adds nothing goes.** One before every title is decoration (`generic-signs.md` §4) | remove it: is anything lost? |
| **A directional icon is mirrored in a right-to-left language** (`worst-case-data.md` §1) | back and next, in that language |

A missing icon is proposed in `system-gaps.md`, from the design system's family; none is borrowed from another.

## Checks for this file

- [ ] In place, a panel and a page tried before any dialog.
- [ ] Every overlay, keyboard only: focus in, held, returned; Escape and a visible control close it; never two layers; nothing typed lost.
- [ ] No error and no only-undo in a message that leaves by itself; no needed fact only in a tooltip.
- [ ] Icons of one family and weight; no emoji.
- [ ] Each icon alone is one everybody knows; each icon-only control has its name and its target size.
- [ ] One icon per meaning, in one column, in the colour of its text.
