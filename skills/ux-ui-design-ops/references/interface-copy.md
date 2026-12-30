# Interface copy

**Read this before** writing or changing any word a person reads on a screen: labels, titles, errors, empty states, confirmations, messages sent by the product. The words are part of the design of the screen.

## 1. When the words are written

- **With the flow, not after.** The step table of a flow already carries the names of the actions; the screen spec carries every word.
- **Real words, never filler.** A spec with placeholder text is not finished.
- **In the language files** where the product uses them, under the keys the project already has.
- **In the user's languages together.** A change of text touches every language in the same piece of work.

## 2. One thing, one name

The names table of the project's `structure.md` is its glossary: one name per thing, everywhere, with the variants never to use. Two menu entries with different names that open the same address are one thing with two names.

- Where the product has language files, the terms and their forbidden variants are entered in `i18n.glossary` of the kit config, so `i18n_keys.py` of `app-quality-ops` finds a stray variant (`app-quality-ops/references/texts-and-languages.md`).
- A renamed thing is renamed in every copy at once (`divergences.md` §4).
- **At each release, search for the texts left old**: names, addresses and durations that a decision changed.

## 3. Controls

| Rule | Check |
|---|---|
| **A control says the action and its object**: "Delete draft", "Send invitation", never "Clear", "Continue", "OK" alone | read alone, out of context, it says what changes |
| **The label and what opens use the same words.** A control that says "Invite a colleague" opens a form titled "Invite a colleague" | each control and the title it opens, compared |
| **A better name before an explanation.** A helper text is added only where no name can carry the meaning | remove the helper: is the control still clear? |
| **A ready-made choice says in one line how it differs from the standard** | chosen without opening it |
| **A disabled control says why**, in sight, and a role that may not act sees who can | every disabled control read |

## 4. Errors and empty states

- **An error says what happened, why, whether the work is safe, and what to do.** It names the rule really broken ("this name is already used by another item"), never the validator's generic sentence ("invalid value").
- **No technical code in visible text.** Check: search the visible strings for error codes, status numbers, internal names and stack words. The count is zero.
- **An empty state says what the screen is for and gives the first action.** "No result" says what was searched and how to widen it.
- **A message from an outside service** shown to the person is in the product's language and brand, with a way on (`flows.md` §2).

## 5. Words that tell the truth

- **Unverified data says so**, beside the value: "not verified", "stated by" and who, where that matters.
- **A missing value is never worded as another fact.** An absent figure reads "not entered", never a phrase that promises it exists.
- **Technical values become words**: a raw zero, an internal state name, a code. In every language and in every place the value appears: tables, print, embedded pages, messages.
- **Yes, no and unknown have three wordings.** So do zero, empty and not yet entered.
- **Counts agree with the items**, and a step done is never listed as to do.

## 6. Lengths and languages

- Every text is tried in the longest language and with the longest real value, where a line can break: buttons, menu entries, table headers, chips.
- A text shortened with dots has a way to be read in full (`worst-case-data.md` §2). Plurals, dates and numbers: `address-and-locale.md`.
- Missing, empty and untranslated keys, and placeholders that differ between languages, are found by `i18n_keys.py`. The visual pass in each language is in `app-quality-ops/references/texts-and-languages.md`.

## 7. Tone

The voice comes from the brand (Founder-OS `brand-system`), applied and never changed here. Where none exists: plain words, short sentences, the person addressed directly, no blame in an error, no exclamation. `design:ux-copy` is a grid for a pass over a finished screen, not a source of names.

## 8. What is delivered

The words live in the screen spec and in the language files, once. A change of copy outside a screen change is listed as a table: key or place, old text, new text, each language, the reason. In Fix loop the change is made in every language, and the tests that look for the old words are found and updated before closing (`fix-loop.md` §4).

## Checks for this file

- [ ] Every word of the screen written, real, in every language of the product.
- [ ] One name per thing; the glossary and `i18n.glossary` agree; no stale name after a decision.
- [ ] Each control read alone says action and object; label and title match.
- [ ] Each error says what, why, whether the work is safe, what to do; no technical code in sight.
- [ ] Unverified, missing, zero and unknown each worded apart; technical values in words everywhere.
- [ ] Longest language and longest value tried; `i18n_keys.py` run, or said not run.
