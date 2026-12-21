# Filing by nature, and the document vault

**Read this before** Part 6 (§1) and Part 7 (§2).

## 1. Filing into the person's folders

- **Only finished emails are filed.** An email waiting for a reply or under review is never moved.
- **The criterion is the nature of the document, not the sender.** The profile defines each folder by what goes in it.
- **Bias:** an email whose content serves no purpose is not filed into a folder; in doubt, it stays in the inbox.
- **Competing folders** are settled by the profile's `anti_overlap` question (for example: "is it a movement of money or the management of an account, or does it concern an instrument held?") and its fixed exceptions, then by `precedence`.
- **Open matter:** documents of a matter still running (a transfer in progress, a dispute, an order not delivered) stay in the inbox until it closes, even though they are documents; the briefing says so.
- **Protected matters** listed in the profile are never touched by automatic clean-up or filing; their calendar notifications may go.
- **A contract found in the mail** (a draft to review, a signed copy, a notice under one) is named in the briefing for `contract-ops`, which owns the register; here it is filed by its nature like any other document.
- **Accounts without folders:** plain archive.
- Moving into an existing folder needs no yes. **Creating, renaming, merging or deleting a folder, or moving mail already filed, does.**

## 2. The document vault

When the profile names a vault, every attachment with value for it is saved there, so that at the end of the year the person finds everything already named and in place.

**Where.** The profile's path when the folder is mounted (a name with accented characters can fail when typed: match it with a pattern instead). Not mounted, typically in a scheduled run: **do not skip**, save through the drive connector into the folder identifier the profile gives, in the right year and sub-folder, creating a missing sub-folder. If the drive refuses, list the files to save in the briefing and carry on.

**Year.** The year the document refers to, not the year it arrived: a statement for one year received in January of the next belongs to the first. A missing year folder is created with the profile's full sub-folder structure.

**Sub-folder.** The profile's structure (for a tax vault, for example: salary, securities, bank accounts, other accounts, pension savings, invoices issued, medical costs, property costs, the authority's decisions). In doubt on year or sub-folder: do not save, flag.

**Name.** The profile's pattern (for example `<YYYY-MM>_<Issuer>_<type>[_<amount>].pdf`), consistent with files already there. Never an amount of a sensitive holding.

**Procedure.**
1. Download the attachment through the client.
2. Check duplicates: the same name, or the same checksum, as a file already there → not written again, reported "già presente".
3. Write the file to its destination.
4. Check it exists and is larger than zero.
5. Never overwrite, move, rename or delete a file already in the vault.
6. Then the email follows the normal rules: filed, or removed by the privacy pass.

**What not to save:** everyday receipts (rides, shopping, subscriptions) and travel documents. Professional expenses that may be deductible (hardware, training, unreimbursed work travel) are not saved: proposed in one briefing line.

**Report:** section `🗂️ Allegati salvati`, one line per file: sub-folder, file name. Identifiers in the log.

**A vault on the same provider as the mailbox** protects from a look into the mail, not from a stolen account. Say so once when the profile sets it up; the person decides on an encrypted vault.

## Checks for this file

- [ ] Only finished emails filed, by nature; open and protected matters left in place.
- [ ] Every vault file under the year it refers to, in its sub-folder, named by the pattern, checked for duplicates, verified larger than zero; nothing overwritten.
