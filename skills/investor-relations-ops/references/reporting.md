# Reporting to people who already invested: board pack and investor letter

Written here, filed by `data-room-ops`. The reader funded you: they want actuals against the plan you committed to, not the pitch again.

## The existing-investor lens

- **Posture:** report mode, plan versus actual, ask for help.
- **Lead with:** actuals against the plan · what changed and why · risks with owners · the two or three things the board or the investors can actually unblock.
- **Compress:** sell language, market education, anything they already know.
- **Framing example:** "Q3 actual 1.2M against 1.4M plan; the 0.2M gap is one enterprise close slipped to Q4, contract in legal."
- **Anti-patterns:** restating the pitch deck to people who funded you · burying the miss on slide 14 · a risk list with no owner · asks that are not asks ("continued support").

For a lender, the same discipline: covenant and DSCR actuals against the plan, what moved them, what the borrower is doing about it.

## Sources (pull, never re-derive)

- **Metrics:** Founder-OS `metrics-dashboard`, the single source of the numbers, cited with its date. In the room: `09_Traction_&_Metrics`.
- **Financials, runway, actual versus plan:** Founder-OS `financial-planning` (Actual vs Plan, Cash Flow, Dashboard). For an asset, its model and the lender covenants.
- **Commercial pipeline:** `07_Market_&_Commercial`, and the CRM kept by this skill for the raise.
- **Product, for a software company:** the outside copy of the latest status update from `engineering-stack-report` (what exists, what is missing, next steps with owners; security as a summary, never the findings), and the product state from Founder-OS `product-manager`.
- **Risks:** Founder-OS `risk-strategy`, the register with owners and residual scores.
- **Dates and gates:** Founder-OS `roadmap-ops`, the shared timeline (gates with their exit metric, the next 90 days).
- **Prior minutes and agenda:** `01_Corporate_&_Governance/Board_Minutes` in the room.

A number not in a source is not invented: it is flagged as missing with who holds it.

## Board pack

A deck plus a supporting bundle. Default sections:

1. **Cover and agenda.** Subject, period, attendees, agenda, link to prior minutes.
2. **Highlights and lowlights.** Three to five each, plain.
3. **Metrics against plan.** Headline KPIs, actual against plan against prior period, one-line driver each.
4. **Financials and runway.** Cash, burn, months of runway with its date, budget variance.
5. **Commercial.** Pipeline, wins and losses, key customer movements.
6. **Product and team.** Shipped, next, hiring, key-person notes (no `restricted` HR detail unless the board owns it and it is logged).
7. **Risks and mitigations.** Top risks, owners, status.
8. **Decisions sought.** Each with options and a recommendation; an ask that is not a decision is not on this page.
9. **Appendix.** Detailed tables, supporting documents, prior minutes.

Rendered per `standards/print-and-build.md` (deck via the `pptx` skill, every slide rendered and viewed, PDF beside it), or as an HTML dashboard when `preferences.visual_artifact` allows. The pass in `standards/verification.md` runs before it leaves.

## Investor letter

Monthly or quarterly, shorter than a board pack, 2 to 4 pages:

1. **TL;DR.** The period in three lines.
2. **Metrics.** Headline numbers against prior and against plan.
3. **Wins.** What moved.
4. **Challenges.** What did not, plainly.
5. **Asks.** Intros, hires, specific help.
6. **Runway and plan.** Cash, burn, what the next period funds.

Investors see `confidential` at most, never `restricted`. **Distribution is logged** in the room's `Access_Log` (`data-room-ops`): who received which version, when.

Files: `narrative-board-deck.pptx` (with its PDF) and `narrative-investor-letter.docx` in the `09-narratives/` folder of a Founder-OS project; `board-pack` and `investor-letter` beside the brief for any other subject.

## On demand or scheduled

- **On demand (default):** for the requested period.
- **Scheduled:** a monthly letter or a quarterly pack can register a scheduled task; the source pull and the template stay here so every run is reproducible. Each run still gates sensitivity. A scheduled run drafts into its working folder and stops: no send, no share, no Sync into a room, no archive move, no new scheduled task. Registering one needs the user's go, with what it will read and write. The filed copy goes to the room through `data-room-ops` Sync when the user says so.

## Honesty bar

A pack that hides bad news destroys the trust it exists to build. Lowlights and risks plainly, every number grounded in its cited source, no metric dressed up beyond what the dashboard supports.
