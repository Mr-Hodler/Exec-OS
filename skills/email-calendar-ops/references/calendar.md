# The week ahead

**Read this before** Part 2 of a run, in Week mode, and before any calendar write in Answer mode.

The calendar is read every run and written only on a yes. The horizon is the profile's `calendar.horizon_days` (default 7). Every item below that needs the person joins the briefing's single numbering, in the section 📅.

## 1. What is read

Every calendar the profile lists under `calendars`, with its role (`work`, `private`, `shared`, `holidays`, `feed`). A read-only feed (a rental calendar, a team calendar, a holiday list) is read for conflicts and never proposed as a target. A calendar the connection cannot see is named in the opening.

## 2. Conflicts

| Kind | Rule |
|---|---|
| Overlap | two events of the person at the same time, across all calendars; an all-day event that blocks (travel, leave, a rental check-in the person handles) counts |
| No travel time | consecutive events in different places with less time between them than the profile's `buffer_minutes` plus the travel the places imply; an online meeting needs no travel |
| Outside hours | an event outside the profile's `working_hours` on a work calendar, or on a day the profile marks as off |
| Duplicate | the same event in two calendars (an invitation accepted on two accounts, a booking added by hand and by the provider): flagged, never deleted without a yes |
| Time zone | an event in another time zone is shown in both, the profile's `timezone` first |

Each conflict is one line: `n. quando · cosa si scontra · proposta`. The proposal is the person's to take.

## 3. Invitations without an answer

Invitations in the horizon still unanswered, each with a proposed answer from the calendar (free, conflict, outside hours) and from the mail (a thread that already says yes or no). The answer is given only on the person's word: `accetta 8`, `rifiuta 9`, `forse 10`. An invitation from an unknown sender is shown with its sender's domain and never answered by default.

## 4. Mail that belongs in the calendar

From the mail read in this run: a confirmed registration, a booking (flight, train, hotel, rental), an appointment, a deadline with a date, a callback promised by the person or to the person. If the calendar has no matching event (same date and a matching title or place), propose one: `n. evento proposto · data e ora · calendario · da quale email`. Times are read from the email in its own time zone. Flights and trains carry the departure place; a booking with check-in and check-out becomes one all-day span. **Created only on `metti in agenda n`.** A legal date found in the mail (a filing, a renewal, a notice period, a board or shareholders meeting) is also named for the `Calendar` of `corporate-legal`, which owns it: this skill proposes the person's calendar event and never writes that register.

## 5. Meetings to prepare

External meetings in the horizon (an attendee outside the person's own domains). For each: who, their company, the last thread with them and its date, what is open in it (a question, a document, a promise), the documents attached to the invitation. One line each; the person asks for more with `prepara n`. Where a lead pipeline is connected, the lead's `Next action` is shown beside it (Founder-OS `gtm-bd` owns it); for a partner or an investor, the open points are those of `partnership-ops` or `investor-relations-ops`. A recorded call with the same person is linked by its call identifier when Founder-OS `call-intake-ops` has one.

## 6. The week at a glance

When the profile's `calendar.week_overview` is on: one line per day of the horizon, only external meetings, travel and deadlines, no internal routine. Off by default when the briefing already has more than ten items.

## 7. Writing on a yes

Each write shows **the calendar, the time with its time zone, the title, the attendees, the visibility** and waits for that yes (`standards/safe-operation.md` R2). Then:

- Created in the calendar the profile assigns to the kind (work, private); a private event from a private account is private.
- No attendees unless the person names them: an attendee receives an invitation, which is a message sent.
- A move or a delete of an event with other attendees notifies them: say so in the confirmation.
- One yes covers one event. "Metti in agenda tutto" covers only the items listed in that briefing, shown again as one list before writing.
- Never in an unattended run.

## Checks for this file

- [ ] Every calendar in the profile read, or named as unreachable; feeds never proposed as targets.
- [ ] Every conflict, open invitation and missing event numbered with a proposal; none acted on without the person's word.
- [ ] Every write shown with calendar, time zone, attendees and visibility before the yes; none in an unattended run.
