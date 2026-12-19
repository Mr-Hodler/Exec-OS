# The compliance register workbook

**Read this before** reading or citing `compliance-register.xlsx`: its tabs, its columns, its opening tab. Building and updating it: `register-build-and-update.md`.

One file per company or group, in `06-legal/compliance/` or the folder the user names. Tier **internal**. House look (`standards/print-and-build.md`). There is never a second register: an existing list of obligations, requests or risks is loaded into this one.

## 1. Tabs and columns

Eight tabs: `Compliance at a glance` (§2), then six lists and `Notes`. Each list is one table, header in row 1, frozen and filtered. What a column means is in the reference of the mode that fills it.

| Tab | Columns |
|---|---|
| `Obligations` | `Obligation`, `Area`, `Entity`, `Rule`, `Read on`, `Requires`, `Owner`, `Status`, `Evidence`, `Last check`, `Next check`, `Timing`, `Framework`, `Note` |
| `Evidence` | `Evidence`, `Obligation`, `Proves`, `Where`, `Owner`, `Dated`, `Valid until`, `State`, `Note` |
| `Requests` | `Request`, `Type`, `From`, `Received`, `Identity`, `Rule`, `Due`, `Extended to`, `Owner`, `Status`, `Answered on`, `Days left`, `Timing`, `Note` |
| `Incidents` | `Incident`, `Type`, `Aware on`, `What happened`, `Data affected`, `Risk to people`, `Rule`, `Authority`, `Authority due`, `Authority told`, `People`, `People told`, `Others to tell`, `Counsel told`, `Status`, `Timing`, `Next` |
| `Risks` | `Risk`, `Source`, `Linked to`, `Severity`, `Likelihood`, `Score`, `Level`, `Owner`, `Mitigation`, `Trigger`, `Must know`, `Deadline`, `Counsel told`, `Status`, `Next review`, `Timing`, `Note` |
| `Sources watch` | `Rule`, `Jurisdiction`, `Source`, `Article`, `Status as of`, `Read on`, `Next check`, `Change`, `What changed`, `Effective`, `Touches`, `Who looks`, `Found on`, `Handled on`, `Timing` |
| `Notes` | `Group`, `Item`, `Value`, `Meaning`: the parameters, the scale, the words, the tabs, the company facts |

- **Computed, never typed:** `Timing`, `State`, `Days left`, `Score`, `Level`, `Must know`, the `Evidence` count on `Obligations`, and the numbering columns at the right end (`Due no.`, `Open no.`) that feed the opening tab.
- **Words, not symbols.** Each status column takes only the words of its list; the lists and their meaning are on `Notes`. `Timing` reads `late`, `due`, `ok`, `no date` or `decide`; `State` reads `current`, `expiring`, `expired` or `missing`.
- **Chips** by conditional format on the word, in the three house tones. Nothing else is coloured.
- `Requests` holds every request that needs an answer by a date: a person's data request, a questionnaire, a request for our NDA, a preservation notice to acknowledge, an authority's request.
- `Notes` parameters: `As of` (today, by formula), `Last run`, `Lead days`, the score where `Medium`, `High` and `Critical` start, who must know at each level. They are house defaults until the user or the profile replaces them.

## 2. The opening tab, `Compliance at a glance`

One landscape page, two columns of blocks, every value a formula on the other tabs. No typed number.

| Block | Shows |
|---|---|
| State, two lines | the company and the date; obligations, not met, checks late, requests open, risks High or Critical. Then: law changes found since the last run, changes still to handle, company facts not answered |
| `Needs you` | the ten counts listed in `SKILL.md`, each with the tab to open, red when above zero |
| `Obligations by area` | the nine areas by `met`, `partly`, `not met`, `not assessed`, and open; a total row |
| Chart | stacked bars per area: met in grey, open in the dark accent. Title: "Obligations met and open, by area" |
| `Requests open` | the first six: request, type, due, days left, timing |
| `Checks late or due` | the first six obligations: owner, next check, status, timing |
| `Law changes to handle` | the first six: what changed, rule, from when, who looks |
| `Severity by likelihood` | the five by five grid, the count of open risks in each cell, each cell coloured by the level its score falls in |
| `Risks by level` | `Low`, `Medium`, `High`, `Critical`: the score it starts at, open risks, who must know |

An empty list says `None open`, `None due` or `None to handle`.

## Checks for this file

- [ ] One register, eight tabs in the order of §1, opening on `Compliance at a glance`.
- [ ] No typed number on the opening tab; computed columns never typed.
- [ ] Every status a word from its list.
