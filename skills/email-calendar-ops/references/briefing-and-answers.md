# The briefing and the person's answers

**Read this before** writing a briefing (Part 1) and before acting on the person's numbered answers (Answer mode).

## 1. The report: complete, clean, structured

**How it looks** is fixed by `references/chat-report-style.md`: read it first (hierarchy H1, dashboard, `---`, H2, H3; the emoji palette; the item line; what is never in a report). **This section fixes what goes in each block** of the mail briefing.

The report is **complete**: every action the run found, nothing pushed to the log to save space. Completeness comes from structure, never from long lines. It is written in the person's language.

### The blocks, always in this order

1. **H1** `# 📬 Briefing · <giorno> <data>`, then the dashboard quote:
   - line 1: `🔴 **<n> urgenti** · <n> azioni · <n> conflitti · inbox <n> · log <file>`
   - line 2: `Prima cosa: <the first urgent action>.`
2. **H2 `🔴 Urgenti`.** Everything that costs money, access or a deadline if left until tomorrow: a margin call, a failed payment, a security notice, an approval blocking others, a passed deadline. Pulled out of its context, shown here once, never repeated below. No H3 inside.
3. **One H2 per context**: `⬜ Privato` first, then the work contexts with 🟦 🟩 🟨 🟪 in the order of the profile's `accounts` (the profile may name the square for each). The context is decided by the **matter**, not by the account it arrived on: a GitHub bill for a company repo received on a private address goes under that company. A context with nothing to do is not written.
4. **Inside a context, one H3 per type of action**, no emoji, in this order and only those present: Paga · Approva · Rispondi · Decidi · Verifica · Configura · Leggi. Within a group, items where a person waits or a deadline falls within 7 days come first.
5. **H2 `📅 Settimana`.** One H3 per day of the horizon that has something that matters, with its facts in the heading: `### Lun 14 · Evento A alle 18:15 (Persona A, Persona B)` (external meetings with who, travel, deadlines). Under it, only the numbered ⚠️ conflicts of that day with a proposal; a day without conflicts is just its heading. Events proposed from the mail close the block under `### Da mettere in agenda?`, numbered, each with date, time and target calendar. Routine and focus blocks are never listed.
6. **H2 `🧹 Pulizia · <n> nel cestino · <n> in cartella · <n> in archivio`**, totals in the heading. Under it only numbered items: the unsubscribe proposal, and the bin reminder (only if the privacy pass removed something) as `**Cestino** · Svuota il cestino di <account> · *<why>*`.

### Content of an item

- The item line of `chat-report-style.md` §3: `n. **<Oggetto>** · <Verbo e cosa fare> · *<perché>*`. No plain line inside a block (§4 of that file). The object is the counterpart or the platform (IBKR, Coupa, Paride Oggioni).
- A technical notification is translated into the action and its consequence, so the person never has to open it.
- A draft ready in the client: the reason ends with `(bozza pronta)`; a candidate with `(dimmi <cosa manca> e la scrivo)`.
- Same-kind items on one platform are one item (three "was this you?" notices on one account, five requests on GitHub).

### Never in the report, always in the log

The self-check, documents filed or moved unread, attachments saved, the decisions the run took, what it did not process (unless it blocks an action above), totals beyond the Pulizia line, message and event identifiers, explanations of method. The privacy pass appears only when it asks a decision or flags exposure.

**Rules of the summary.** An item unchanged since the last run does not come back, unless it is an overdue 🔴.

## 2. Numbers on actions only

Every action carries one progressive number across the whole report (Urgenti, contexts, Settimana, Pulizia), never restarting, so the person can answer "a posto 2, 5", "metti in agenda 26" or "disiscrivi 28". Dashboard, day headings, informative lines, totals and the log line carry no number.

## 3. The answer vocabulary

| The person writes | It means |
|---|---|
| `a posto 2, 5` | Handled by them. Not proposed again until a new message arrives in that thread, then it returns marked 🔁 nuovo messaggio. **Nothing moves**: it stays where it is |
| `bozza 3` | Write that draft (`drafts.md`) |
| `snooze 4 al 12/12` | Snooze until that date |
| `archivia 6` · `elimina 7` | Do it (an "elimina" on a document of value is confirmed once) |
| `ok` on a group | Noted, no action |
| `accetta 8` · `rifiuta 9` · `forse 10` | Answer that invitation, after showing it once (`calendar.md` §7) |
| `metti in agenda 11` | Create the proposed event, after showing calendar, time, attendees and visibility |
| `prepara 12` | Expand the meeting's preparation: threads, open points, documents |
| `disiscrivi 21, 22` | Unsubscribe those senders |
| `elimina tutto di <mittente>` | Delete the sender's emails and the private replies inside those threads (search by subject too): a marketplace thread is not half junk |

An `a posto` answered in an attended run is added to the profile's `handled` list with the date; it is pruned when its thread has been quiet for 90 days.

## 4. Deadlines

A callback date, a promise to get back, an offer valid until confirmation by a date: compute the days elapsed every run; a passed one goes to 🔴 Urgenti. A missed callback weighs more than an unread email.

## 5. Calendar

The week ahead has its own reference, `calendar.md`. A missed event the person registered for, or a clash with a commitment already accepted, goes to 🔴 Urgenti; the rest sits in 📅 Settimana under its day.

## Checks for this file

- [ ] `chat-report-style.md` read and followed: one H1, dashboard, `---` before every H2, H3 only inside an H2, palette emoji only.
- [ ] Blocks in the order of §1; no empty block; urgent items only in 🔴 Urgenti; contexts by matter; actions grouped by type in the fixed order; no plain line inside a block.
- [ ] One progressive number on actions only.
- [ ] Nothing in the report that belongs to the log.
- [ ] Every deadline computed in days; every passed one in 🔴; every `a posto` respected.
