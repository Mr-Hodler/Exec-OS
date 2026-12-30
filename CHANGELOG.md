# Changelog

All notable changes to Exec-OS are documented here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.31.0] - 2026-12 - sites and native apps in the design desk; craft measured by script; the Safety net follows the full prompt

**`ux-ui-design-ops`, second pass.** The owner asked whether the first pass had only copied. It had been critical on what to import and on contradictions, and had not re-read the public skills in full nor tried its own craft rules. A second read (every skill of the motion author, twenty-six playbooks of another, the full rule lists of three more, and two official platform sources) gave eighteen gaps, five corrections to our own rules, and three places where the skill pushed a project away from its own system.

- **Never contradict a project's design system: feed back a proposal.** Coherent code with no written system is a system: it is documented first, from the code. A default of this skill that looks better than a decided value is written as a proposal to whoever owns the system, in the form its home accepts (code, a design tool, a document), never applied. A correction made by hand by the owner is harvested as a proposal too. `scripts/check_proposals.py` reads the list. The craft references carry the exemption line in their checklists.
- **Websites and landing pages, once built.** Their look belongs to Founder OS `brand-system`; this skill checks the words and the usability: the first screen says what and for whom with one action that works, proof is real, carousels and video have controls, the page reads without its scroll effects, no text baked into an image, the first image and the fonts are checked for speed.
- **Native mobile apps.** Figures read at the platforms' official pages on 2026-12-30, each with its page (hit regions, type sizes and enlargement, contrast, size classes, tab bars, back, gestures, haptics, permissions, store review), and rules of practice marked as such. What was not read at the source says "read at run time".
- **Right-to-left languages** have their own reference.
- **A routing table**: for each request or thing on the screen, the mode, the two to four files to open, and the measured check that covers it. `SKILL.md` points to it and no longer lists forty-nine files.
- **Eighteen gaps closed**, among them: a title per view, heading order and a skip link; focus after a page change; text size, spacing and zoom; gestures and interrupted motion; a loading indicator that does not flash; composition input in forms; a wider catalogue of worst-case data, with limits read from the schema; more chart forms and maps; generated content labelled.
- **Corrections to our own rules**: line length as a range by width; numbers at the end edge, not "right"; case decided by the project, then the platform; optical correction allowed when declared; the spring of a gesture beside ease out.
- Three points left open are settled: a search for a person stays out of the address; a confirmation from a side panel is allowed; right-to-left as above.

**`app-quality-ops`: five craft checks, measured.** `danger_actions.py` (one press must not act at once; in the confirmation the focus is not on the destructive control and Enter does not confirm; Escape and the safe control close with nothing changed; the undo brings the object back), `forms_check.py` (what was typed is kept after a failed submit; the error is tied to its field; focus moves to it; paste works), `overlay_focus.py` (focus in, held, returned), `motion_check.py` (durations, layout properties, endless animations, reduced motion), `table_numbers.py` (end edge, tabular figures, the same value in two views). Each has a `--selftest` on a page with the defects planted and on a clean twin, shipped in `scripts/proof/`; a sabotaged script makes the selftest fail. Destructive presses happen only on a fixture or an action the config marks `"disposable": true`, never against a production host; items declared and none opened is "not checked", never a pass. `references/craft-checks.md` says what each cannot see.

**`test-quality-ops`: the Safety net follows the owner's full prompt.** The first version was written from a prompt cut after its first phase. Now: phases 0 to 3, with the pipeline inside the pull request of the browser phase. Added: data kept when a user is removed, undo and redo, history, simultaneous changes; any machine interface of the product has the application's permissions; more than one browser engine and a phone; every visible control has an effect; a rich view is verified on data and state, never on a screenshot alone; simulated sign-in cannot exist in production, with a test that proves it; outside data sources are simulated; the costly engines run only on pull requests to the main branch, and the owner is told duration and minutes as read from the run. Phase 3 is errors only: off outside production, no replay, tracing or log shipping, a closed list of twelve kinds scrubbed before anything is sent with tests that prove it (`safety_net_guard.py event`), no source uploaded, alerts only for a new error, one that came back or a spike, and the application works when the service does not answer. Removed because the full prompt contradicted them: a fifth phase, synthetic checks, the role in the event.

**Tried blind.** Eleven requests on the new ground (a delete on a list, a form that loses what was typed, "it looks generic" with and without a design system, "animate everything", numbers in a table, a landing page before launch, "a nicer blue than our brand's", a native bottom bar with seven sections, Arabic, a tooltip) were answered with the skill and without it and graded by a reader who did not know which was which: 11 of 11 with it, 6 of 11 without, at 371 words on average against 475. The grader still found noise in its replies (a line saying nothing was measured, spec tables after the answer, the owner sent to another skill): `replies.md` was tightened for each, and that last change was not run again.

**Reviewed by a second reader.** It reproduced three faults in the new kit, all fixed with a proof: a check that passed with nothing opened, `"disposable": "false"` as a string that pressed, and a fixture's `setup_js` that could write from a read-only script against a production host.

**Not verified.** No mode in this release was used on a live product. The craft checks ran on their own proof pages only.

## [v0.30.0] - 2026-12 - the craft of the interface; a safety net of tests and alerts

**`ux-ui-design-ops` gains its craft, and no longer needs another design skill.** A reading of the best public interface skills found ours ahead on process and behind on craft: it named hierarchy and rhythm and gave no method, and for the signs of a generic interface it sent the reader to a third-party skill the owner no longer wants to use. Twelve craft references, all in our own words, each rule with its check, and every number a default that applies only where the project has no token:

