# The company books and the commercial register

**Read this before** reading the commercial register or preparing a filing with it, checking the books a company keeps, or answering an examiner (Registers and books mode; the health check).

## 1. The records of one entity

| Record | Shows | Kept by | Dated in |
|---|---|---|---|
| **Commercial register** (the official register) | name, seat, purpose, capital, directors, signatories and how they sign, auditor, date of the articles | the authority; read, never written | `Entities`: `Register read`, `Next check` |
| **Share register**, or register of members | who holds each share (`registers.md` §2) | the board | `Books` |
| **Register of beneficial owners** | the persons behind the holders, where the law asks for one | the board, or whoever the law names | `Books` |
| **Minutes book of the shareholders** | every meeting and written resolution, in order, signed | chair or secretary | `Books` |
| **Minutes book of the board** | the same, for the board | secretary | `Books` |
| **Register of resolutions** | every decision, its owner, done or not | this skill | the `Resolutions` tab |

Which the law requires for this form of company, in what form, signed by whom and kept how long is read at run time, per entity. Until read, `Required` is `not verified`.

## 2. The commercial register

**What it shows today.** Open it at its own address (`standards/legal-sources.md`), read the entry, write the date in `Entities`. Compare with our records field by field: a difference is a gap.

**What must be filed when something changes.** For each change, read which filing the law asks for, its form, documents, signatories and deadline, and what is published:

- name, seat, purpose, duration;
- capital: increase, reduction, classes of shares, amount paid in;
- directors, signatories and their mode of signing, the auditor;
- any amendment of the articles;
- a merger, split, conversion or transfer of assets (`restructuring.md`);
- dissolution and liquidation;
- beneficial owners, where they are reported to an authority.

Per filing, one pack: application, resolution and minutes, amended articles, the declarations and signatures required, and what the notary or counsel adds. **This skill never files.** The deadline is a row of `Calendar`, kind `filing`.

**Our records follow the register.** `Entities`, `Authority` and the books are updated the day it shows the change, and the new extract is kept. From when a change takes effect is read.

## 3. The books

One row of `Books` per book and entity: `Kind`, `Required` with its `Basis`, `Kept by`, `Where`, `Form`, `Last entry`, `Reconciled`, `Next check`, `Owner`, `Status` (`kept`, `missing`, `not required`).

- **An entry rests on its document** (`registers.md` §2). A minutes book holds every meeting and circular resolution of the period, numbered, signed as the articles ask, papers attached.
- **Minutes against `Resolutions`:** every row has its minutes, every minute its rows.
- **Beneficial owners:** who must report, to whom, by when and what the company keeps is read. A holder who has not reported is a gap, never a guess at who stands behind.
- **Where and who:** one named keeper per book; the place, a restricted folder or a physical location, written so a successor finds it. A book only one person can reach is a gap.
- Two versions of one book: the signed one rules; the other is marked a copy.

## 4. Once a year, and after every change

1. Official register, share register and cap table: `registers.md` §1.
2. Signatories: official register against `Authority`.
3. Minutes books: complete against `Resolutions` and against the meetings the articles require.
4. Each `Books` row: `Reconciled` takes the date, `Next check` the next one; a `missing` book becomes a row of `Calendar`, kind `gap`.

A change: of capital, a transfer, a new director or signatory, a restructuring step.

## 5. What an examiner asks to see

An auditor, a bank, an investor's or buyer's counsel, an authority. Ready per entity, for the period they name:

- a current extract of the commercial register and the articles in force;
- the share register and, for every entry back to incorporation, the document behind it;
- the register of beneficial owners, where required;
- the minutes of the shareholders and of the board: signed, in order, no gap in the numbering;
- for every capital change and every grant: the resolution, the filing, the entry;
- the signing powers and powers of attorney in force;
- the last reconciliation, with its date.

What is missing is listed for counsel with what rebuilding it takes. **Nothing is recreated with an earlier date.**

## 6. In the health check

`Company books` on `Company at a glance` reads `act` on a `missing` book, `watch` on one `not reconciled` or past its check. A missing book the law requires is a `critical` gap; `Required` still `not verified`, an `important` one.

## Checks for this file

- [ ] Official register read for every entity, date written, differences listed.
- [ ] Every filing prepared as a pack, its form, signatories and deadline cited or `not verified`; nothing filed.
- [ ] Every book has a row: required or not with its basis, a keeper, a place, a reconciliation date.
- [ ] Minutes and `Resolutions` agree; missing books on `Calendar`.
- [ ] Nothing backdated.
