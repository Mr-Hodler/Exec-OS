# Clean-up: the closed list

**Read this before** Part 4 of every run. It runs every time, without confirmation, because the volume is high; it deletes only what is listed here, plus the profile's `always_bin`.

## 1. What goes to the bin: machine junk only

1. One-time codes, verification links and PINs, expired.
2. Login alerts, new-device notices, second-factor notices, once past (a recent one that may signal an intrusion goes to 🔴 first, Part 5 of SKILL.md where it applies).
3. Password resets, "confirm your email", welcome and activation messages.
4. Marketing: newsletters, promotions, discounts, referral offers, automatic digests, "write a review", commercial invitations, cold follow-ups from brokers and sellers (domains, lead generation).
5. Transient notifications: "card updated", privacy policy updated, social notifications, "viewed your profile", downtime notices, shipping notices for parcels already delivered, "billing info received", message-centre notices, market or rating alerts from brokers.
6. Automatic support acknowledgements ("your request was received"), satisfaction surveys, auto-replies and out-of-office messages.
7. **Calendar notifications**, once answered or older than 10 days. Subjects such as: `Invitation:` · `Updated invitation:` · `Updated invitation with note:` · `Invito:` · `Invito aggiornato:` · `Invitation from an unknown sender:` · `Invito da un mittente sconosciuto:` · `Accepted:` · `Accettato:` · `Accettata:` · `Tentatively Accepted:` · `Declined:` · `Rifiutato:` · `Canceled:` · `Canceled event:` · `Canceled event with note:` · `Proposed new time:` · `Notifica: <evento>`, from any calendar system. **Exceptions, kept:** a meeting in the next 10 days with its answer still open (stays, goes to the briefing); a subject starting `Re:` or `Fwd:` with text written by a person (a conversation); an invitation written by hand ("invito a pranzo con…", "invito come speaker").
8. Sharing and comment notifications from document tools (shared with you, share request, folder shared, invitation to edit, comment, mention). **Exception:** an action item assigned to the person by a mention stays and goes to 🔴.
9. Shipping status for parcels delivered or cancelled. The receipts and invoices of the same order stay and are filed.
10. Evident phishing (a sender imitating a bank, a wallet or a service from a foreign domain): marked as spam, no link clicked, reported in the briefing.

The profile's `always_bin` adds categories (a whole kind of personal mail the person wants gone, always), each with the date the person said it; such a category overrides the other protections except starred, reminded and protected matters.

## 2. Never deleted

Receipts, invoices, account movements, statements, contracts, medical reports, tax documents, anything from an authority, a bank, a notary or an insurer, emails from real people, anything ambiguous. Logistics of an event the person decided not to attend: archived, not deleted.

## 3. Unread, by kind

| Kind | Unread means |
|---|---|
| A real person | never touched; it stays and goes to the briefing |
| A document (receipt, invoice, movement, booking, statement) | filed anyway (it is archived, not deleted) and listed in 📥 with its folder |
| Machine junk | deleted at once, even if recent |
| Starred or reminded | never touched, read or not |

**Backlog over 21 days:** conversations closed or overtaken are archived even if unread, documents are filed. What stays in the inbox: starred, protected matters, future events, open invoices or payments, emails from real people without a reply (listed in 🤔).

## 4. Large inboxes: by sender

Over about 500 emails, never page through chronologically: filter by sender or domain. Noise concentrates in a few senders and one filter catches hundreds. The profile's `noise_senders` are checked by name every run.

## 5. The clean-up report

- In chat: only the 🧹 Pulizia block of `briefing-and-answers.md` §1. The detail below goes to the log.
- Grouped by sender or kind with a count and a date range: "Alert di sicurezza 2019 to 2024 → 16 nel cestino", "Estratti broker 2023 to 2025 → 14 in <cartella>".
- **Never a list of message identifiers.** Identifiers go only in the log, or on a single item when the person asks to check it.
- An action blocked waiting for approval is described by groups and counts.

## Checks for this file

- [ ] Only closed-list categories and the profile's `always_bin` went to the bin; no real person, no document of value, nothing starred or protected.
- [ ] Unread documents filed and listed; unread people untouched.
- [ ] The report grouped by sender with counts; no identifiers in chat.