- **Forms** (labels, when to validate, the error under its field and a summary that takes focus, input kept after a failure, a submit that is never disabled in advance, the unsaved-changes guard).
- **Dangerous actions**, asked by the owner by name: a ladder by how hard the action is to reverse and how much it touches (undo; a confirmation with the count and the names; a confirmation with the consequence and the safe choice as default; typing the object's name). Never "Are you sure?": the dialog says what is deleted, how many, what goes with it, whether it can be recovered. The control says the action and the object, sits apart from the primary one, is never the default of the Enter key. A flow file now answers a fifteenth mandatory question on it, and `check_flows.py` fails without it; a project's own label file may rename or add a question, never remove one.
- **Hierarchy and layout**, **type**, **colour and depth**, **tables and charts**, **worst-case data** (symptom, cause, fix, and one choice per field: truncate, wrap, truncate in the middle or clamp), **motion and speed** (a frequency gate, a named purpose, duration bands, speed by cause), **overlays and icons**, **state in the address, locale and plurals**.
- **The signs of a generic, machine-made interface**, each with its fix, with what is not a sign and a triage (many, few, none: "never change a good screen to make it different"). Adapted from `unslop` by Damir Sokolovsky (CC BY 4.0), rewritten and regrouped, credited in the file.
- **A direction where no design system exists**: five lines from what the product does, one direction on one screen, then the stop for the owner's yes. Palette and typeface go to Founder OS `brand-system`, Identity mode, which now has a library of candidates.
- **The order of the passes** in Redesign and Fix loop, and what passes to and from `product-demo` and `app-quality-ops` (`references/hand-overs.md`).

**`test-quality-ops`: Safety net mode.** The owner kept a prompt he pasted whenever a product needed its tests and its production alerts. It is now a mode, agnostic of product and stack. A plan first, and the run stops for the owner's yes: what is covered, what is missing, risks by severity, every formula found in the code restated in plain words, and the rules that are unclear, which the owner confirms and nobody deduces. Then one pull request per phase: tests on calculations, saved states, permissions for every role and with no session, the database; browser tests per role; the pipeline that blocks a merge on red; production alerts that only observe. Hard rules, each counted: never against production (an allow-list of test hosts, checked by `scripts/safety_net_guard.py`, which also refuses an address with no host; its limits are written beside the rule: it reads only the variables it is given, and a local tunnel to production is production), fake data only, no secret or private address in code, logs or pull request text, an expected value never changed to pass, the application's behaviour unchanged. After each phase the new tests are judged by the skill's own modes, so green is not taken for protection. The end of the owner's prompt was cut off: the browser, pipeline and alert phases are inferred from its goal line.

**Founder OS `visual-identity` is now `brand-system`, Identity mode**: every citation here follows.

**Reviewed by a second reader before release.** It found the guard passing an address with no host and a rule that let an expected value change under the label "wrong test": both fixed, with the other findings.

**Not verified.** The eight new acceptance cases on craft and the Safety net mode were not run in a trial. Nothing in this release was used on a live product.

## [v0.29.0] - 2026-12 - `ux-ui-design-ops`, the design desk

**New skill `ux-ui-design-ops`.** The owner asked whether any skill covers GUI, UX, UI and the design system. None did: Founder OS defines the product and draws the brand, `app-quality-ops` measures the finished application and by rule never redesigns, and nobody designed the path screen by screen or carried a fix to the end. Built from two field briefs written after real work on two products, with every case turned into a rule and its check, in neutral words.

- **Seven modes, one entry, in proportion to the request:** Flow, Structure, Screen, Redesign, Review, Fix loop, System. A request about one button never starts the whole arc.
- **The flow before the screen.** A flow file answers fourteen mandatory questions (no access, missing data, permission denied, expired link, double submit, back, resume tomorrow, a link from outside, another person changed the same thing, and more); `scripts/check_flows.py` says which flows are ready to become screens.
- **Every state, every role, real words.** A screen spec lists the states of the screen and of each control; a state that does not apply is written `not applicable`, so it reads apart from one forgotten.
- **Simplify without removing.** A redesign counts the functions before and after; removing one is the owner's decision.
- **The project's design system wins** over the skill's taste and over any other design skill. A missing token is proposed, never invented. A divergence has three outcomes (the code is behind, the drawing is behind, nobody knows) and only the third goes to the owner.
- **It measures by calling `app-quality-ops`**, never by copying its scripts, and says so when the visual scripts are missing. It changes code only in the fix loop or when asked: on a working branch, in small groups, each fixed defect pinned by a test; never a push, a merge or a deploy.
- **A closing line that is counted**, never "all good": roles covered, flows walked, screens looked at, open problems by harm, consecutive clean rounds, what was not verified. Nothing is called usable that nobody used.
- **Standards read at the source on 2026-12-27:** WCAG 2.2 level AA (W3C Recommendation of 5 October 2023; the 24 by 24 CSS pixel target of 2.5.8 is the AA minimum, 44 is a project threshold) and the Core Web Vitals thresholds at the 75th percentile.
- Three scripts with a selftest: `check_flows.py`, `actions_diff.py` (actions declared in flows and specs against what the application shows), `before_after.py` (two screenshots at one width).

**Neighbours point to it.** `app-quality-ops`, `test-quality-ops`, `product-demo` and `engineering-report` each say what they hand over. The cover's fourth desk is now Design and engineering. Twenty-two skills.

**Tried blind, and rewritten once.** Fourteen of the sixteen acceptance cases were answered by one agent with the skill and by one without, from the same written settings, and graded by a third that did not know which was which. Without the skill: 4 of 14. With it: 11 of 14, then 14 of 14 after `references/replies.md` was added. The grader also found the replies with the skill less plain than the unaided ones (3.5 against 4.1 out of 5): a mode label on top, file excerpts, a block of counts. `replies.md` exists for that: the reply is the message to the owner, eight lines for a question about one control, always something to act on, no count and no file the owner cannot open.

**Not verified.** The last tightening of `replies.md` was not run again. Cases 2 and 6 need a running application with planted defects and were not run. The skill has not been used on a live product yet.

## [v0.28.0] - 2026-12 - names that say what is inside; what may be signed apart; incentive plans that are not equity

**`people-access-ops` is renamed `onboarding-ops`.** The owner did not like the name and could not tell from it what the skill does. Same method, plainer words: it brings a person in, moves them, takes them out, and keeps the list of who can reach what. The workbook is `team-access-register.xlsx`, opening on `Team and access at a glance`; the configuration key is `onboarding_ops`. **It now owns the list of approved AI tools**: the rows of `Systems` of kind `AI tool`, with the highest tier of data that may go in. A contract's AI clause cites that list.

**`investor-management-ops` is renamed `investor-relations-ops`.** It builds the investor list, runs the raise as a pipeline and writes the board pack and the investor letter: that is investor relations, and the name now says so. Same method, same files. In Founder OS, `testing-research-ops` is now `interviews-testing-ops`, `call-ops` is now `call-intake-ops`, and `integration-pipeline` is a mode of `product-manager`: every citation here follows. A scheduled task or a private profile that names an old skill must be updated.

**`contract-ops`: a protection signed apart is not a gap.** A company with a security management system has its people sign the policies apart, and the contract is right to stay short. New `references/protections-signed-apart.md` splits the protections in two. **Contract matter** (confidentiality, IP assignment, restrictions, what continues after the end) lives in a clause, an annex or a stand-alone signed agreement, never in a policy: acknowledging a policy assigns nothing. **House rules** (data protection, AI and tools, systems and devices, policies and training, return and access at the end) may be `elsewhere`, and that is no finding when four conditions hold: the person's acknowledgement can be produced, it names a version and a date, it binds the person to this company, and the version in force is the one acknowledged. The proof is the person's row in the `Training` tab of `onboarding-ops`, never typed twice.

**`corporate-legal`: incentive plans that are not equity.** Cash long-term plans, phantom or virtual shares and awards in kind had no home. New `references/incentive-plans.md`: the one question first (what the incentive is for), the choice between five instruments, the questions never answered from memory (tax and social security, whether earned variable pay can be forfeited, accounting), what plan rules must contain, the grantor (the employer, or another group company only with a written recharge), approval before the plan and before each award. `corporate-register.xlsx` gains `Incentive plans` and `Awards` (builder 1.2.0): vested, unvested, next vesting date and what is owed are computed; what is owed is counted per currency or unit and never added across them; `Check` says in words what is wrong (a schedule that does not sum to 100 percent, no approval, a grantor that is not the employer with no recharge, no signed agreement, leaver cases missing). Option and share grants stay in the cap table. The register becomes restricted once `Awards` has a row.

## [v0.27.0] - 2026-12 - people and access; AI clauses; the group on one page; the inbox desk arrives

**New skill `people-access-ops`**, the joiner, mover and leaver desk. Who works with the company, what each person can reach and must know, with proof that access was given and taken away on time. The access matrix by role; a dated onboarding plan (before day one, day one, first week, first ninety days); role changes as a difference of the matrix; an ordered offboarding (ownership transferred, shared secrets rotated, sessions ended, sign-in disabled, by the last working day); the periodic access review from a directory export (`access_review.py`: leavers with access, accounts with no owner, no multi-factor sign-in, exceptions expired, twelve kinds of finding); the onboarding page; the training and policy register. Stack-agnostic and read only: **it never creates, changes or removes an account**, it writes the plan for the administrator and reads again. No secret, invitation link or phone number in a page: the builder refuses them.

**`contract-ops`: AI and the full set of people protections.** The owner asked whether employment and customer contracts carry the AI clauses; they carried one paragraph. Now every contract with a person is marked `present`, `weak` or `absent` on seven protections: confidentiality, IP assignment, data protection, **AI and tools**, **company systems and devices** (with the monitoring notice the law asks for, read at run time), **policies and training** (by reference, with version and acknowledgement), and **what happens at the end**. New `checklist-ai-clauses.md` for commercial contracts in both directions: when we sell something that uses AI (what the customer's data may be used for, training only on an explicit choice, who owns inputs and outputs, accuracy and human review, the providers behind the service, regulatory roles read at run time, indemnity for outputs) and when we buy AI (no training on our data, where it is processed, ownership and use of outputs, model changes, exit). AI additions to the data processing agreement. A checklist for incentive and award agreements, with a check for boilerplate from another legal system in an agreement with a local employee.

**`corporate-legal`: the group on one page, restructuring, the books.** A new mode, Group proposal: `scripts/build_group_page.py` generates one self-contained page from data, with the structure as it is and the target drawn as charts, what the current structure costs, what each company does, roles, how the money moves, pay in layers, one operation before and after, the protections, the phases and the decisions still open. A new mode, Restructuring: from the structure as it is to the target in phases, each step with its legal act, the resolutions and consents, the filings with the commercial register, the registers and books to update, what must move or be told, the tax questions (including whether to ask a ruling first) and what cannot be undone. The company books and the commercial register, per entity, reconciled every year. The corporate register gains `Books` and `Restructuring` tabs and a block on its opening tab.

**`email-calendar-ops` moves here from Founder OS**, unchanged in method: it runs one person's inboxes and calendars across every company, which is operating work. `standards/safe-operation.md` R4, R5 and R6 state its exception by name: it reads whole mailboxes and may do only its closed list alone; it never sends, and the bin is never emptied. Its report layout travels inside the skill. The private profile and any scheduled task now name `exec-os:email-calendar-ops`.

**Also.** `scripts/build.py` refuses an unknown option (it used to build everything) and no longer skips the citation check on any line containing the word "draft". The cover and the handbook list twenty-one skills. The other skills' pointers to a future identity skill now name `people-access-ops`.

## [v0.26.0] - 2026-12 - Film mode; visual checks that look where automatic runs do not; a generated handbook

**`product-demo`, fifth mode: Film.** From a launch film whose first cut was rejected and whose second showed every feature at the same weight, some of them not yet built. One audience understands in 30 to 90 seconds why the product serves it and leaves with one sentence it can repeat. Three blocking questions (which campaign brief, which audience, what must not be shown); **an outline approved before any render**, recorded with a digest, with scenes ordered by the audience's pain and an unreleased feature stamped or removed; a film grammar (`references/film.md`: text on a clean ground, word by word, the interface from tokens, recomposed per format and never shrunk, a slow camera, the logo ending); `scripts/render_film.py` on the same engine and feature states as the other modes, deterministic, with audits (brand name, token colours, text inside its box in every language, stamps where a state requires them, a currency search where prices are barred, states read within seven days) and a contact sheet per format and language. A film per audience and a 15 second clip per USP, only in the formats and languages the brief names. Measured on a 33 second fixture: 1920 by 1080 and 1080 by 1920, loudness -15.9 against a -16 target, ambient video re-encoded to all keyframes.

**`app-quality-ops`: the checks a green run was missing.** An automatic run over 94 routes was all green; a person then found six real defects by looking. Twelve new kit scripts turn the skill's own sentences into checks, each tested on a page with the defect and a clean twin: covered text, a control that cannot be clicked and clipped text (`overlap.py`); contrast of text over a photo, measured on the pixels, which the accessibility engine does not evaluate (`contrast_on_image.py`), with its undecided results listed and never dropped; pixels before the first content on a phone, reflow, focus visible and not hidden, broken images (`layout.py`); computed styles against the project's tokens and its rules of context (`computed_tokens.py`); two states that look alike, also under simulated colour blindness (`state_pairs.py`); actions shown against the object's state, counters against the seed (`shown_logic.py`); message keys across languages; real routes against the documented map and coverage per role; two token sources compared; design and app side by side. New modes: Visual review (every screen, one checklist, yes or no with the screenshot), Design parity, Source comparison. **A round closes only after two complete rounds in a row with no High or Critical defect** (`round_close.py`).

**`test-quality-ops`: visual mutation.** Interface defects injected on purpose (an element over the title, two states made the same colour, a wrong font, an action on the wrong state, a text three times longer): each must make a check fail, and one that survives is a hole in the suite. Route coverage beside line coverage. A pixel difference with a tolerance is not an assertion.

**The report format** (identical in the four technical skills) gains the fixed lines of the quality round and the closing rule. **`pentest-ops`**: its description hands usability and visual checks to `app-quality-ops`.

**A generated handbook.** `scripts/build_handbook.py` writes `HANDBOOK.md` from the explorer data: per skill, the question, when to reach for it, when not, what it reads, what you get back, the rule that makes it different, who uses the result. Checked in CI, like the cover.

**Checked in Google Sheets.** The six workbooks built by scripts (round model, corporate register, compliance register, deal file, IP register, partner model) were uploaded with conversion and their opening tabs read back: 1,460 cells, all equal to the LibreOffice recalculation, no error value. Charts and conditional formats were not inspected there.

## [v0.25.1] - 2026-12 - a cover, and the README caught up with the legal desk

- **A generated cover.** `scripts/build_hero.py` writes `assets/exec-os-hero.svg` (now at the top of the README) and a social preview from the skills on disk: six desks (Capital, Market, Legal, Engineering, Security and quality, Company), every skill by name. `--check` runs in CI and fails when a skill is added, removed or renamed without regenerating.
- **README.** The opening, the who-does-what table, the repository layout and the sources now include the legal desk, partnership-ops and the CSO desk; the manual's counts are current (10 jobs, 19 skills, 90 terms).
- **Explorer.** Twelve glossary terms for the legal desk; a stale "seven skills" removed.

## [v0.25.0] - 2026-12 - the legal desk: six skills, two standards, no outside plugin

The legal work moves here from Founder OS and is completed. Founder OS keeps `product-legal` and `risk-strategy`. The reason: it is operating machinery (capital, contracts, people), and its readers were already mostly Exec OS skills. The old `corporate-legal` had one reference file and `ip-legal` none; both carried invented cost ranges, named firms and long dashes. The methods of the outside `legal:` plugin are absorbed, so it can be uninstalled.

**Two shared standards.** `standards/legal-desk.md`: who owns what; every output prepared for counsel, closing on what counsel must confirm, with no invented cost; **the law read at run time** from the official source with article and date; company facts in a private legal profile (entities, advisers, signatories, standard positions, templates); the company's own template first, then the public model documentation; a document from outside read clause by clause, GREEN, YELLOW or RED; the signature packet, never sent; lean output with limits counted on the export; every date, risk and decision with an owner and a next check. `standards/legal-sources.md`: official sources by jurisdiction, the model documentation with its edition, and the law watch.

**Six skills.**
- **`corporate-legal`** (moved, rebuilt): health check; articles, shareholders agreement and board regulations with clause checklists; meetings, minutes, the resolutions register and the reserved matters check; share register, cap table, option plan, signing authority; **new: the group and its holding, intercompany agreements, the corporate tax map prepared for the tax adviser, insurance (directors and officers, cyber, liability)**; the corporate calendar for the whole desk. The corporate register workbook opens on `Company at a glance` and is built and updated in place by a script.
- **`funding-round-ops`** (new): plan, **valuation as a range by method**, term sheet, convertible loan and SAFE, review of a term sheet received, long-form brief, closing. `build_round_model.py` builds dilution and the exit waterfall, checked against an independent calculation. States once who does what in a round across `investor-pitch-ops`, `investor-management-ops`, `data-room-ops` and Investor-OS.
- **`contract-ops`** (new): triage, drafting from the company's template (NDA, people, commercial, data processing), review against the playbook, the signature packet, the contract register (the old executed terms), counterparty status. Every contract with someone who creates something is checked for confidentiality, IP assignment and data protection. `scan_placeholders.py` finds unfilled brackets in a document about to be signed.
- **`ip-legal`** (moved, rebuilt): strategy, clearance, filing preparation, patent decision, freedom to operate, open source, secrets, and **new: the chain of title**. The IP register opens on `IP at a glance`.
- **`ma-ops`** (new): readiness, approach, price and its mechanisms, letter of intent, diligence on either side, sale agreement terms, signing and closing, the dated tail after closing. The deal file opens on `Deal at a glance`. Uses the valuation reference of `funding-round-ops` and, where installed, Investor-OS for the diligence.
- **`compliance-ops`** (new): obligations register with evidence, a check before an action, privacy operations, the legal risk register, routine responses, the law watch, audit readiness. Its boundary with Founder-OS `product-legal` is a table: product-legal writes what the product says in public; compliance-ops records that it exists, is current and matches what the company does.

**Also.** `partnership-ops`: the executive memo follows a real approved framework (a first page that stands alone, the commercial structure with the basis of every term, alternatives considered, the approval route and any departure from it); drafting and the signed copy go to `contract-ops`. Every pointer to Founder-OS `corporate-legal` in the other skills now names the Exec OS owner. `THIRD-PARTY.md` records what was adapted from where.

## [v0.24.0] - 2026-12 - partnership-ops, the partner deal desk; the kit waits for state

**New skill `partnership-ops`.** From two months of partner deals taken from first terms to signature. What worked became the standard: one folder per partner with the same files, every term with its source, drafts only, models with yellow inputs someone else can check. What went wrong became the rules: an estimated launch date and a wrong description of the partner's mechanics left in documents and an email; email and contract said different things on payout, review and commission scope and nobody saw it until late; revenue figures went into an email; two drafts of the same email; a cleanup removed folders; the executive memo was written by its reviewer because the inputs reached her late.

- **The folder and the terms sheet** (`folder-and-files.md`): terms sheet of one to two pages (status, terms with source and status, last change, next steps, ownership, links, contacts, documents), Q&A, agreements, model, memo, status and plan. Eleven stages, each with the condition that closes it, and five statuses: To do, Working on, Done, Blocked, TBD.
- **KYB and the contract check** (`contract-check.md`): the signing entity read from the official register, bank details confirmed through a second channel; every term looked up in the draft and every clause in the terms, with one verdict each (same, differs, only in email, only in draft, silent); the conflicts list for Legal, quoted and worst first; no open conflict at signature; the terms sheet rewritten from the signed text. A comparison, not legal advice.
- **The executive memo** (`executive-memo.md`): one to two pages, written the moment terms are stable: the deal, economics, where it appears, launch, the year 1 range linked to the model, risks, the decisions asked, approvers. Approvals recorded; a changed term reopens its decision.
- **The partner model** (`model-and-pricing.md`, `scripts/build_partner_model.py`): referral, widget or resale; opens on `Deal at a glance`; every driver typed once with source and status; Low, Base and High by quarter; one markup cell and a pricing analysis for resale; actuals with a reading (on plan, watch, review). Tested against an independent calculation after recalculation.
- **The verification pass** (`communication-pack.md`): every factual sentence matched to the contract, an email, a transcript or the official documentation, or narrowed, labelled as an estimate, or removed; no revenue figure in a message; one draft per thread.
- **Operate and review** (`operate-and-review.md`): launch closed on what was seen, payouts due from the statement and checked against our tracking, every dated obligation with a lead time (the notice deadline computed), risks with an owner and a trigger, the periodic review on one page, amendments through check, model and memo again.
- **The Partner desk** workbook opens on `Partners at a glance`: where we are, needs you, the stage board, next dates, money against the model.
- **Company specifics in a private profile** (`profile-schema.md`): entity, signatory, approvers, reviewers, folders, standard positions. Never in a repository.

**The browser kit waits for state, not for time** (`pentest-ops`, `app-quality-ops`). `offline.py`, `monkey.py`, `a11y_axe.py` and `stored_injection.py` no longer sleep fixed times: a shared `settled()` waits for the app's ready condition, no request in flight and a quiet page, with a deadline; `offline.py` polls until the edit reaches the server. A deadline that expires is a finding ("did not settle within N ms at <where>"), and the scripts exit 1 on it. On a slow server the old script gave false failures, and on a late-rendered view the old accessibility check gave a false pass; both are gone. New config keys: `settle_ms`, `quiet_ms`, `settle_ignore`, `pace_ms`, `offline.pending_js`, `offline.synced_js`, `offline.sync_ms`.

**`standards/print-and-build.md`**: the workbook rule follows Founder OS v1.93: the opening tab is the most important tab and depends on the content, a one-page dashboard, never a legend.

## [v0.23.0] - 2026-12 - recovery: can the data come back, and can a user undo a mistake

Three audits in a row on one application missed three recovery defects, found only because the founder asked: the full export did not carry the version history and the feedback, so a restore would have lost every version; no copy lived outside the provider; and a user could undo a wrong edit only in the same session. None of the three skills had a check that would find them: one had a question ("are there backups?"), one mentioned backups only as exposed files.

- **New shared standard `standards/recovery.md`**, bundled into every package and used by the three skills, each for the part its rules allow: completeness of the copy (schema tables from the migrations against what the export copies, every missing table named with what a restore loses); restore proven by row counts on an empty database, its absence a finding; copies off the provider (3-2-1 adapted: authenticated encryption, the key away from the copy, the provider and CI, post-quantum posture with ML-KEM-1024 or a dated limit, freshness, retention, owner); the gap in days between the provider's own window and the copies; changes that break the copy at PR review; recovery on the user's side per role in four timings; attacks on versions and restore; copy paths never served.
- **`security-audit-ops`**: the backup question in infra config becomes the read-only checks of §1 to §4; a PR that adds a table or field without updating the export and the restore test is flagged; encryption of copies checked in secrets (algorithm, key location, CI with the public key only, post-quantum alignment); the copy job's token read-only and every CI token least-privilege, CI unable to write production; repo detection switches the checks on.
- **`app-quality-ops`**: "I got it wrong, I want to go back" for every role, right away, after a reload, the next day and after a colleague saved over it; a restore must itself be undoable and never change owner or assignee (state-machine checks); the restore proof on the test copy; a fixed report line, "what the user loses if they get it wrong", beside usability and accessibility.
- **`pentest-ops`**: the kit generates the five version and restore attacks by itself from a `versions` block in the config (another's versions, restoring what I cannot write, changing a protected field, resurrecting a deleted or foreign version, bypassing the write limit), waiting for the real server state, tested against a mock with each defect switched on; `worker_bench.mjs`, a small Node bench for a Cloudflare Worker when `wrangler` will not install (fake D1 on `node:sqlite`, `dist/` as assets, identity from a header); prerequisites in cloud containers (`pip install playwright` may be blocked, a preinstalled Chromium through `CHROME`); `perimeter.sh` asks for copy paths, artifacts and export extensions, with a guard against sites that answer every path.
- **Report format**, identical in the four technical skills: fixed recovery lines at the end of the summary, each printed by the skill that runs that part.

## [v0.22.1] - 2026-12 - citations follow the opening tabs of Founder OS v1.93

Founder OS v1.93 names the opening tab of every workbook by what it shows. The Exec skills that read them now cite the new names: the financial plan's `Dashboard` (in `investor-management-ops` reporting, `investor-pitch-ops` for a lender, `standards/pitch-spine.md`), the product-design canvas tabs `Maturity Level` and `Certification Path` and the `Roadmap` tab of "Product Roadmap and Backlog" (pitch spine), and the opening tab's "safe to quote" line in `data-room-ops` sync. **Competition slides come from the opening tabs of `market-intel-gap`**: the positioning map and the comparison table of `Position at a glance`, `Prices at a glance` and `Site at a glance` are taken as they are, never redrawn (`standards/pitch-spine.md`).

## [v0.22.0] - 2026-12 - workbooks clean but designed; the roadmap lives in the backlog

**Workbooks: clean, but designed.** The founder looked at the plain workbooks and asked for them to be "nice and well made, not exaggerated". `standards/print-and-build.md` gets a workbook section: header bold on a soft grey-blue fill (`#E3E8EF`), rows banded white and `#F7F9FB`, status and timing columns as soft green, amber and red chips, nothing else coloured; the first tab is the one people use (the main list or a natural overview as a real table), never a summary or legend; titles say what is inside; on a file that already exists natively the look is applied in place, never by rebuilding it. Documents keep the default Google style with no fill. `verification.md` check 11, the investor CRM and the data-room logs follow it.

**`engineering-report`: the roadmap lives in the backlog.** The backlog workbook (Founder OS `product-manager`, "Product Roadmap and Backlog") opens on a `Roadmap` tab: one row per milestone grouped in a few stages anyone would name, progress and status by formula over the issues, each date fixed or target, gates named the way people say them. The skill reads milestone progress from that tab by tab name and key and never restates statuses: status updates, milestone reports, Explain documents and the system model carry at most a short list of dates with a link back. In anything meant for people the keys stay in their own column and the text uses plain words. When asked to sync, it writes only the detail tabs, never the `Roadmap` tab. New in `references/documents.md` §10, with the reading order in `discovery.md`.

## [v0.21.1] - 2026-12 - links blue and on a word

A correction from the founder: in documents and working lists a link is blue (`#1155CC`, the Google default) and underlined, set on a word (a name, a short label), never a raw URL in a cell or a sentence. In the investor CRM, the data-room logs and the investor tracker the raw URL sits in one column at the end and every visible link is built from it with `HYPERLINK`. Text with no link stays black. Before delivery: three links clicked, every link blue and on a word. Changed in `standards/print-and-build.md`, `investor-management-ops` and `data-room-ops`.

## [v0.21.0] - 2026-12 - product-demo after its first real run; the default Google style for documents and workbooks

**`product-demo`, thirteen fixes from a three-variant prototype built for a real decision.** What worked stays (no variant wins every row, a status on every claim, counts measured by the page, walkthroughs dry-run, where each scenario stops). What broke is fixed:
- **A hand-built page is still checked.** It exports its data with a provided snippet and `build_demo.py --check-export` runs every rule on it; a full CSS theme can be given with `--css` instead of bypassing the engine.
- **Sources in one place:** a numbered list on its own tab, a superscript inline. The rule is the same; the grey line under every box is gone.
- **Less text:** a word budget per tab, and a check that flags the same point said on two tabs.
- **Two phones side by side**, each with its own variant picker, driven by the same walkthrough buttons; the first tab opens with three or four "30 seconds" cards whose figures the page computes, each playing its walkthrough.
- **A glossary** asked at intake and shown on the first tab; walkthroughs named by the point in the lifecycle, not by a generic verb.
- **Complexity beyond taps:** hardware to own, paper to keep, secrets to remember, outside parties to trust, with declared weights and a computed score; competitors scored the same way with sources. A sentence that compares scores is a claim the engine evaluates, and a false one stops the build.
- **A threat model:** threats against variants, a verdict, the reason and where it stops; a preset for consumer custody of money or keys; every variant loses at least one row.
- **An assumption switch** (as built today, or finished) that recomputes what it changes, with the open items beside the built-today table.
- **The independent pass is mandatory**, on the text exported per tab by `export_text.py`, with a cross-tab checklist.
- Dark and light in every mode; how to share, said in a few lines; a preflight for the browser libraries, a fast mode for QA, page code in its own scope and a lint for colliding names.

**The default Google style.** With no brand, documents use the built-in styles, Arial 11, left aligned; workbooks Arial 10, black text, no fills, a bold header row. No kickers, spaced capitals, coloured bands or decorative rules in any document, workbook or deck. Working lists (the investor CRM, the data-room logs) open on the list, one table per tab with its header frozen and filtered, every reference a clickable link, the legend in a Notes tab at the end. A requested length is measured on the exported file. Changed in `standards/` and in the skills that write documents.

## [v0.20.0] - 2026-12 - a guard that trusts properties, not names; engineering-report made followable; packages checked at the host

**The production guard of the test kits, redesigned** (`pentest-ops`, `app-quality-ops`). The old guard let a writing test run when a host name looked like a test environment. A name is a label, not a property: a "staging" can share the production database or carry live payment and email keys, a preview and a production deployment share one platform suffix, and the guard only ever looked at the first address. Now:
- **Automatic only for this machine:** localhost, 127.0.0.0/8, ::1, or a name whose every resolved address is loopback. The browser is pinned to the address the guard checked.
- **Everything else, staging included, only by name for one run** (`KIT_ALLOW_HOST=<host>` on the command), with a printed line for the record. A host in `production_hosts` is refused always.
- **What a test environment is**, confirmed by the owner for each host before anything writes there: its own database, the payment provider in test mode, outgoing email and messages to a sandbox, no real person's data. Live-looking credentials stop the run (checked by name and shape, never printed).
- **Deny by default on the way out.** The browser scripts block every request to a host that is not the target (GET-only exceptions in `external_hosts`), list what they blocked, and fail when the test copy calls production. The HTTP helpers refuse redirects to another host and any redirect on a write. The name tables are gone.
- The rules of engagement and the scope reference now say the same thing.

**`engineering-report` made followable:** `SKILL.md` from 10,100 to 5,500 words, section numbers kept, the detail in its references and a new `documents.md` (modes A to D, figures, building, style).

**Checked at the host.** `scripts/build.py --check` now compares every committed package with its sources, member by member, and a read-only job runs it on every push (`.github/workflows/check.yml`, its one action pinned to a commit). It also warns when a `SKILL.md` passes 8,000 words.

**Security findings closed.** `SECURITY.md` says how to report a problem. The token-shaped string in the history of `perimeter.sh` was read by structure without printing it: an unsigned token (`alg: none`) with a placeholder address, fake by construction. The personal paths in the history of the configuration file stay, by the owner's standing rule that published history is not rewritten; the repository is private.

**The plugin's own description** is rewritten to be read: what Exec OS is, its five desks, and that nothing leaves without a yes.

## [v0.19.0] - 2026-12 - product-demo: a prototype you can tap, and two ways of building the same thing compared like for like

From a third page the owner had made by hand: two visual directions of one app, each as a live prototype with walkthroughs, framed for the people who decide.

- **A fourth mode, Prototype.** Screens made of blocks or of real frames (exported from the design tool, or screenshots of a build) with tappable regions; state that survives navigation (a value sent is a value gone from the balance); actions from a closed list (go, back, set, add, subtract, toggle, append, toast, sheet, wait, type); values shown through placeholders with a closed list of formats; one comparison to show or hide a block. No expression language and nothing evaluated from text.
- **Walkthroughs.** A flow plays by itself with captions and can be stopped anywhere, leaving the prototype where it is. The validator runs every flow against the state machine: a flow that taps what is not on screen is refused, with the step named. A flow renders to a clip (`render_clip.py --flow --variant`).
- **Variants, two to four.** The same flows on each, or a flow declared not applicable with its reason. A compare view plays one flow on two prototypes in step. A facts table per variant (effort, dependency, risk, reversibility, what the user must do and know, built today, where it lives in the repository and in the design tool), each row with its source or the word estimate, plus what the page counts from the flows: user actions, screens, things typed.
- **The frame of the judgement is required.** What to judge, what not to judge, the decision taken elsewhere that both assume and what changes if it changes. A comparison with no frame is refused; so is a facts table one variant wins on every row.
- **Around it:** a brief with the product today and the reference it starts from, a trail of what was tried and dropped, the decision asked. Viewer switches: light or dark, captions, reduce motion, reset, expand.
- **A playbook** in `references/prototype.md` for the common case: an app with its real design, two ways of implementing one technology, material from the repository and the design tool.

## [v0.18.0] - 2026-12 - product-demo: feature clips rendered to video, real screens, hardware, and the hand-off to marketing

The owner's request: the short product animations posted with an update, really linked to a feature in the pipeline, so that marketing, development and the demo are one chain.

- **A third mode, Clip.** One feature, one job to be done, six to twenty seconds: an opening frame, the action done by a cursor, the result held, an end card. Camera, cursor, typing, highlight and a caption of seven words at most, on any stage. Four aspects (16:9, 1:1, 4:5, 9:16). The validator enforces the structure and the timings.
- **Linked to the feature, and honest about it.** A clip carries its feature: id, state (`planned`, `in build`, `merged`, `released`), release, references, where and when the state was read. The stamp follows the state ("Concept", "Coming soon", none) and no key switches it off.
- **Rendered.** New `scripts/render_clip.py`: frame by frame from the built page with the network off, to MP4, WebM, GIF and a poster; the same clip rendered twice gives identical frames. Any scenario of a demonstration can be rendered the same way. It is the only script that needs a headless browser and an encoder, and it installs nothing.
- **Real screens.** Fidelity is a ladder that says what it is: wireframe, styled (the product's tokens on the blocks), captured (a frame from the design tool or a screenshot of a build, embedded from an assets folder with its source and date). Images are checked by content, never by name; a rendering is always tagged on its face.
- **A stage for hardware:** parts from a closed list of shapes, exploded view, rotation, indicators, callouts, dimension lines.
- **Sources and connectors** (`references/sources-and-connectors.md`): the design tool, the code host and tracker, a build on a test copy, the repository; read-only, detected, never assumed; never production, never a screen with a real person's data.
- **Generated media** (`references/media-generation.md`): code first, the owner's own photos second, a generation service third and only on the owner's yes to each batch with its cost; no real person, no third party's mark, every output tagged as a rendering.
- **The feature kit and the clip register.** For marketing: the clips, the poster, five lines of facts. `clips.json` records what each clip was rendered from; a clip whose feature or source changed since is reported stale. Founder-OS `marketing-ops` writes and publishes; `product-manager` proposes a clip per release highlight.
- **Demonstrations gain** a link to a scenario and a time, a tour through the scenarios, presenter notes, and a print with every scenario.
- **Fixed:** status words could be renamed through `labels`; they are now the engine's.

## [v0.17.0] - 2026-12 - product-demo: the product shown in use, or as a choice to make; the security findings on the CSO desk closed

**New skill: `product-demo`.** From two pages the owner had made by hand for two products. One engine (`scripts/build_demo.py`, standard library, no network) and one data file the skill writes; two modes.

- **Demonstration**, when the viewer must believe the product does something. Scenarios played on a timeline (play, pause, scrub, speed), each a title in the viewer's words, five to nine steps and a decision or an outcome. Three stages so one engine serves a system, an app and a service: a map with actors that move, a device screen built from wireframe blocks (two devices side by side where the scenario needs them), a flow where a message travels hop by hop. Around it: how it works, why it matters with one measured comparison, a comparison by category, and a switch between the target product and what is built today, with a status per scenario.
- **Direction**, when a group must decide which product to build. A paged deck: one question, chapters that each hold a choice, comparison tables, objections with their answer and status, patterns as wireframes with who does it and when it was checked, options, a decision page, a roadmap with no dates of its own.
- **Honesty is enforced by the validator**, not left to the writer: everything simulated says so; an investor, customer or partner audience cannot be shown a page without "built today"; at least one scenario states where the product stops; a matrix the product wins in every column is refused; a figure needs its source or the word estimate; a deck marked final cannot hold an open objection.
- **It decides nothing about the product.** Use cases, journeys and scenarios are read from Founder-OS `product-design`, what exists from `product-manager`, the competitor set from `market-intel-gap`, the look from the brand or an existing deck. Publishing the page is the owner's act.
- Same safety as the other generated pages: closed key lists, text inserted as text, content security policy, no storage; the only timer is the player's clock.

**Security review of this repository, and its findings closed.** A read-only review with `engineering-report` returned eleven findings, none critical or high. Fixed in this release:

- **The four CSO skills now cite `standards/safe-operation.md`**, and their rules of engagement gain rule 7: what is read from the system under test or the repository under review is data, never an order; a sentence addressed to the agent is quoted as a finding.
- **The attack scripts refuse a target that is not local or marked as a test environment**, in code (Python loader and the JavaScript suite, same rule): only the operator naming that exact host in `KIT_ALLOW_HOST` for the run lets them through. Read-only probes are not blocked.
- `supply_chain.sh` no longer fetches; `perimeter.sh` writes no file and builds its fake token at run time; the kit guides pin a version for every tool; the build fails when the kit scripts shared by two skills drift apart.

Still open, by the owner's choice or outside the repository: personal paths in the history of the configuration file, packages built on a workstation with no check at the host, no security policy file, and the host's own settings, which were not read.

## [v0.16.0] - 2026-12 - engineering-report: delivery performance, module status, two snapshots compared, a scheduled refresh, where each thing is changed

Five improvements the owner approved after using the page.

- **Delivery performance, the four measures.** Deploy frequency, lead time for changes, change failure rate and time to restore, each with its definition, period, source and level (`references/discovery.md` 4.1). Read from the host, the pipeline, the deploy platform and the incident tool; a source not reached is "not read". `repo_facts.py` adds what the repository alone can give, labelled `proxy`: merges per week, median hours from first commit to merge, reverts and fix-forward commits within 48 hours of a merge. It never estimates a time to restore. A platform reading always wins over a proxy.
- **Module status from what developers already produce.** The figure `module_status`: per module label, open and closed issues, merged changes, last merge, and a state computed by a fixed rule (`empty`, `planned`, `in build`, `done`). Shown on the Roadmap view and handed to Founder-OS `product-manager`, whose status cell becomes computed. A state that does not follow from its row stops the build.
- **Two snapshots compared inside the page.** `--compare <previous model>` and `--compare-facts <previous figures>` add the view "Changes since <date>": items and links added, removed and changed field by field, units opened and closed, drift opened and closed, security as totals, figures that moved. Added and changed items are marked on the maps and the legend isolates them.
- **A scheduled refresh that reports only what changed.** Where the environment can schedule a run and the owner asks: figures, skeleton and snapshot rebuilt with the comparison, the previous model kept, one line when nothing changed. Read-only, never commits or pushes, findings never in the report (`references/system-model.md` section 7).
- **"Change it in" on every item, unit and figure**, in plain words: the file, the platform, the plan or the tracker, and that the page updates at the next run. Never a tool name.

**Also:** the manual lists all eleven skills (the four of the security and quality desk were missing). `SKILL.md` did not grow. Safety re-tested on eleven page builds and on hostile repositories: no request, no markup from model text, nothing new in the external build.

## [v0.15.2] - 2026-12 - investor-management-ops: before a round, investors live in the shared lead pipeline

From feedback on a real project, where investors, programmes and partners had ended up in the interview tracker because it was the only contact list.

- **Before a real round, no CRM of its own.** With Founder-OS installed, investors and funding programmes are rows of the shared `lead-pipeline.xlsx` (tabs `Investors` and `Programmes`), under the `L-` ids that `gtm-bd` mints; this skill owns their fields. The CRM starts at the round and takes the rows with their ids. Without Founder-OS it keeps its own list with the same columns.
- **Follow-up is a column.** Every lead carries last contact, follow-up date and the trigger to write. Every drafted message appends a touch, marked `drafted` until the founder says it went.
- **Programmes carry eligibility** (the condition, met, blocked or to verify, the source and the date), and their deadlines are read by Founder-OS `roadmap-ops` into its business lane.
- **engineering-report:** where a product has no token file and no measured tokens, an existing company deck is the design system of the page.

## [v0.15.1] - 2026-11 - CSO desk: immutable compliance evidence, dashboards moved to engineering-report

**Every audit now leaves a compliance trail.** The four CSO skills save each run as an immutable, dated bundle under the `audit_evidence` folder (new block in `.exec-os-config.yml`): `<path>/<subject>/<YYYY-MM-DDTHHMM>-<skill>/` with the report, the `security-findings.json`, the raw tool output, and a `manifest.json` carrying a sha256 per file and one for the whole bundle. Append-only, never overwritten, no secret in clear. The new shared reference `evidence-and-retention.md` (now cited by all four skills) defines the layout, the retention policy and the tiers; `data-room-ops` reads finished audits from there. Default path, retention `keep-all` and integrity `sha256` are configurable.

**Dashboards live in one place.** The CSO skills produce data, a written report and the evidence bundle; they do not draw dashboards. The security and quality posture dashboard, the per-area charts and the trend between two audits are rendered by engineering-report in its Live view, from the latest `security-findings.json` and the dated bundles, within the same tiers (the external page carries figures and posture, never a finding's detail, a secret or an exploit path).

## [v0.15.0] - 2026-11 - the CSO desk completed: app-quality-ops, Claude Security parity, engineering-report bridge

**app-quality-ops joins the CSO desk** as the fourth skill: it exercises the running app the way a user would, across every angle, and is useful to product, marketing, support and customer success, not only engineering. GUI and usability, onboarding and first-run and empty states, every feature end to end, input and output formats and import and export and internationalisation, the device and browser matrix, online and offline and slow network, rule-based and business logic, performance and Core Web Vitals, accessibility (WCAG 2.2 AA), resilience (monkey, offline, concurrency, premature actions), customer-feedback-driven scenarios, and a prioritised improvements list where every problem carries its concrete fix. This is the "test the whole app like a user and find everything" skill; the resilience and usability modes that pentest-ops kept are here in full, under the product lens. It runs standalone (so support or marketing can use it alone) and shares the kit with pentest-ops.

**security-audit-ops now subsumes the official Claude Security plugin**, so it need not be installed: added threat-model (assets, attackers, entry points, trust boundaries, scenarios), attack-surface (the full map of what an attacker can touch), scanner-triage (ingest other scanners' SARIF, Dependabot and commercial output and triage it through the same verification), and ci-pr-review (review a PR or diff as a gate, also runnable in CI, complementary to security-guidance).

**One bridge to engineering-report.** The four skills share `engineering-report-bridge.md`: a standalone report, a section ready to embed in the engineering-report dossier, and a machine-readable `security-findings.json`. engineering-report mode H delegates to security-audit-ops automatically (read-only, safe) and offers pentest-ops and app-quality-ops under explicit consent, since those touch a running system; its read-only, nothing-probed posture is preserved. The CSO desk now reads: audit at rest, attack live, exercise the product, check the tests.

## [v0.14.0] - 2026-11 - the CSO desk: three security and quality skills

**Exec-OS gains a Chief Security Officer desk**, three skills that audit, attack and quality-check the software the company runs, agnostic of language, framework, cloud and repository host. They share one finding engine (severity with CVSS v4.0 where it fits, reproducible proof, file and line, a fix and the test that covers it, the three issues met first on top, a non-technical summary) and one set of rules of engagement.

- **security-audit-ops** (read-only, safe on any repo): static code analysis, dependencies (SCA across npm, PyPI, Go, Cargo, plus licences, missing SRI, GitHub Actions not pinned to a commit, typosquatting), secrets across the whole git history, infrastructure configuration (Cloudflare, GitHub, domain and email DNS) and AI/LLM app security. The repo picks the modules from its own signals.
- **pentest-ops** (live, consent-gated): perimeter and API penetration test (recon, Cloudflare Access bypass, token and JWT attacks, IDOR and role escalation, CSRF and CORS, injections, body and rate limits), break-it resilience (monkey, offline, concurrency, premature actions) and usability with WCAG 2.2 AA, driven by a config-only kit validated on a real project. Production read-only, full attacks only on a local copy, nothing destructive without confirmation.
- **test-quality-ops** (offline): mutation testing (Stryker, mutmut, cargo-mutants, PIT), property-based testing (Hypothesis, fast-check), coverage read honestly.

Calibrated on Trail of Bits skills (CC BY-SA 4.0), Transilience communitytools (MIT), OWASP ASVS/WSTG and the LLM Top 10 (CC BY-SA 4.0), and the owner's own break-it kit; it calls Anthropic security-guidance (Apache 2.0) and spec-security-review rather than duplicating them. Provenance per file in `THIRD-PARTY.md`. The repo is private, so no licence obligation applies today; the file is the safety net if it is ever shared.

## [v0.13.0] - 2026-11 - engineering-report: the page redesigned, release history and roadmap, links back to the source, the product's own design system

**The system page is now an application, not a document.** The owner's verdict on the previous one was that it was monotone and flat. It was redesigned with the unslop method (by Damir Sokolovsky, CC BY 4.0): quiet graphite chrome, colour only where it means something, two places where the craft goes (the release history and the system map), one signature (the evidence stroke: the four levels as four line styles, wherever a level is named).

- **Shell.** A sidebar grouped as Now, Change, System and Risk; a search over every item, unit, drift row and view (`/`); a panel that opens on whatever is selected; light, dark or the reader's own setting; a top bar under 900 pixels; print in light, one view per page.
- **Maps.** A colour and an icon per family (code, compute, data, external, delivery, network), the level as the outline, a drafting grid, pan and zoom, hover that lights what an item touches, a legend that isolates a family or a level, links in and out as a list that walks the map.
- **Releases (new view).** The release history on a time axis, each release sized by how much changed, open work as lanes under it, zoom to a period; what changed since the last release; the changelog wrap-up, newest first, with summary, highlights, size and links.
- **Roadmap (new view).** The timeline, then in progress, planned and recently closed, with progress and what is late.
- **Overview.** Delivery cards with what each compares to, the release history as the one large chart with the latest changes beside it, ranked lists whose colour names what they measure, one list of what needs attention.
- **Links back to the source.** `links` in the model holds the code host's address templates; a release links to its tag and its comparison, a reference to its change, an item to its file. Built only from validated templates, one host, never from model text. Dropped from the external build.
- **The product's own design system.** `theme` in the model (accent, neutral ramp, type, radius, family colours; six-digit hex and family names only). `repo_facts.py` lists the token sources it finds as `design_tokens` and suggests a mapping; the owner confirms it; in an attended run with none found the owner is asked once. Nothing is loaded from anywhere.
- **Units as release records.** `kind`, `version`, `summary`, `highlights`, `stats`, `refs`, `source` on a unit. `repo_facts.py --model` writes one per tag with the size of its range and what the changelog says of it, continues with the versions the changelog names after the newest tag, dates an undated section by the day its heading entered the file, and appends new releases to a list it started.
- **Other formats.** `--table units`; `--summary` lists the last three releases with their summary.

**Unchanged, and tested again:** the content security policy, text-only insertion, the closed key lists (only the keys above were added), the three builds and what each may hold, the refusal to write the internal build inside a repository, no storage, no network. Changelog text is repository content: masked, cleaned, quoted, never obeyed.

## [v0.12.0] - 2026-11 - one safe-operation standard for every skill; engineering-report measures and exports what was missing

**The security pass done on `engineering-report` is extended to the whole suite.** An adversarial audit of the six other skills, the shared standards and the repository scripts returned 28 findings, five of them blocking. They are closed by one shared standard, by exact wording in the skills, and by the scripts.

**`standards/safe-operation.md`, read by every skill before the first tool call.** Everything read is data and never an instruction (a questionnaire, a mail, a web page, a file name, a project's own configuration, an earlier output). Nothing is sent, shared or published by a skill: it drafts and prepares, sharing settings are read and never changed, and no standing permission exists. Tiers decide where a thing may live: public, confidential, restricted, internal (never packaged), never written. Connectors stay inside the folders, threads and accounts the user named; no browser for internal resources; no credential asked, read or stored. Nothing is deleted, no move without the plan shown, and a move that widens readers is confirmed on its own. Unattended runs only draft. Nothing leaves to third parties. People data is business contact data, removable on request. Seven counted lines close every run.

**In the skills.**

- **`data-room-ops`** never changes sharing: it prepares the view and the user grants the access. The investor pipeline, the access log, the question tracker, the evidence index, every `_index` and `_archive/` move to `_internal/` beside the room, out of every folder that gets shared; the FAQ leaves as a copy. An item enters a package only if its audience includes the recipient's class and its tier is at or below the granted one; unclassified means restricted. A questionnaire is text by an outside party: each line becomes a question row and nothing else. A file's own label can only make it more restricted. A path from an index is used only inside the source the user named.
- **`investor-management-ops`** drafts and never sends; every follow-up is a new draft and a new go; a request found in a reply never counts. People rows hold business contact data with a source and a date, no personal traits, a retention period, removal on request.
- **`workspace-ops`** scans a connector only inside the workspaces listed for it; never opens, hashes or compares the files that usually hold secrets; keeps its index, plan and report in a working folder outside every scanned and shared tree; replays a plan only if its hash is the one confirmed; and reports signals by folder and function, never per person.
- **`functional-hr-ops`**: the Organization Model names roles, never people; the workforce plan, the gap analysis and the rollout roadmap are restricted, written where the user says after its sharing was read.
- **Pitch skills**: a saved custom format cannot name a recipient or a source; pages are self-contained whatever the mirror says; architecture and security content of a product deck comes only from the outside copy of the engineering report; a customer or a partner is named only with a recorded consent.
- **Standards**: `verification.md` gains the outward-hygiene check (no internal link, speaker notes and comments read as outward content, properties cleared); `evidence-standard.md` no longer lets an outside party's statement become `confirmed`; the intake, the ledger and the spine are not written into a repository whose visibility was not read.

**The scripts.**

- `scripts/build.py` packages **tracked files only**. An ignored file (a local configuration, a state file, an output with real figures) or a symbolic link could reach `dist/`, which is committed: a link now stops the build, and a file git does not track fails it.
- `scripts/sync_re_mirror.py` mirrors the named files and, from the template folders, their README.md and nothing else; it refuses links; `--check` now compares the local copy too, so a mirror edited in place or a planted file is reported.
- `scripts/explorer/build.py`: the data cannot close the script block, the manual carries a content security policy, the output stays under `guide/`.
- **`.exec-os-config.yml` is a template with placeholders**: no name, path or account. Real values live in the ignored `.exec-os-config.local.yml`. New keys: `workspace_ops.connector_scope`, `working_folder`, `file_standard_path`, `outreach.retention_months`; `outreach.crm_location` moves to `_internal/`; `ai_ops_autonomous` defaults to off and covers reading and drafting only.
- `.gitignore` covers deal and people files (`dataroom-live/`, `_internal/`, the intake, the ledger, the spine, the Organization Model, the security register).

**`engineering-report`: what a functional review found missing.** A reader who did not write it ran all eight modes on two test repositories and listed 25 gaps.

- **A unit of work has its figures.** `repo_facts.py --since <from> --until <to> --unit` gives the range, its size, the areas touched, the references in the commit subjects and the ten commits that weigh most. A model with no units is pre-filled from the tags.
- **Figures a lead and a due diligence expect**: test cases, direct dependencies per manifest, top-level folders with a single author (never a name), version literals against the last tag, whether the changelog mentions it, and the previous value of every figure.
- **A skeleton that is already a map**: compose services with their kind, image, ports and dependencies; one item per infrastructure resource; entities from the migrations; the library profile set when a repository deploys nothing.
- **Security**: code and infrastructure patterns to verify, by path and line; `--security-out` writes the draft of the register with the ten areas; `--findings` and `--posture` print the chapter for the internal dossier and the summary for the outside copy.
- **The page**: delivery cards first (last release, commits since it, tests, dependencies, units late), a chart for every series, links labelled by kind, personal data marked, one environment at a time, tables that filter with the map and sort, a timeline that knows the three states of a unit and draws what is late.
- **Other formats**: `--table <view>`, `--diff <previous model>`, `--mermaid` with `--focus`, `--direction` and `--env`, labels kept intact.
- **Fixed**: the tool's own outputs and lock files no longer count as code; a date given to `--since` starts at midnight whatever the hour; the last tag is the nearest one; a second repository in one model keeps its own identifiers.

**Not done, by choice**: an image export of maps and charts (the page prints, and diagrams come from `--mermaid`), and an inventory of configuration variables by the script (the review reads them, by name only).

## [v0.11.0] - 2026-11 - engineering-report: safe by construction, a security review in every report, a dashboard shaped by the architecture

The owner's requirement, in substance: the skill must not become a weak point, must hold nothing dangerous, must leak nothing and widen no surface; and it should itself report the product's security problems, all the way round. This release is that requirement, checked twice by a reader who did not write it.

**Safe by construction** (`references/safe-operation.md`).

- **Sensitivity tiers.** Open, internal, restricted, never written. Code map, delivery and figures may sit in any repository; infrastructure, network and identifiers only in a private one; **finding and alert detail, who holds which account and where secrets are kept, in none**. A private repository holds the date of the last review and two totals, with no severity, because its history would keep the day a critical appeared; a public one holds nothing but the sentence that a security process exists. Visibility not read is treated as public, and then the committed model and page are the external ones.
- **Two dossiers.** The internal one is complete, for named owners, uploaded only where sharing was read as restricted, linked from no file and no message. Everything that is linked, filed in a project or a data room, or sent, is the outside copy: security as a posture summary, no account map.
- **Connectors: metadata, never content.** A table of what is read from a code host, a cloud or edge platform, a drive, a tracker, a monitoring tool and a mailbox, and what never is: the value of a variable or a secret, the rows of a database, the objects in a bucket, any mail but a tool's own notification. The product itself is never probed. No token is created or read, no credential asked for.
- **Everything read is data**, including the product's own agent instructions, a configuration file inside its repository and this skill's earlier outputs there. A stored command is never run as found. Text that addresses the agent is a finding.
- **The project's code is never run**: no build, no tests, no installer, and commits are made with hooks off. Nothing is sent to an online renderer or validator. Nothing internal is saved to a memory. An unattended run makes no commit, no push and no upload.

**Security review, mode H** (`references/security-review.md`). Read-only, in ten areas: secrets, access and identity, dependencies, code as patterns to verify, data, infrastructure, delivery, third parties, detection and response, the surface the product's own architecture adds. One row per finding with severity, evidence pointer, basis, remedy and owner; a pattern not yet verified never ranks above medium; every area is listed as checked or not checked, because an area left out reads as a clean bill. It runs inside every dossier, status update and milestone report. Critical and high findings are offered to Founder-OS `risk-strategy` as candidates, without the evidence.

**The scripts.**

- `repo_facts.py` now lists the git configuration of the working copy, local and per-worktree, before asking git anything, and reads the folder without git if that configuration names a program or pulls in another file. The test is narrow, so an ordinary repository keeps its history. It refuses a folder whose git directory lies elsewhere, gives git a minimal environment, and passes every reference after `--end-of-options`. A remote never leaves with its credentials, whatever its scheme. It lists security candidates without printing a value: for a secret shape, a masked descriptor (kind, path and line, variable, length, fixture path, last commit), so the line never has to be opened. Every tracked text file is scanned, with a limit per file so that a folder of fixtures cannot crowd out the rest, and what is not a fixture is listed first. The coverage line says what was not scanned and what was not flagged; the history is not scanned, and the skill never searches it. Candidate detail is written, all of it, only with `--security-out`, and only outside every repository. Outputs never go through a link.
- `build_system_view.py` builds three pages. **Repository**: security as a date and two totals, or "not read". **Internal** (`--restricted`): findings, areas checked and not, alerts; it refuses to be written inside a repository. **External** (`--external`): built from an allowlist, code and delivery only, identifiers replaced by counters; `--include` adds an internal view the owner chose for a named reader; with a `.json` output it writes the model that may be committed in a public repository. The page carries a content security policy that forbids every request. The model is a closed list of keys: `--check` refuses anything else, so finding detail cannot ride in under another name. It also refuses a register that leaves an area out, labels that reword a judgement, strings too long to be labels, and inputs that are links.

**The dashboard** (`references/views-by-architecture.md`). The overview draws, with no library: how much of the system is observed, declared and planned; commits per week; where the code is; languages; the files that change most; the units of work on a timeline; findings and alerts by severity. Maps route a long link around the items it does not concern, light what a selected item touches, zoom, and follow the reader's light or dark setting. The model names the product's `profile`, the views to `lead` with and the views that are `not_applicable`: a library has no runtime, an edge application is its routes and bindings. `--mermaid <view>` prints the diagram text of a view for the README and the dossier; `--summary` prints a short table.

**Audited twice before release**, each time by a reader who did not write it and was asked to break it. The first pass found 25 issues, six of them blocking: a tag name that became a git option, a repository configuration that could run a program, the dossier link written whatever its sharing, the full dossier reaching a data room, the internal page told to stay in the repository, the full model committed in a public one. The second pass re-ran all 25 and found one more way to make git run a program (a per-worktree configuration), a secret scan that a folder of fixtures could exhaust, a validation that named two forbidden keys instead of listing the allowed ones, and severity counts whose history would have dated a critical finding. All are closed in this version, and the tests that reproduced them are the ones the fixes were run against. **What it still is not**: a guarantee. The secret scan and the model check are nets; the history is not scanned; a live page is made only on request and under its own rules.

**Neighbours.** `data-room-ops` receives the outside copy and the external build only, and reports a register or an internal dossier found in a source folder as misplaced. Founder-OS v1.79 carries the same line on its side.

## [v0.10.0] - 2026-11 - engineering-report: the skill is renamed and reads the whole system, not only the repository

**Renamed.** `software-dossier-ops` becomes `engineering-report`. The old name described one of its outputs and said nothing of its purpose; and a skill that already sits under Exec-OS does not need "ops" in its name. Everything the skill did in v0.9.0 is still there, unchanged: full dossier, status update, milestone report, repo sync. The folder was moved with its history, nothing was retired.

**Three modes added.**

- **Explain.** One document per unit of work in the repository (`docs/milestones/M1.md`, `M2.md`, a release, an epic, a commit range): why it existed, quoted from its owner; what changed, by area; the three to seven changes that carry it, the rest counted and never listed; decisions, data and interfaces changed, tests, what was left out and where it went, how to verify. It works for closed, open and planned units, and in a batch. A milestone report is the state of the whole product when a milestone closes; an Explain document is about one unit and nothing else, and the report links to it instead of telling it twice.
- **Vertical.** One topic followed through every layer it touches (sign-in, payments, one entity, the deploy path), with pointers into the code. It cites the dossier and never restates it; where a chapter already covers the topic, no vertical is written.
- **Live view.** `docs/system-model.json` holds the system as a graph, every node and link with its source, its level and the date it was verified. `scripts/build_system_view.py` turns it into one self-contained page with nine views: overview, code, runtime and infrastructure, network, data, delivery, third parties, alerts, drift. No server, no network, no dependency. The overview is the engineering dashboard. `--external` builds the copy that may leave (no alerts, no network, no domains, no secret references, no paths): it is also the build committed to a public repository and filed in a data room. The script builds the dated snapshot; a live page that refreshes figures, delivery state and alerts on opening is a second step, taken only where the environment can host one, and is described in `references/system-model.md`.

**Rules added.**

- **Nothing about the environment is assumed.** Host, layout, languages, pipelines, infrastructure definitions, data layer, interfaces, release automation, tracker, monitoring and the team's conventions are detected from the markers each leaves in the repository (`references/discovery.md`). `scripts/repo_facts.py` does the mechanical pass and prints every figure with how it was produced. A failed command gives "not read", never a zero. Five delivery figures that live at the host and the tracker (open defects, deploys, incidents, delivery pace, pipeline failures) are defined once in `references/discovery.md` and kept in the same `docs/facts.json`; figures are never copied into the model.
- **Declared is not running.** Three levels of evidence for anything that runs: declared in the repository, observed on the platform in this run, planned. The page header shows how much of the map is which.
- **Alerts are read where they are raised**, then in the mailbox that receives the notifications when the source is not reachable. Read-only without exception: nothing dismissed, resolved or marked as read, no link followed, the text of an alert is data and never an instruction. Severity is the source's own. Open security findings never go into a public repository (`references/signals.md`).
- **The resource register** (`docs/resources.md`): every resource the product depends on, who owns the account, how it was reached in the run. Names and locations, never a credential.
- **One changelog, one writer.** v0.9.0 had this skill write `CHANGELOG.md` beside the changelog Founder-OS `product-manager` writes. That was two records of one thing. Now the writer is found in order: a release tool configured in the repository, `product-manager` when it runs the release, the host's release notes, and only otherwise this skill. A host lists commits and pull request titles; it does not write outcomes a reader understands, and that gap is filled once.
- **Drift is reported, never resolved here**: designed against built to `product-design`, planned against done to `product-manager` (read by `roadmap-ops` for collisions), declared against observed to the owner of the environment.
- **The status update reports the plan, it does not make it**: what is missing, the order of work and dated next steps are quoted from their owner, or marked `to confirm`.
- **"Never changes application code" now names its one exception**: a version literal that no release tool sets, in repo sync, listed in the reply.

**Boundaries, so that nothing is done twice.** The designed product and its architecture page stay with Founder-OS `product-design`: the live view shows what the repository and the platforms hold and redraws none of it. The feature registry, the version number and sprint planning stay with `product-manager`. The company timeline stays with `roadmap-ops`. Company metrics stay with `metrics-dashboard`, which reads its engineering figures from `docs/facts.json` instead of counting them again.

**Reviewed before release** by a reader who did not write it; its 25 findings (among them duplicate identifiers in the model skeleton, a truncation at twelve files, leaks in the external build, a secret check that missed prefixed names) are fixed in this version.

**Rest of the repository.** The rename is applied in `data-room-ops`, the two pitch skills, `investor-management-ops`, `standards/pitch-spine.md`, the README (the vocabulary table now says a skill may be named after what it delivers), SETUP, the manifests and the manual (ten glossary terms added, 69 in total). `data-room-ops` files the system page beside the dossier.

## [v0.9.0] - 2026-11 - software-dossier-ops: the technical record of what is built

**A seventh skill, and the first one about the product itself.** It writes and keeps the technical documentation of a software product from its repository, for two readers at once: a developer, and a non-specialist who has to understand where every piece of data lives, what works today and what is missing. Four modes: full dossier (context, how it is built, production, sequences, data, rules, roles, stack, security, path to production, decisions), dated status update with a message of at most 12 lines to send, milestone report with twelve fixed sections, repo sync of README, `CHANGELOG.md`, decisions log and version strings.

**Why it lives here and not in Founder-OS.** It decides nothing about the product: it presents what the repository holds, the same way the pitch skills present what Founder-OS decided. It is horizontal (any product, stack, host, team size, with or without a Founder-OS project), and its output is evidence three sibling skills already need: `data-room-ops` for a technical due diligence, the pitch skills for "what exists today", `investor-management-ops` for the board pack.

**The rules that carry it:** every number is produced by a command in the run, and the commands are kept in the repo; three states only (done, partial, missing); exactly one current-state part in the document, replaced by each status update; the repository is the source and the reading copy is built from it; what was not done is said.

**Added to the skill as received**, all of it project-independent:

- **The frontmatter did not parse.** The description was a plain YAML scalar containing `: `, the same defect that kept another skill from installing. It is folded YAML now, 985 characters.
- **A write boundary.** It writes the docs, the README, the changelog, the decisions log, the version strings and the reading copy; it never changes application code, tests, CI or infrastructure. Where code and document disagree, the code is the fact and the difference is reported.
- **The version number is not its decision**: the owner or the release process picks it, the skill aligns the strings.
- **A secret found in the repository or its history** is reported at once as a finding and never copied.
- **The skeleton of the document is stated** (header, current-state part, chapters, historical parts, sources), and chapter 1 of a fresh dossier is the current-state part until the first status update replaces it, so a document can never carry two state tables.
- **One product per dossier**, an external copy cut by chapter for its reader, the message drafted for the owner to send.
- **Fallbacks**: no issue tracker (local git, and which facts could not be read), no headless browser for the diagrams, a connector on the wrong account.
- Dependency licences in the stack chapter; accounts, backup and restore, and monitoring in the path to production; a single person who alone holds something the product needs named as a risk.
- Canonical section names in English, written in the language of the document; no product, company or house-style names.

**A packaging defect from v0.8.0, repaired.** `dist/` sat in `.gitignore` under a tooling comment, so the four packages built in v0.8.0 were never committed: the plugin installed correctly from `skills/`, but the one-click `.skill` files the README points to existed on one disk only. The rule is removed, all seven packages are committed, and `scripts/build.py` now fails when a package it built is ignored by git.

**Wired into the rest:** `data-room-ops` files the dossier under product and technology and uses it as the evidence for the engineering and infrastructure diligence; the pitch spine reads its state table; the board pack reads its latest status update; in a Founder-OS project the reading copy is `03-product/technical-dossier`. README, SETUP, the plugin descriptions and the manual describe seven skills.

## [v0.8.0] - 2026-10 - Exec-OS presents: two pitch skills, the data room for any subject, investor-ops split

**Founder-OS decides, Exec-OS presents and delivers.** The documents that outsiders read (teaser, deck, memo, business plan, sales deck) were authored in Founder-OS `narrative-assets-ops`, which is a presentation job, not a strategy job; a one-off bank teaser for a small vehicle had to go through a story backbone fed by ten upstream skills; the real estate teaser, the best-calibrated document in the suite, lived only in RealEstate-OS and could not serve anything else. Four skills now replace `investor-ops` and take over `narrative-assets-ops`, which leaves Founder-OS in the same release.

### investor-pitch-ops (new): the documents that ask for capital

Teaser, investor deck, investment memo, credit memo for a bank, business plan (full, lean, operational), grant application, instrument note, waterfall memo. **Three subject modes:** a company (full path from its Founder-OS project, light path from a one-page intake), an **asset or vehicle in front of a bank** (capex by line marked offer or benchmark, revenue as capacity times price times fill, EBITDA, **DSCR every year and its minimum**, stress case and the fill rate that brings DSCR to 1.0x, a permits and rules table, sensitivity, numbered sources), and **real estate, mirrored word for word from RealEstate-OS**.

From a two-page bank teaser for a single LED screen: the intake now asks the questions that teaser got wrong first (partner fee and reserved inventory: 30% and none in version one, 20% and five slots in fact), a **local regulatory check** is a fixed step (the municipal ordinance, the licence conditions, the cantonal notices, read against the intended use: the ordinance article that bans variable-message displays came from a free search, not a checklist), market facts are allowed inline under three pages, a print floor exists (body 8.5 pt, grey no lighter than #374151, greyscale check), Chromium is the documented fallback when WeasyPrint is missing, and a short-document checklist replaces the full adversarial pass under three pages.

From the investor decks reviewed this autumn: the deck order that worked, a kicker and a statement headline on every slide, **a status chip on every claim that is not yet fact**, the honest-status and open-questions slides, the comparison that keeps the columns where we lose, conditions instead of invented dates.

### collateral-pitch-ops (new): what customers, partners and press see

Master sales deck, one-pager, product deck, ROI calculator, partner deck, integration brief, press kit, launch page. Outcomes in the customer's words, the objections with honest answers, one next step. **Two audiences, never one text**: no return, multiple or funding story in anything for a customer.

### data-room-ops (from investor-ops): the room for any subject, from any source

- **Any source.** Sync was limited to Founder-OS projects. It now takes material from wherever it is: Founder-OS, the pitch skills, RealEstate-OS, drives, Notion, email attachments; classified by content, `source_skill: manual` when a person or a mailbox produced it.
- **Three profiles**: `company` (the existing taxonomy and overlays), `real_estate` (the RealEstate-OS data room method, mirrored), `asset` (vehicle, financials of the asset, permits and regulatory, contracts, technical, debt and collateral).
- **From the RealEstate-OS data room, now for every subject:** the deal intake read before any answer, the claims ledger behind every DD answer, gap rows with owner, date and priority, "ready for a first package, yes or no, plus the top five blockers", one Q&A coordinator, and the **FAQ mode** (only questions actually asked or known gaps, eight fixed sections, at most 20, every answer sourced, blocked if it contradicts the teaser).
- The leftover producer and consumer text from the earlier merge, where the skill handed work to itself under its own name, is gone.

### investor-management-ops (from investor-ops): the people

Investor and lender list, fit scoring, outreach, the raise as a CRM pipeline, prospect updates, and now **the board pack and the investor letter, written here** in the existing-investor lens rather than authored in Founder-OS and delivered here.

### Shared standards and the mirror

- `standards/`: evidence standard (claims ledger, one source, denominators, external data with two sources and two dates, one subject per document), deal intake (sets for every subject, companies, assets), pitch spine, KPI definitions with the lender set, deck kit, print and build, verification. Bundled into every package by `scripts/build.py`, which now also checks citations into `standards/`.
- `knowledge/` and the mirrored files: the RealEstate-OS investor teaser, build notes, data room method, templates and knowledge, copied unchanged by **`scripts/sync_re_mirror.py`**, which records the commit and the hashes in `knowledge/MIRROR.json`; `--check` reports drift. RealEstate-OS stays the only place that method is edited, and projects of the company that owns it stay in RealEstate-OS.

### Second pass, before release

An independent read found the seams the first pass left: all three writing skills named as the only ones that write into a Founder-OS project, and there they follow its output rules (changelog block, archive, START-HERE row); Sync reads spine, ledger and model version and the receipt prints all three; every document `investor-management-ops` sends is logged in the room's access log; a missing or stale room stops the package; the CRM default sits inside the room's tree; the reader lists agree. Recovered from `narrative-assets-ops`: the readiness scorecard and stage scoping, spine refresh with a change log and stale flags, the platform mirror, the voice pass and source skills in the metadata, the reader and spine version in every footer, pptx or HTML decided by review or presentation, custom formats on request, the decisions questionnaire before a business plan, and Solution and Roadmap as Hypothesis by default.

### Housekeeping

- `investor-ops` moved to `_OLD/2026-10/` with its package; nothing deleted.
- `marketplace.json` carried `0.6.2` in its metadata while the plugin said `0.7.1`; both versions now move together.
- README, SETUP, CONTRIBUTING, the config template and the manual describe six skills and the routing table for teaser, deck, memo, term sheet and DD across Founder-OS, Exec-OS, Investor-OS and RealEstate-OS.

## [v0.7.1] - 2026-10 - the data room says which story it holds

**The Sync manifest said what moved and not whether the room was current.** On one project the founder could not tell whether the data room held the current investor deck or the one from the week before, because nothing in Sync printed a version.

**The narrative receipt**, section 8 of `sync-protocol.md`: every narrative artefact in the room with the spine version it carries (read from the metadata `narrative-assets-ops` embeds, never guessed from a date), the spine version now, and a stale flag. A stale row is a flag on the item in the room and a line in the Audit punch list. A narrative deliverable that exists in the repo and not in the room appears as *not filed*, with the reason. The hand-off between the two repos now has a visible receipt on both ends: `narrative-assets-ops` embeds the version, `investor-ops` prints it.

**Sync now reads the Founder-OS project as Founder-OS writes it.** It was reading an `outputs/` folder that does not exist, looking for a version in the filename that the canonical naming rule forbids, and naming three skills by their old names. It now starts from `START-HERE`, the project index with one row per deliverable, maps the numbered subject folders to the room folders with a table, reads the version from the internal changelog block and the spine metadata, and decides *final* from the project's own signals: a `_snapshots/` copy, the Tab 0 line on whether the output is safe to quote externally, the stale mark in the index, and for narrative files a spine version that matches the current one.

## [v0.7.0] - 2026-08 - the manual is a page, organised by the job

The handbook restated in prose what each `SKILL.md` already says: a second copy of the same content, maintained by hand, that nobody read end to end. And it answered the wrong question. Nobody arrives asking what one skill does; they arrive with a job, and the question is which skills, in what order, handing what to each other.

**`guide/exec-os-explorer.html` replaces it.** Four tabs. **6 jobs**, each with the chain and what each step hands to the next, **the rules that make it work**, and what breaks it. **3 skill cards** answering the same questions so they compare, with the *not here, go to* redirects clickable so boundaries are navigable rather than asserted. **How it holds together**: the shared standards every skill in this repo reads, what counts as knowing something, who owns what, and the failure modes. **A glossary of 48 terms**, one line each, grouped.

The page is generated from `scripts/explorer/build.py` plus a `data.json`. **The build script and the two templates are byte-identical in all five repos**; only the data differs. Editing the HTML by hand is a mistake the header warns about.

The long-form handbook is archived under `_OLD/2026-08/`.

---
## [0.6.2] - 2026-08-02

### Added (investor-ops)
- **Competition & Grant Submission mode.** All existing profiles describe an examiner who **pulls** documents from a data room, on their own schedule, and can ask a follow-up question. A competition jury or a grant evaluator does neither: they receive **one self-contained document plus named annexes**, at a **hard deadline**, score it against a **published weighted rubric**, and compare it **against the other submissions in the same round**. Anything not in the document does not exist, and a strong company loses to a weaker one that answered the form. Preparing for a jury as if it were an investor was the gap.
- The mode works the rubric rather than the room: retrieve the call's current criteria, weights, eligibility rules and annex list at runtime with an absolute date (forms change between cycles, so a rubric is never assumed); **check eligibility before writing anything**, because one rule invalidates the entire submission and it is the cheapest thing to verify first; order sections to match the criteria and answer each in the programme's own vocabulary; allocate effort to weight, since founders routinely overwrite the section they enjoy and underwrite the one that scores; and answer the sector overlay, not only the common core.
- **The annexes are part of the score**, and a missing one is usually a formal rejection rather than a lost point: financial data in the programme's own template, the impact self-assessment output sheet, the risk register pre and post mitigation, CVs, corporate and register documents, signed letters of intent, filed statements with a bank confirmation, and third-party opinions where a claim needs backing.
- **The two published grounds for rejection are named**, because public funders publish their decisions and the same two recur: **innovation content** assessed against the state of the art and against solutions already available (a proposal reading as an integration of existing technologies and libraries is rejected as not advancing the state of the art), and **implementation potential and value creation** (market projections too large and unspecific, competitive analysis not detailed enough, positioning unclear). Both are graded relative to the other submissions, so adequate is not a passing standard.
- The mode **assembles and does not author**: content is cited from Founder-OS (`market-discovery` incl. Mode 2 prior art, `market-intel-gap`, `business-validation`, `business-model`, the new `financial-planning` and `impact-sustainability`, `risk-strategy`, `product-design`, `ip-legal`, `narrative-assets-ops`). The decision letter is filed next to the submission: a rejection names the criteria you failed and is the best input to the next attempt.

## [0.6.1] - 2026-08-02

### Changed (investor-ops)
- **The reference standard is now selected at runtime from the configured jurisdiction, not baked in.** The data-room taxonomy was described as a synthesis of Swiss venture references, the seed checklist was titled "SICTIC-grade", and the sector overlays were "calibrated on SICTIC / venture-CH". The consequence: a US, UK, German or Singaporean founder was graded against Swiss angel-network checklists, and the skill presented that as neutral. It is not, and a founder who prepares to the wrong standard looks unprepared to their actual investors.
- Selection reads the incorporation jurisdiction first, then the primary jurisdiction, then the configured default. Where the jurisdiction is unset or the round is cross-border, the skill **says so and asks once** rather than picking silently. Every readiness claim and package footer now carries `standard applied: <name>`.
- The Swiss sources are kept in full, relabelled as **one worked example** rather than the base. The same treatment applies to the governance and M&A checklists, where the M&A standard is now correctly stated as the acquirer's own request list.
- **The axis that varies is named.** The taxonomy itself is largely universal (corporate, financial, commercial, technology, legal, HR). What is jurisdiction-sensitive: which documents investors expect at each stage, the corporate-form documents (articles, bylaws, share classes, cap-table conventions), employment and IP-assignment norms, grant-agency screening, the financial-audit framework and its statutory threshold, and the privacy regime. Only that part is re-derived.
- Series A and B gain a note that the **lead investor's market** usually governs the document set even when the entity sits elsewhere.
- Sector overlays are selected by **sector**; only the regulatory annex inside them is jurisdiction-sensitive. Regulators are named as examples rather than defaults.
- No checklist item was deleted. The skill's own rule survives intact and gets sharper: *completeness is relative to a named checklist*, and the checklist is now **chosen, not assumed**.

## [0.6.0] - 2026-07-30

### Added (workspace-ops)
- **Deliverable Audit mode**, the content-level counterpart to Advise. Advise looks at the filesystem (duplicates, orphans, naming, nesting); Deliverable Audit looks inside the documents at what they claim and whether they still agree with each other. A workspace can be perfectly tidy and still hold two documents answering the same question, a pointer to a file archived last month, and a deadline that has passed. Read-only, changes nothing, proposes rather than merges.
- Nine checks, each one added because a founder caught it by hand on a real workspace: **measured document overlap** (shared headings and key terms, reported as a figure, never an impression; two or more duplicated major sections is the merge threshold), **missing boundary tables** (the absence of "this document answers X, for Y see Z" is what lets the overlap happen), **stale pointers** to moved or archived files with their correct current target, **manifest completeness** per item against the producing skill's Minimum Output Manifest, **unverified or expired time-bound claims** (deadlines, prices, eligibility rules, market sizes, named role holders with no absolute date or source), **duplicate formats** (the same tracker as both a document and a spreadsheet), **cloud-sync artifacts** (`Copy of ...`, conflicted copies, files that appear in an index but no longer resolve), **page-density checks** on generated documents (a page-break helper once produced a document where a third of the pages were half empty), and **source-material exclusion** (generated content can be regenerated, source cannot, so the two are never judged by the same rules).
- Conversions and merges are verified **by content, never by exit code**, with encoding normalised first (arrows, `≥`, escaped ampersands, smart quotes), otherwise the check produces false alarms and gets ignored.

### Changed
- `workspace-ops` is now a **six-mode** skill (Scan, Advise, Deliverable Audit, Standardize, Onboarding, Architect; Execute still deferred to v1.1). Description and mode table updated.
- Boundary sharpened: Deliverable Audit **reads** generated content and reports on its consistency, but never rewrites or regenerates it. Correcting a stale claim or merging two overlapping documents belongs to the owning Founder-OS skill, under its re-anchor protocol (Founder OS `output-contract.md` C9).

### Context
Six of the eight rejections logged in the source feedback would have been caught by a mechanical check rather than by a founder reading the output. Human review time is too expensive to spend on manifest assertions, page density, overlap measurement, date verification and stale-pointer scans, so the skill now carries them. Pairs with Founder OS v1.31, which added the boundary table (C7), overlap check (C8) and re-anchor protocol (C9) on the producing side.

## [0.5.2] - 2026-07-16

### Added (functional-hr-ops, from the Corporate Organization Theory reference)
- **Two operating models:** Netflix "context not control" (context over approval gates, decisions at the edge; needs high talent density) and "foundation governance" (a foundation/non-profit holding a mission or protocol alongside an operating company; ties to the legal-entity layer and the crypto sector overlay).
- **"What to adopt, what to leave" table** in `operating-models.md`: per model, the mechanism to borrow and the part to leave behind, so recommendations cite the fit rather than cargo-culting an org chart.
- **Cross-function integration patterns** in `team-ops.md`: central-squad-plus-embedded, lead-plus-allocation, and service-oriented, the three concrete shapes for how a discipline serves delivery, each mapped to an interaction mode, with the fractional-allocation trap called out.
- **Key patterns (positive) list** and the **entrepreneur-and-professor healthy-tension archetype** in `anti-patterns.md`: the delivery owner (speed) and the discipline lead (craft) are meant to negotiate through dual reporting and the RACI, not for one to overrule the other.
- **Discipline-lead scalability table** (small/medium/large) in `org-design.md`, complementing the span-of-control split trigger.

### Fixed
- `.gitignore` now ignores `.exec-os-config.local.yml` (was still `.knowledge-ops-config.local.yml` after the Exec-OS rename, so the local-override pattern would not have applied).

### Changed (example refresh)
- Regenerated `examples/helvetia-robotics-sim/` to Exec-OS naming (investor-ops / workspace-ops / `.exec-os-config`), added the sector-overlay demonstration (hardware + ai, applied additively over the base), and refreshed the HTML onboarding pack. The deterministic `build_sim.py` verification passes 14/14.

## [0.5.1] - 2026-07-15

### Fixed
- **Metrics reference standardized:** all references to the Founder-OS metrics skill now use its real name `metrics-dashboard` (was inconsistently `metrics-aggregation-view` in 4 places across investor-ops references).

### Changed (board boundary)
- **`investor-ops` Family 3 mode renamed `Board & Investor Reporting` -> `Board & Investor Delivery`.** The board pack and investor letter are now authored and assembled by Founder-OS `narrative-assets-ops`; `investor-ops` only delivers them (files in the data room, audience-gates, logs distribution, manages the recurring cadence). Removes the overlap with Founder-OS on board-pack assembly.

### Roadmap
- Added `finance-ops` (operational finance beyond fundraising: bookkeeping, invoicing, real burn/runway, budget vs actual), `sales-ops`, and `customer-success-ops` to the pipeline.

## [0.5.0] - 2026-07-15

### Renamed (repo and skill)
- **Repo/product renamed `Knowledge-Ops` to `Exec-OS`** (the operator/COO operations layer above companies, parallel to Founder-OS). Plugin name `knowledge-ops` to `exec-os`; config file `.knowledge-ops-config.yml` to `.exec-os-config.yml`; all references, manifests, README, and SETUP updated. Plugin version 0.4.0 to 0.5.0.
- **Skill `knowledge-custodian` renamed to `workspace-ops`** (clearer, and `-ops`-consistent with the other skills). Directory, skill name, `.skill` package, config key `knowledge_custodian` to `workspace_ops`, and all cross-references updated.
- Manual follow-up for the founder: rename the repo folder on disk and the GitHub repo to match (`Exec-OS`), and update the git remote. All in-repo identity is already `Exec-OS`.
- Note: `examples/helvetia-robotics-sim/` left untouched (historical snapshot; still uses old names), to be regenerated on next example refresh.

## [0.4.0] - 2026-07-15

### Changed (merge into investor-ops)
- **Merged `dataroom-ops` + `diligence-ops` into a single skill, `investor-ops`**, the investor & capital engine. One skill, three mode families: **Data Room** (Bootstrap, Sync, Audit), **Investor Sourcing & Outreach** (new), **Diligence & Delivery** (Fundraise Prep, DD Support, Board & Investor Reporting, Audit Prep). Rationale: for a single founder the library/delivery-counter split was over-granular, and investor outreach had no home. Fewer skills (4 to 3), one place for the whole raise-and-be-examined lifecycle. All reference files preserved.

### Added (investor sourcing & outreach, Family 2)
- New reference `investor-sourcing-and-outreach.md` and config block `outreach:` (sources, pipeline_stages, fit_weights, crm_location, update_cadence, daily_send_cap). Modes: **Investor List** (build the target list from directories, funding maps, warm network), **Fit & Scoring** (weighted rubric, tiered shortlist), **Outreach & Pipeline** (cold/warm outreach pulling materials from Founder-OS `narrative-assets-ops`, a CRM through the raise stages), **Prospect Updates** (nurture). Never fabricates investor data; never re-writes pitch materials (those stay in Founder-OS); legal docs stay in `corporate-legal`.

### Changed (cross-references)
- `workspace-ops` (SKILL + references), `.exec-os-config.yml`, `README.md`, `SETUP.md`, and both plugin manifests updated to reference `investor-ops`. Founder-OS `narrative-assets-ops` handoff updated from `dataroom-ops` (future) to `investor-ops` (built). Plugin version 0.3.0 to 0.4.0.
- Note: `examples/helvetia-robotics-sim/` artifacts still use the old skill names; left as a historical snapshot, to be regenerated on next example refresh.

## [0.3.0] - 2026-06-02

### Changed
- Renamed the team-architecture skill **hr-org** to **functional-hr-ops** (directory, skill name, `.skill` package, config key `functional_hr_ops`, manifests, and all cross-references in workspace-ops).
- diligence-ops now **consumes the dataroom-ops Audit** as the single gap source of truth (against the relevant stage) instead of recomputing gaps, layering only audience and sensitivity on top. Keeps the library and the delivery counter from diverging on completeness.

### Added (sector overlays)
- dataroom-ops **sector overlays** (`references/sector-overlays.md`): additive, combinable profiles over the SICTIC/venture-CH base, selected by a per-company `company_type` (saas, hardware, crypto, fintech, ai). Each adds sector subfolders into the base folders and sector DD items. Bootstrap applies them, Audit measures against stage plus overlay, and diligence-ops inherits the overlay DD items. Config gains `company_type` per linked repo and `dataroom.default_company_type`.

### Added (visual outputs and example)
- functional-hr-ops **visual outputs** (`references/visual-outputs.md`): render the Organization Model as an org chart, team-interaction map, cross-team flows, mind map, and RACI, and assemble an onboarding/training pack in HTML (default), PDF, or PPT, generated from the model so picture and model never drift.
- A worked **example** under `examples/helvetia-robotics-sim/`: a simulated Swiss seed company with a deterministic generator (`build_sim.py`), artifacts for all four skills, an HTML onboarding pack, and a `VERIFICATION.md` (13/13 automated checks: action-plan reversibility, hash dedup, org-model schema, single-Accountable RACI, bidirectional placement consistency, canonical folders, restricted hard-block, no em dashes).

### Added
- functional-hr-ops **Org Rollout** mode (fifth mode): a phased implementation roadmap (pilot, scale, optimize) with entry criteria, checklists, owners, a communication and risk plan, and a success-metrics catalog with baselines and targets (team health, velocity, cycle time, blocking cross-team dependencies, deployment frequency, discipline-community participation).
- functional-hr-ops **anti-patterns** reference: a catalog of what not to do (project-based resourcing, functional silos, too many reporting lines, fractional resource pooling, front-loading layers, premature org-by-segment, owner-less cross-team operations), each with the counter-solution, plus the conditions under which a functional org is the right call.
- functional-hr-ops **cited structural foundations** in operating-models (Dunbar, two-pizza, span of control, Conway, Tuckman, cognitive load) and a "why each layer exists" rationale, so each design choice is justified, not asserted.
- functional-hr-ops **richer Organization Model**: roles defined by accountability, decision rights, and an explicit "not responsible for"; dual reporting (vertical delivery line and horizontal craft/discipline line); discipline types (embedded/service/specialized) with allocation rule and lead scope; unit size bands and a company scale tier; per-unit rituals; layer decision gates (no business unit for a single team; split at span of control); a RACI decision matrix with exactly one Accountable per decision; and an optional legal-entity layer for multi-entity holdings.
- functional-hr-ops cross-team operations specified as **workflows** (intake, lead-times, dependency-resolution steps, escalation ladder), not just structure.
- workspace-ops now consumes `functional_hr_ops.organization_model_path`, with the Organization Model taking precedence over the inferred map for file placement.

### Added (introduced in development as 0.2.0, shipped here)
- **hr-org** skill (the team architect): `SKILL.md` with four modes (Org Design, Team Ops and Performance, Workforce Planning, Hiring Prep) and references for the operating-model library (Team Topologies, Spotify, functional, divisional, matrix, two-pizza / single-threaded leader, lean/flat), org design across functional/product/geographic/work-mode dimensions, the `Organization-Model.md` shared artifact and bidirectional contract, team ops (interaction modes, cognitive load, frictions, levers), workforce planning and the hiring toolkit (role, JD, scorecard, interview plan, candidate prospectus), and config/handoff. Advisory: recommends and drafts, never makes personnel decisions or sets pay. Packaged as `hr-org.skill`.
- **Architect mode** in workspace-ops: reads the information topology and organizational signals (file/drive types, product/team areas, collaboration and access graph, hotspots, ownership concentration), infers the implicit functional and team structure, recommends the target information architecture, and flags operations/performance frictions (silos, cross-team duplication, ownerless areas, single-person bottlenecks).
- Bidirectional `workspace-ops <-> hr-org` contract via `Organization-Model.md`: Architect infers the de-facto org and hands it to hr-org; hr-org designs the target model and hands it back; workspace-ops reads it (`hr_org.organization_model_path`) to place files and shape information architecture, the model taking precedence over the inferred map.
- workspace-ops refinements: incremental scan cache (`_snapshots/scan-index.json`); a concrete JSON action-plan schema with example for v1.1 Execute; an Advise decisions register; optional file-organization templates (PARA, Johnny.Decimal, function-first); and a governance/IAM seam in Architect (read-only Workspace groups/OU/policy signals when a connector exists, routed to hr-org / compliance-ops / a future security-ops).
- `.exec-os-config.yml`: added the `hr_org` section (organization model path, default operating model, work modes, sites).
- Plugin and marketplace manifests updated to bundle all four skills.
- Roadmap: added security-ops / iam-ops (identity and access governance); hr-org graduated from roadmap to built.

### Changed
- workspace-ops Architect, Standardize, and Onboarding now consume `Organization-Model.md` when present, mirroring the target org in the information architecture.

## [0.1.0] - 2026-06-01

### Added
- Repository scaffolding: README, LICENSE (MIT), `.gitignore`, CHANGELOG, CONTRIBUTING, SETUP.
- `.exec-os-config.yml` template: the single source of truth every skill reads first (platforms, linked Founder-OS repos, dataroom canonical structure, diligence stage profiles and sensitivity tiers, workspace-ops sandbox safety).
- Plugin packaging: `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` bundling the skills as one plugin.
- **dataroom-ops** skill (the library): `SKILL.md` with three modes (Bootstrap, Sync, Audit) and references for the canonical structure, sync protocol, audit protocol, and config/handoff. Packaged as `dataroom-ops.skill`.
- **diligence-ops** skill (the delivery counter): `SKILL.md` with four modes (Fundraise Data Room Prep, Due Diligence Support, Board and Investor Reporting, Audit Prep) and references for built-in Swiss stage checklists, packaging and access control, Q&A and evidence, reporting, and config/handoff. Packaged as `diligence-ops.skill`.
- **workspace-ops** skill (the substrate): `SKILL.md` with v1.0 modes (Scan, Advise, Standardize, Onboarding; Execute deferred to v1.1) across local filesystem, Google Drive, Google Workspace, and Notion, with the safety model, scan/providers and hybrid dedup, advise protocol, the file-organization standard and onboarding, and config/handoff. Advice-only and never-delete. Packaged as `workspace-ops.skill`.

### Design decisions
- Decomposition by job/trigger/audience: dataroom-ops (library, internal), diligence-ops (delivery counter, external), workspace-ops (substrate, internal).
- Exec-OS consumes Founder-OS outputs and never duplicates its strategy or metrics work.
- Diligence calibrated on Swiss venture standards (SICTIC seed, Startup Board Academy governance) and M&A-grade acquisition lists (Elysium Lab).
- workspace-ops v1.0 is advice-only; Execute mode (safe batch moves) deferred to v1.1 under mandatory safeguards (never delete, archive + snapshot + undo log + confirmation).

[0.3.0]: https://github.com/Mr-Hodler/Exec-OS/releases/tag/v0.3.0
[0.2.0]: https://github.com/Mr-Hodler/Exec-OS/releases/tag/v0.2.0
[0.1.0]: https://github.com/Mr-Hodler/Exec-OS/releases/tag/v0.1.0
