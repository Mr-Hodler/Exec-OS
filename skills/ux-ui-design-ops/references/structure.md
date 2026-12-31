# Structure: areas, names, navigation

**Read this before** the Structure mode: menus, navigation, where a thing lives, a first run, a first page that does not say what the tool is for.

## 1. What comes out

One file, `structure.md` in the deliverables folder, updated in place:

1. **The map of areas by role**: one row per area, one column per role (`enters`, `read only`, `not shown`), with the landing page of each role marked.
2. **The names**: one name per thing, with the names it replaces. This table is the project's glossary (`interface-copy.md` §2).
3. **The navigation rules** of section 3, as the project applies them.
4. **What moved**, from where to where, so that no function is lost on the way (`redesign.md` §2).

## 2. How the map is built

1. **From the tasks, not from the tables.** List the main task of each role (project file) and the objects it touches. An area exists because a role has work there.
2. **The person's levels.** Group the way the person divides the matter. A choice that lists every record of a table is replaced by the few levels the person reasons with; the detail comes after. Check: the first choice fits in one glance.
3. **The real routes.** Read them through `route_map` in the kit config (`app-quality-ops/references/coverage-and-states.md`): the map places every real route, or says why it is left out.
4. **Per role.** One menu for every role explains nothing: each role sees its own areas, in the order of its work.

## 3. Rules, each with its check

| Rule | Check |
|---|---|
| **The first page says what the tool is for, what to do now, and the few numbers that count** | a person who never saw it says within ten seconds what they would do first |
| **A work home answers "what do I do today?"** A getting-started list shrinks as it is completed, and leaves when done | with the setup complete, the first screen shows today's work |
| **A first run can be skipped**, and what it taught is found again later | skip it: the task is done; the help is found later |
| **A hint shows once.** Dismissed, it stays away; it never covers the control it explains | dismiss, reload, return the next day |
| **Data is asked with its reason, when it is needed** | each question of the first run: why now? |
| **The landing page depends on the role** | each role signs in and lands on its own start |
| **One thing, one name, one place.** Two entries never lead to the same address; a name is the same in the menu, the title and the path shown | every entry opened, address and title compared |
| **A function is visible where the need arises**, with its steps, not only in a menu | a person finds it without help while doing the task that needs it |
| **A ready-made choice says in one line how it differs from the standard one** | the person chooses without opening it |
| **System pages are screens of the product**: not found, no longer available, no permission, maintenance, expired link. Same header, same language, a way on | each one opened on purpose, with the route coverage of `app-quality-ops` |
| **Help sits in the same place on every page** (WCAG 2.2, criterion 3.2.6) | compared across the areas |
| **The current place is always shown**, and going back keeps position and filters (`address-and-locale.md` §1) | three levels in, then back |
| **Every entry fits at every width**, with the longest name in every language | `accessibility-and-speed.md` §3 |
| **Depth has a reason.** Daily work is one step away | steps counted to the main task of each role |

## 4. Phone

The phone has its own navigation, designed together with the desktop one, never derived by shrinking it: which areas sit in the bar, which in the menu, where the main action of each area is. The main task of each role is reachable from the first screen.

## 5. When the structure changes

- A moved or renamed area changes every copy in one piece of work: menu, titles, links in messages, help texts, every language, and the tests that look for the old name (`divergences.md` §4).
- An old address keeps working or redirects: arriving from an outside link is a question of every flow (`flow-file.md` §2).
- Removing an area or a function is the owner's decision (`decisions-and-owner.md` §2).
- The measure of a change of structure: steps to the main task of each role, before and after.

## Checks for this file

- [ ] The map built from the tasks of each role, with every real route placed or explained.
- [ ] One name per thing; no two entries to one address; the names table updated.
- [ ] First page and work home pass their checks; each role lands on its own start; first run skippable, hints once, data asked with its reason.
- [ ] System pages listed and opened; help in the same place.
- [ ] Phone navigation designed, not derived; every entry fits at every width.
- [ ] What moved is listed; old addresses redirect; steps counted before and after.
