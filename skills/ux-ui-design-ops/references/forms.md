# Forms

**Read this before** specifying, reviewing or fixing any screen where a person types, chooses and sends: a field, a form, a sign-in, a filter with input. Sends and deletes that cannot be taken back: `dangerous-actions.md`.

## 1. Fields

| Rule | Check |
|---|---|
| **A visible label on every field**, still in sight while typing. A placeholder is an example, never the label | type one character in each field: its label is still there |
| **The field declares what it holds** (an email, a number, a date, a phone), so the phone opens the right keyboard | each field tapped on a phone |
| **Autofill is allowed and paste is never blocked**, a password and a one-time code included (`accessibility-and-speed.md` §1, criterion 3.3.8) | fill from the browser's saved data; paste into each field |
| **Nothing already given is asked again** in the same process (criterion 3.3.7) | the flow walked: no value typed twice |
| **Required and optional are marked one way** in the whole product, in words, on the fewer of the two | two forms compared |
| **A format is shown before the error**, and the usual ways of writing a value are accepted: spaces, separators, capitals, the locale's decimals | the same value typed three usual ways |

## 2. Validation and errors

| Rule | Check |
|---|---|
| **Validate when the person leaves the field, never while they type it the first time.** A field that showed an error is checked again at each change, so the error leaves the moment it is fixed | type a wrong value slowly: no error before leaving. Correct it: the error goes at once |
| **The error sits under its field** and says what to do (`interface-copy.md` §4). It is tied to the field for assistive technology, and marked by text or shape, never by colour alone | each error read alone, and announced with its field |
| **After a failed submit, a summary on top takes the focus**: how many errors, each one a link to its field | submit empty, keyboard only: focus on the summary, each link lands in its field |
| **What was typed is kept after a failure**: a refusal by the server, a lost network, an expired session | fill, cut the network, submit, restore it: nothing typed again |
| **An error never lives in a message that leaves by itself.** It stays until fixed | wait a minute: it is still there |

## 3. Sending

| Rule | Check |
|---|---|
| **The submit control is never disabled in advance.** Pressed with something missing, it says what is missing and moves the focus there: the no-mute-control rule (`interaction-rules.md` §2). "Disabled with its reason" (`screens-and-states.md` §3) is for a state or a permission that forbids the action, never for input not yet complete | submit with each required field empty in turn |
| **A double submit changes nothing.** The control shows in progress from the first press, and the same send is accepted once (`flow-file.md` §2) | double click, double tap, Enter twice: one result |
| **Enter sends a short form; in a field of several lines it is a new line.** It never triggers a dangerous control (`dangerous-actions.md` §2) | Enter pressed in every kind of field |

## 4. Leaving

| Rule | Check |
|---|---|
| **Unsaved changes are guarded.** First choice: the draft is kept, so going back loses nothing (`flow-file.md` §2). Where it cannot be kept, leaving asks, in words that name what is lost ("Discard the changes to this item?"), with staying as the default choice | type, then go back, follow a link, close the tab, press Escape in a panel: the draft is there, or the question comes |
| **The guard is silent on a form nobody touched** | open and leave: no question |

## 5. Long forms

| Rule | Check |
|---|---|
| **Steps the person recognises**, with progress: which step of how many, and their names | the progress read at any step |
| **A way back that keeps every value**, those of later steps included | three steps on, two back, forward again: all there |
| **Each step validates on its own**; the last shows what will be sent, each part with its way to edit | an error of step one never shows first at the end |

A form left midway is resumed, and its steps and fields are counted (`flow-file.md` §2, `flows.md` §4). The screen spec lists, per field: the label, what it holds, required or optional, the format, each error in real words.

## Checks for this file

- [ ] Every field: a visible label, the right keyboard, autofill, paste; nothing asked twice.
- [ ] No error before the field is left; each under its field, saying what to do; none in a message that leaves.
- [ ] Failed submit, keyboard only: the summary takes the focus and links to each field.
- [ ] After each kind of failure, everything typed is still there.
- [ ] Submit never disabled in advance; a double submit gives one result.
- [ ] Unsaved changes kept or guarded; a long form goes back and forward with every value.
