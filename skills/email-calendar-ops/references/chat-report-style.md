# Chat report style

**Read this before** writing any chat report of `email-calendar-ops`. It is this skill's report layout: it fixes **how the chat report looks**; `references/briefing-and-answers.md` fixes **what goes in each block**. Plain words throughout: a code or an identifier never inside a sentence, no padding.

The goal: a complete report that reads like a designed page, calm to the eye, every line aligned. The layout is learned once and the same thing sits in the same place every run.

## 1. Hierarchy, always the same

| Level | Used for | Form |
|---|---|---|
| H1 | the title, once | `# <emoji> <Titolo> · <giorno> <data>` |
| Dashboard | right under the H1 | a quote of 2 lines: the counts, then `Prima cosa: <azione>` |
| `---` | before every H2 | always, with a blank line above and below |
| H2 | a block (urgent, a context, the week, the closing) | `## <emoji> <Nome>`, optionally `· <short facts>` after it |
| H3 | a group inside a block (a type of action, a day) | `### <Gruppo>`, optionally `· <short facts>` after it, no emoji |
| Item | one action | numbered list line (§3) |

Never skip a level (no H3 without its H2), never bold text in place of a heading, never a heading with nothing under it, except a day heading that carries its facts (§4). A blank line before and after every heading.

## 2. Emoji: few, fixed, one meaning each

Emoji are signposts, not decoration. **Only on H1 and H2**, plus ⚠️ on conflict items. Nothing on H3, nothing on items, nothing in the dashboard except 🔴 before the urgent count.

- H1: one emoji for the report's subject (📬 mail, 📈 markets, ✈️ travel).
- H2 blocks: 🔴 Urgenti · 📅 Settimana · 🧹 Pulizia · 📊 Numeri · 📝 Note.
- H2 contexts: ⬜ private, then 🟦 🟩 🟨 🟪 for the work contexts, in the order the skill or profile lists them.
- Items: ⚠️ only on a calendar conflict.

## 3. The item

```
n. **<Oggetto>** · <Verbo e cosa fare> · *<perché: cifra, data, conseguenza>*
```

- Three parts in this order, ` · ` between them. The object in bold, the action plain and starting with its verb, the reason in italics.
- One line on a phone where possible, never more than two.
- Numbers run once across the whole report, never restarting, so the person can answer by number. Only actions are numbered.
- Items of a group form a tight list.

## 4. Alignment: no loose lines

**Inside a block, every line is a list item.** A plain line next to a numbered list sits at a different indent and breaks the column. So information that is not an action never stands on its own line:

- facts about a group or a day go **in its H3**, after ` · `: `### Mer 16 · Consulente A alle 14:00 (Drive)`. A day with only facts is just its heading;
- totals of a block go **in its H2**: `## 🧹 Pulizia · 72 nel cestino · 23 in cartella · 52 in archivio`;
- the log file name and other run facts go **in the dashboard**.

## 5. Never

Tables in the report (they break on a phone), bullets, nested lists, plain lines between list items, paragraphs of explanation, message identifiers or links, a preamble before the H1, a comment after the last block. The technical detail goes to the skill's log or file.

## 6. Skeleton

```
# 📬 Briefing · lunedì 14 dicembre

> 🔴 **5 urgenti** · 22 azioni · 3 conflitti · inbox 594 · log email-log-2026-12-14.md
> Prima cosa: copri il deficit sul conto del broker.

---

## 🔴 Urgenti

1. **Broker** · Copri il deficit sul conto · *dall'8/12 possono chiudere posizioni*

---

## 🟦 Azienda A

### Approva

2. **Repository** · Accetta l'invito di un collega · *repo del progetto B*

---

## 📅 Settimana

### Lun 14 · Evento A alle 18:15

3. ⚠️ **Evento A ed Evento B** · Scegli dove andare · *si sovrappongono alle 18:15*

### Mer 16 · Consulente A alle 14:00

---

## 🧹 Pulizia · 72 nel cestino · 23 in cartella · 52 in archivio

4. **Disiscrivi?** · Mittente A, Mittente B · *7 email in 4 giorni*
```

## 7. Using it from a scheduled task

A scheduled task whose prompt is plain text: add one line, `Formatta il report finale secondo lo stile di email-calendar-ops/references/chat-report-style.md (plugin Exec OS)`, and say which blocks it should have (which H2, which H3, what is urgent).

## Checks for this file

- [ ] One H1, dashboard quote under it, `---` before every H2, H3 only inside an H2, blank lines around headings.
- [ ] Emoji only on H1, H2, the urgent count and conflict items.
- [ ] Every item `n. **Oggetto** · Verbo… · *perché*`; one numbering across the report, actions only.
- [ ] No plain line inside a block: facts in the H3 or H2, run facts in the dashboard.
- [ ] No table, no bullets, no identifiers, nothing before the H1 or after the last block.
