# Incentive plans: cash, phantom and in kind, beside the option plan

**Read this before** setting up, reviewing or recording an incentive plan or an award (Registers and books mode). Options and shares stay in the cap table (`cap-table.md`, `registers.md` §3); this file adds the plans that are not equity.

## 1. One question first

The owner answers before any instrument is named: **what is the incentive for?** `retain`, `reward a result`, `share in an exit` or `align with owners`. The answer is the plan's `Purpose`. Two purposes: two plans, or one named as main.

## 2. The choice

| Instrument | The person gets | Dilution | The company pays | Tracked as a commitment | Usually approved by |
|---|---|---|---|---|---|
| **Options** | the right to buy shares at a set price | yes, at exercise | no cash; shares at exercise | the pool, in the cap table | shareholders for the pool, the board per grant |
| **Shares with vesting or reverse vesting** | shares now; the unvested part can be taken back | yes, at once | no cash, unless it buys back | unvested shares | the same |
| **Phantom or virtual shares** | cash measured on the share value, usually at an exit | no | cash, at the event the rules name | units at a reference value | the board; shareholders where reserved |
| **Cash long-term plan** | an amount, in instalments or on a target | no | cash, on each settlement date | the amount not yet settled | the board |
| **Award in kind** | an asset other than the company's shares, over time | no | the asset, on each date | units not yet delivered | the board |

The last column is a starting point: §6 decides. First fit: `retain`, vesting over time; `reward a result`, a performance condition; `share in an exit`, options or phantom shares; `align with owners`, shares or options. The owner chooses.

## 3. Questions never answered from memory

| Question | Owner | How |
|---|---|---|
| Tax and social security at grant, vesting and payout: when, on what value, who withholds, who bears the employer's part | the tax adviser | the rule read at run time, with article and date (`standards/legal-sources.md`); a row of `Tax map` |
| Can variable pay already earned be forfeited? When does a "discretionary" bonus become owed? | counsel | the employment law of the place of work, read at run time; unread, `not verified` |
| Accounting treatment | the accountant | asked, never assumed |

Each answer carries its date and a next check.

## 4. What the plan rules must contain

- **Pool or budget**, in its currency or unit.
- **Eligibility**: who, and who decides.
- **Vesting** and any performance condition, with a schedule that sums to exactly 100 percent. Rounded instalments that miss it are a defect.
- **Every leaver case**: resignation, dismissal with cause, dismissal without cause, death, disability, the end of a fixed term. For each: vested part, unvested part, settlement date.
- **Change of control**: what vests, what is paid, by whom.
- **Clawback or malus**: when, within which period.
- **The limits of the board's discretion**: what it may change, and what it may not touch once earned.
- **Value**, for a phantom or in-kind award: the source, the date, who reads it. Never an invented number.
- **Amendment**: by whom, with whose consent.
- **Governing law and courts**, consistent with the employment contract.

What is missing goes in `Gaps`.

## 5. The grantor

The employer grants the award. Another group company grants only with a **written recharge** between the two: a row of `Intercompany` (`group-and-holding.md` §4, `intercompany-agreements.md`). The tax question goes to `Tax map` before the award is signed.

## 6. Approval

The reserved matters check (`reserved-matters.md`) runs **before the plan and before each award**. Each decision is minuted: a row of `Resolutions`. An award with no plan, no approval or no signed agreement is a promise: a `critical` gap.

## 7. Where it is recorded

`Incentive plans` and `Awards` of `corporate-register.xlsx` (`corporate-register.md`): one row per plan of any instrument, one row per award that is not equity, holder by ID. An option or share grant is typed in the cap table only.

- Vested, unvested, the next vesting date and what is still owed are computed. `Check` says in words what is wrong.
- What is owed is counted per currency or unit, never added across them, and at a `Reference value` only when it carries its `Source` and `As of`.
- Each vesting and settlement date is a row of `Calendar`, kind `vesting`, with an owner.

## 8. Hand-offs

- The award agreement: `contract-ops` (`contract-ops/references/checklist-incentive-award.md`).
- The effect on the fully diluted cap table: `cap-table.md`.
- The investor view: `funding-round-ops`.
- The cost over time: Founder-OS `financial-planning`.

## Checks for this file

- [ ] Purpose stated by the owner before the instrument.
- [ ] Tax, employment law and accounting asked of their owners; no rule from memory.
- [ ] Rules read against §4: every leaver case, a schedule of 100 percent.
- [ ] Grantor is the employer, or the recharge is a signed row of `Intercompany`.
- [ ] Reserved matters check before the plan and each award; `Check` reads `in order`.
