# State in the address, locale and plurals

**Read this before** specifying a view that is filtered, sorted, paged, split in tabs or opened on one item, and before writing any text that carries a date, a number, a currency or a count.

## 1. The state lives in the address

**A link reproduces the view, and Back restores it.** The screen spec names what of the view is in the address.

| In the address | Never in the address |
|---|---|
| filters and the searched text, the sort, the page, the active tab, the open item or panel, the chosen period | a secret or an access token, personal data, the text of a form being typed, what is passing: an open menu, a pointer state |

| Rule | Check |
|---|---|
| **The address alone gives the view** | paste it in another window, as the same role: same filters, sort, tab and open item |
| **Reload keeps the view** | reload on a filtered page with a panel open |
| **Back goes where the person calls "before".** A change of place (a tab, an item opened, a page) adds a step; a refinement in place (a filter, a letter typed in a search) replaces the current one. A default, where the project decided nothing | filter five times, open an item, press Back twice |
| **Back keeps the position and the filters** (`structure.md` §3) | scroll far down, open an item, go back |
| **A navigation is a real link.** It has an address, opens in a new tab, can be copied, and shows where it leads. What changes something is a control, not a link (`interaction-rules.md` §1) | open every navigation in a new tab |
| **A shared address meets the role that opens it**: not signed in, the person signs in and lands on the view (`flows.md` §2); without the right, the no-permission page (`structure.md` §3) | the same address opened signed out, and as each role |
| **A value in the address that means nothing is ignored**, and the default view is shown, never an error page | change a value by hand |

## 2. Locale

| Rule | Check |
|---|---|
| **Dates, times, numbers and currencies are formatted by the person's locale, through the platform's formatter, never by hand.** No date glued from pieces, no separator typed into a string | change the locale: the order of day and month, the separators and the place of the currency change by themselves |
| **Locale and language are two choices.** A person may read one language and write dates the way of another country; both follow the person (`flow-file.md` §2) | language changed, formats kept |
| **A date that the order alone could mislead writes its month in letters** | one date read by two people of two countries |
| **A relative date has its absolute one a step away**, and a time says its zone where people in several zones read it | "2 days ago" on pointer, focus and tap |
| **An amount carries its currency**, and is never converted in silence | each amount read alone |
| **Input accepts the locale's way** of writing a number and a date (`forms.md` §1) | a decimal typed both ways |
| **Order and search follow the language**: accents, capitals | a list with accented names, sorted |

## 3. Plurals and sentences

| Rule | Check |
|---|---|
| **Plurals by the language's own rules**, through the plural forms of the translation tool. Some languages have more than two. Never "item(s)", never "1 items" | the counts 0, 1, 2, 5 and 21, in every language |
| **Zero has its own words** where they read better: "No items" | the count at zero |
| **A sentence is translated whole**, with named placeholders, never glued from pieces: the order of words changes with the language | `i18n_keys.py` finds placeholders that differ (`interface-copy.md` §6) |
| **A count agrees with the items** (`interaction-rules.md` §5) | the number against the rows |

## 4. Room

- **Room for a translation 30 to 40 percent longer** (`worst-case-data.md` §1). A control grows with its text.
- **Safe areas on a phone.** Nothing sits under the notch, the rounded corners, the home indicator or the keyboard; a fixed bar adds the safe area to its own height, and the last row stays readable above it (`screen-composition.md` §5). On a test copy at a phone width this is checked on a device frame; a real phone is listed as not verified, unless one was used.

## Checks for this file

- [ ] The address pasted elsewhere gives the same view; reload keeps it; Back restores position and filters.
- [ ] No secret, personal data or typed form text in an address.
- [ ] Every navigation opens in a new tab; no link that changes something.
- [ ] A shared address tried signed out and as each role.
- [ ] Locale changed: dates, numbers and currencies follow, none written by hand.
- [ ] Plurals tried at 0, 1, 2, 5 and 21 in every language; no sentence glued from pieces.
- [ ] Longer translations fit; safe areas checked, or listed as not verified.
