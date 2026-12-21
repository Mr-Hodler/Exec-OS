# Unsubscribe and rules at the source

**Read this before** Part 8. The aim is less noise at the source, not only cleaner mail downstream: one rule at the source is worth ten clean-ups.

1. **Find the recurring automatic senders** that make noise, with how many emails each sent in the last four weeks.
2. **`✂️ Da disiscrivere`, one line per sender:** sender · domain · emails per month · action. Only two actions are shown:
   - **DISISCRIVI:** pure marketing, no transactional value. Safe.
   - **DISATTIVA NOTIFICHE:** a service the person uses that sends too much: do not unsubscribe, reduce the notifications in the account's settings, and say where.
   - Senders to **keep** (they also send receipts, invoices or service messages) are neither proposed nor shown.
   - Account security alerts from the mail provider itself stay as they are: no rule, no unsubscribe.
3. **Only new or recurring senders**, in one line when there is nothing else to say ("3 nuovi mittenti: X, Y, Z. Dì 'disiscrivi tutti' o i numeri").
4. **Memory:** a sender proposed in the second or third run in a row carries `⚠️ già segnalato N volte`.
5. **Never unsubscribe without an explicit yes.** Close by offering to do it on the senders the person approves. If the client cannot find the message to unsubscribe from, say so.
6. **Propose client rules** (filter → action) for senders that keep coming back. Rules already approved are in the profile's `source_rules`, with their date, and are not proposed again; the profile's `sender_rules` say how a sender is handled when no client rule exists.

## Checks for this file

- [ ] Only DISISCRIVI and DISATTIVA NOTIFICHE lines shown, each with a count.
- [ ] No unsubscribe and no rule executed without a yes; approved rules not proposed again.
