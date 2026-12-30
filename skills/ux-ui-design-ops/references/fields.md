# Fields

**Read this before** specifying, reviewing or fixing any field a person types into or chooses from. How a form validates, sends and is left: `forms.md`. **A default here applies only where the project has no token or decision** (`design-system-rules.md` §7); the criteria cited are a standard.

## 1. What every field does

| Rule | Check |
|---|---|
| **A visible label on every field**, still in sight while typing. A placeholder is an example, never the label | type one character in each field: its label is still there |
| **Label and control are one target.** A press on the label acts on its field, its box or its switch | each label pressed |
| **The field declares what it holds** (an email, a number, a date, a phone), so the phone opens the right keyboard | each field tapped on a phone |
| **Its text on a phone is large enough that the browser does not zoom in** (`page-and-settings.md` §2) | each field tapped: the page stays as it was |
| **Autofill is allowed and paste is never blocked**, a password and a one-time code included (`accessibility-and-speed.md` §1, criterion 3.3.8) | fill from the browser's saved data; paste into each field |
| **A password can be shown** while it is typed, by a control that has a name and says which state it is in | type, show, hide, with the keyboard only |
| **Required and optional are marked one way** in the whole product, in words, on the fewer of the two | two forms compared |
| **A format is shown before the error**, and the usual ways of writing a value are accepted: spaces, separators, capitals, the locale's decimals (`address-and-locale.md` §2) | the same value typed three usual ways |
| **Focus on load only on a desktop**, and only where typing is the one thing to do there. On a phone it opens the keyboard over the page before the person has read it. An overlay the person opened still takes the focus, on any device (`overlays-and-icons.md` §2) | each form opened at the phone width: no keyboard by itself |
| **The limits are the schema's** (`data-edges.md` §1) | the limit typed, and the limit plus one |

Enter, and a character still being composed by an input method: `forms.md` §3.

## 2. In the screen spec

Per field, in the Text section (`screens-and-states.md` §1): the label, what it holds, required or optional, the format, its limits and where they were read, each error in real words, and its choice for a long value (`worst-case-data.md` §2).

## 3. Who measures

`forms_check.py` of `app-quality-ops` measures, on each listed field: a programmatic label (a placeholder or a title is not one), the declared type, autofill hint and keyboard hint the kit config expects, and a paste made with real keys (`app-quality-ops/references/craft-checks.md`). **It does not see**: whether the label stays in sight, which keyboard a real phone opens, the password control, focus on load, the zoom of a phone browser. Those are tried by hand, on a phone where one is at hand, or listed as not verified.

## Checks for this file

- [ ] Every field: a visible label that is one target with its control, the right keyboard, autofill, paste.
- [ ] Passwords can be shown; required and optional marked one way; formats shown before the error.
- [ ] No focus on load at the phone width; no zoom on tapping a field.
- [ ] Each field's limits read from the schema and typed.
- [ ] The spec lists every field with its label, format, limits, errors and long-value choice.
- [ ] What `forms_check.py` cannot see was tried by hand, or listed as not verified.
- [ ] A default of this file applied only where the project has no token or decision.
