# Platforms in scope, and the limits of the method

**Read this before** starting work on a site, a landing page, a native application or anything that is not a web application, and before writing a line that claims more than the method can prove. Who owns what among the skills: `boundaries.md`.

## 1. What is in scope, and how far

| Surface | This skill does | It does not |
|---|---|---|
| **Web applications and work tools**, on a desktop and in a phone browser | everything: flows, structure, screens, redesign, review, fix loop, the software part of the design system | |
| **Sites and landing pages** | the words and the check of use once the page is built: the first screen, the message, the proof, the action, navigation, forms, speed, phone, accessibility (`site-check.md`). Fixes to those, in Fix loop, inside the tokens | compose the page, choose its colours and images, or restyle it: Founder-OS `brand-system` |
| **Native iOS and Android applications** | everything it does for a web application, in the platform's idiom, by the platform's own figures (`native-apps.md`, `native-practice.md`) | measure: no script of `app-quality-ops` opens a native screen |
| **Email, notifications, a page embedded elsewhere** | the step of the flow they are: what they say, where their link returns (`flows.md` §5) | their look: Founder-OS `brand-system` |
| **Social formats, slides, printed and brand documents** | nothing: the request goes to Founder-OS `brand-system`, or to the deck skills (`boundaries.md` §2) | |
| **Documents the product itself makes**: a printed page, a PDF | the rules of `design-system-rules.md` §4 | |

A request that spans two rows is split: the part of this skill is done, the rest is sent on with one line of why.

## 2. Where a rule comes from

Each rule of this skill is one of four kinds, and says which:

| Kind | How it is written | It yields to |
|---|---|---|
| **A standard**: WCAG 2.2 AA, the Core Web Vitals | with its link and the date read (`accessibility-and-speed.md`) | nothing |
| **A platform's official rule** | with its page and the date read (`native-apps.md` §2) | the standard; the project's decided system, through a proposal |
| **A rule of practice**, taken from public skills or from field work | marked as one | the project's design system and decisions |
| **A default of this skill**: a number, a curve, a case | "a default, where the project has no token or decision" | the project's design system and decisions, always (`system-proposals.md`) |

A number with no source is a default, and is said to be one. A figure not read at its page is read at run time, or not stated.

## 3. Limits of the method

Say them when they matter to the answer:

- The rules come from field work on web products with a design system. **The path with no design system is the least proven**: one direction, one screen, the owner's approval (`direction-and-passes.md` §3).
- **The rules for sites, for native applications and for right-to-left languages come from reading, not from field work with this skill.** The official figures were read on one day; the pages change.
- **Nothing native is measured by script**, and a model that does not read a script cannot judge its text (`native-apps.md` §4, `right-to-left.md` §6).
- The defects behind the rules were found by agents and an owner, not by outside users.
- No usage data stands behind the rules on flows. Where the product has figures on completion or abandonment, they outrank a rule here.
- A model looking at screens is not people (`fix-loop.md` §7).
- A measured check sees part of a rule. Each craft file says what its check cannot see: green is not proof.

## 4. Rules refused, so they are not added later

Read in public interface skills and left out on purpose: fixed colours and effects for a page that sells; a different colour for each bar; smooth scrolling as a serious defect; a spacing between targets, or a target size, given under a source that does not say it; token names drawn from the product's world; one author's curves as the only valid ones; loops made to draw attention; a "simplify" that removes functions; a list of banned typefaces; another contrast model in place of WCAG; a zoom limit to stop a phone zooming into a field.

## Checks for this file

- [ ] The surface named, and the work kept to this skill's column for it.
- [ ] A site's look, a social format or a brand document sent to `brand-system`, with one line of why.
- [ ] Each rule used said as a standard, a platform's rule, a rule of practice or a default.
- [ ] No figure stated without its page and date, or read at run time.
- [ ] The limits of section 3 said where they bear on the answer; no rule of section 4 brought back.
