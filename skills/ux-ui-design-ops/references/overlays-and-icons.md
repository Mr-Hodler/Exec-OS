# Overlays and icons

**Read this before** opening anything over the page: a dialog, a panel, a menu, a tooltip, a passing message. Icons and images: `icons-and-images.md`.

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
| **One modal layer at a time.** Never a dialog on a dialog: the second step replaces the content of the first, or the first closes. **A side panel is not a modal layer** (on a phone, where it fills the screen, it is a page): a confirmation raised from it is allowed, and when it closes the focus returns to the control in the panel | every path that opens a second layer |
| **An overlay is never clipped by its container.** A menu, a tooltip or a list of choices opened near an edge, or inside an area that scrolls, shows whole | each one opened from the last row, at the edge, at the narrowest width |
| **The title uses the words of the control that opened it** (`interface-copy.md` §3) | compared |
| **On a phone a dialog becomes a sheet.** The content scrolls inside, the actions stay in sight, the field in use stays above the keyboard | opened at the phone width, with the longest content |
| **The open item is in the address** (`address-and-locale.md` §1) | reload with the panel open |

## 3. Small layers

- **A tooltip names or hints.** It is never the only place of something needed, never holds a control, and shows on focus as on pointer (`motion-and-speed.md` §3). **Its delay counts only for the first of a group**: moving on to the next control shows that one's tooltip at once.
- **A message that leaves by itself confirms, and nothing more.** Never an error (`forms.md` §2), never the only way to undo (`dangerous-actions.md` §4). It is announced to assistive technology and covers no control.
- **A menu** closes with Escape, returns the focus, and holds its dangerous entry last and apart (`dangerous-actions.md` §3).

## 4. Icons and images

`icons-and-images.md`. Two of its rules bear on every overlay: an icon-only control, the close mark included, has a name for assistive technology; an icon stands alone only when everybody knows it.

## 5. Who measures

`overlay_focus.py` of `app-quality-ops` opens each listed overlay with a real click and measures: focus inside, focus held, a modal layer declared to assistive technology, Escape and the close control, focus returned (`app-quality-ops/references/craft-checks.md`). **It does not see**: what a screen reader really reads, the click outside, a second layer on the first, the title against the words of the control, the address, the shape on a phone, what was typed and is lost on closing. Those are tried by hand: its green is not proof.

## Checks for this file

- [ ] In place, a panel and a page tried before any dialog.
- [ ] Every overlay, keyboard only: focus in, held, returned; Escape and a visible control close it; never two modal layers; nothing typed lost.
- [ ] A confirmation from a panel returns the focus to the panel; no overlay clipped by its container.
- [ ] No error and no only-undo in a message that leaves by itself; no needed fact only in a tooltip.
- [ ] What `overlay_focus.py` cannot see was tried by hand.
- [ ] A default of this file applied only where the project has no token or decision.
