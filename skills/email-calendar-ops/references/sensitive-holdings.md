# The privacy pass on sensitive holdings

**Read this before** Part 5, which runs only when the profile's `sensitive_holdings` section turns it on.

**Why.** A mailbox is read by whoever gets into it: a compromised account, a device left open, a person nearby. It must not let them learn what the person holds, with whom, how much, or reconstruct addresses and habits. Whoever knows that can make the person a target: tailored phishing, a phone-number takeover, extortion. **The risk is possession, not the topic**: a person known for working on a subject is not exposed by the subject, but by records of what they own.

## Scope

The profile names the class of holdings, the accounts in scope (all their folders: inbox, archive, labels, sent) and the accounts excluded with the reason (a company mailbox under retention, an account where the topic is the person's job). Outside scope nothing is deleted by this pass, except an email in an excluded work account that is clearly personal and in the class, which is listed, not deleted.

## A. Removed at any age, read or not, receipts and confirmations included

- Records from the providers of the class (platforms, brokers, custodians, cards, on and off ramps, their tax tools): transactions, deposits, withdrawals, orders, liquidations, identity verification, second-factor and passkey changes, email or password changes, support tickets, terms updates, account restrictions. **The nature of the email decides, not the sender list**; the profile's examples are a start, not a limit.
- Newsletters, trading signals, market analysis, promotions and commercial invitations from that world.
- Orders and shipping of devices or accessories used for custody: they reveal possession and the home address together.
- Messages between people, sent ones included, that hold addresses, amounts or balances of the person's own holdings, screenshots of portfolios, their own tax discussion on the class, recovery material.

## B. Before removing: save the tax value

An attachment with tax value (annual statement, year-end balance, annual declaration, sale confirmation) is saved to the vault first (`filing-and-vault.md` §2), in the sub-folder the profile names for the class, then the email is removed. **No quantity or amount of the holdings in the file name.** Tax value only in the body, no attachment: remove, and add a briefing line "scarica lo statement <anno> dall'app di <fornitore>".

## C. Recent security alerts

A new login, a withdrawal, a second-factor or email change, a restriction or a request for tax data in the last 7 days: one 🔴 line **with no amount and no address** ("<fornitore>, richiesta di prelievo del 12/10: verifica che sia tua"), then removed in the same run. Seen a week later, it is still useful as a sign of compromise.

## D. Not removed automatically: listed for a decision

Conversations with people where the class is the topic but without possession, amounts or addresses (analysis, events, awards, financial products offered, projects): listed in `🔐 Da decidere` by group with a count. The person decides with "elimina n".

## E. Protected matters win

A matter the profile protects stays, even when it holds third parties' addresses.

## F. The bin

Mail providers keep deleted mail in the bin for a period and anyone in the account can read it. When the pass removed something, the run closes with a reminder to empty the bin of that account; the skill never empties it.

## G. At the source

Propose a client rule (from the providers of A to the bin) and, for providers still in use, moving the registration to a dedicated address used for nothing else. Both only on a yes.

## H. Other exposure: flagged only

Emails with identity numbers, scans of identity documents, balances of securities or accounts in clear in the body, recovery keys or codes still valid: one line each in `🔐 Esposizione`. Never removed without a yes.

## Checks for this file

- [ ] The pass ran only on accounts in scope, with tax attachments saved before removal and no amount in any file name.
- [ ] Every recent alert a 🔴 line without amount or address.
- [ ] Topic-only conversations listed, not removed; protected matters untouched; exposure flagged, not removed.
- [ ] Bin reminder given when anything was removed.
