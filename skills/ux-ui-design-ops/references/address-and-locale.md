# State in the address, locale and plurals

**Read this before** specifying a view that is filtered, sorted, paged, split in tabs or opened on one item, and before writing any text that carries a date, a number, a currency or a count.

## 1. The state lives in the address

**A link reproduces the view, and Back restores it.** The screen spec names what of the view is in the address.

| In the address | Never in the address |
|---|---|
| filters, the sort, the page, the active tab, the open item or panel, the chosen period; the searched text, when it is not about a person | a secret or an access token, personal data, the text of a search for a person, the text of a form being typed, what is passing: an open menu, a pointer state |

| Rule | Check |
|---|---|
| **The address alone gives the view, and reload keeps it** | paste it in another window, as the same role: same filters, sort, tab and open item; reload with a panel open |
| **A search for a person keeps its text out of the address**: the session restores it, so Back and reload give the view, and a shared link opens the list unfiltered. A default the project file can change, asked of the owner once (`project-file.md` §2) | search a name, open a result, go Back: the text is there; no name in the address |
| **Back goes where the person calls "before".** A change of place (a tab, an item opened, a page) adds a step; a refinement in place (a filter, a letter typed in a search) replaces the current one. A default, where the project decided nothing | filter five times, open an item, Back twice |
| **Back keeps the position and the filters** (`structure.md` §3) | scroll far down, open an item, go back |
| **A navigation is a real link.** It has an address, opens in a new tab, can be copied, and shows where it leads. What changes something is a control, not a link (`interaction-rules.md` §1) | open every navigation in a new tab |
| **A shared address meets the role that opens it**: signed out, the person signs in and lands on the view (`flows.md` §2); without the right, the no-permission page (`structure.md` §3) | the address opened signed out, and as each role |
| **A meaningless value in the address is ignored**: the default view, never an error page | change a value by hand |

## 2. Locale

| Rule | Check |
|---|---|
| **Dates, times, numbers and currencies are formatted by the person's locale, through the platform's formatter, never by hand.** No date glued from pieces, no separator typed into a string | change the locale: day and month order, separators and the currency's place change by themselves |
| **Locale and language are two choices.** A person may read one language and write dates the way of another country; both follow the person (`flow-file.md` §2). **The language comes from the browser or from the person's choice, never from where they are** | language changed, formats kept; the product opened from another country |
| **A date that the order alone could mislead writes its month in letters** | one date read by two people of two countries |
| **A relative date has its absolute one a step away, and becomes absolute after about a week** (a default). A time says its zone where people in several zones read it | "2 days ago" on pointer, focus and tap; an item a month old |
| **An amount carries its currency**, and is never converted in silence | each amount read alone |
| **Input accepts the locale's way** of writing a number and a date (`fields.md` §1) | a decimal typed both ways |
| **Order and search follow the language**: accents, capitals | a list with accented names, sorted |

## 3. Plurals and sentences

| Rule | Check |
|---|---|
| **Plurals by the language's own rules**, through the plural forms of the translation tool. Some languages have more than two. Never "item(s)", never "1 items" | the counts 0, 1, 2, 5 and 21, in every language |
| **Zero has its own words** where they read better: "No items" | the count at zero |
| **A sentence is translated whole**, with named placeholders, never glued from pieces: the order of words changes with the language | `i18n_keys.py` finds placeholders that differ (`interface-copy.md` §6) |

Longer translations: `worst-case-data.md` §1. Safe areas: `page-and-settings.md` §3. Right-to-left: `right-to-left.md`.

## Checks for this file

- [ ] The address pasted elsewhere gives the view; reload and Back keep it, position and filters included.
- [ ] No secret, personal data, searched name or typed text in an address; the search rule asked once, recorded.
- [ ] Every navigation opens in a new tab; a shared address tried signed out and as each role.
- [ ] Locale changed: formats follow, none written by hand; language never taken from the place.
- [ ] Plurals at 0, 1, 2, 5 and 21 in every language; no sentence glued from pieces.
- [ ] A default of this file applied only where the project has no token or decision.
