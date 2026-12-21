# Clause checklist: AI in a commercial contract

**Read this before** drafting or reviewing a commercial contract that involves AI: our product or service using a model, or an AI service or tool we buy, online terms included. It adds to `checklist-commercial.md` and `checklist-dpa.md`. Fix the direction first: **we sell** (§1), **we buy** (§2), or both, with a model provider behind our product: then what §1 promises must fit what §2 obtained.

**Every regulatory statement is a question**, read at run time at the official source (`standards/legal-sources.md`) and cited with article and date, or `not verified`.

## 1. We sell a product or service that uses AI

| Clause | Must settle | Watch |
|---|---|---|
| **Use of customer data** | what inputs, outputs and usage data are used for; training on them only by the customer's explicit, recorded choice | "to improve our services"; a promise our provider's terms do not let us keep |
| **Inputs and outputs** | who owns each; the licence each side has | a warranty that outputs are protected or unique (`ip-legal/references/ai-layer.md`) |
| **Accuracy** | no guarantee of correctness; human review where it matters; what the output must not be used for | a service level that silently covers output quality |
| **Transparency** | what the law asks to be told to users and people affected, and which side does it | nobody named |
| **Model providers** | the providers behind the service, as sub-processors; notice of a change | a list not true today |
| **Confidentiality** | what is entered is confidential; who may see it, here and at the provider | human review at the provider that our clause forbids |
| **Retention and deletion** | how long inputs, outputs and logs are kept; deletion on request and at the end | logs that outlive the promise |
| **Security** | the measures, true today (`security-audit-ops`) | one customer's data reaching another's output |
| **Incidents** | notice of an incident or a serious malfunction; what the rules require reported | only a personal data breach covered |
| **Regulatory roles** | who is provider and who deployer under the applicable AI rules; who gives the other what it needs | a customer that rebrands or modifies the system |
| **IP indemnity on outputs** | whether we cover third-party claims over outputs; conditions and limits | wider than the one our provider gives us |
| **Liability** | whether AI output and the indemnity sit inside the cap | cover not checked (`Insurance`, `corporate-register.xlsx`) |
| **Suspension** | forbidden uses; suspension for misuse, notice, return to service | our provider's limits not passed down |

## 2. We buy AI: a supplier contract or a tool's terms

| Clause | Must settle | Watch |
|---|---|---|
| **Training** | none on our data, or only by our recorded choice | training unless switched off; weaker terms on the plan staff really use |
| **Confidentiality** | inputs are confidential; who at the supplier can see them, and why | human review with no way out |
| **Location** | where data is processed and kept | a promise for storage only |
| **Sub-processors** | the list, notice of a change, the right to object | the model behind the tool unnamed |
| **Outputs** | ours, and free to use commercially | a ban that touches our product: a `Terms` row, told to `ip-legal` |
| **IP indemnity** | claims that the model or its outputs infringe | on a higher plan only; lost when a safeguard is off |
| **Model changes** | notice before a model changes or is retired; time to test | "we may modify the service at any time" |
| **Availability and support** | service levels, usage limits, support | none on the plan bought |
| **Exit** | export of our data and of what we built on the service; deletion at the end, confirmed | a tuned model we cannot take with us |
| **Security evidence** | the report named with its edition, and read | a logo instead of a report |
| **Audit or reports** | what we may ask for, how often | nothing beyond a public page |
| **Acceptable use** | the tool's limits that bind us, passed into our AI policy (`checklist-people-tools.md` §1) and our customer terms | a limit our product breaks by design |

**Terms accepted by a click are a contract**: the version read is saved with its date as the `Contracts` row; a new version is a new review.

## 3. Where it goes

- Each AI term is a `Terms` row: `posture` (training, location, providers, retention) or `obligation` (a notice, a duty to tell).
- Personal data in the flow: `checklist-dpa.md` §3 too.
- Founder-OS `product-legal` owns the public AI disclosures and the product's terms; `compliance-ops` the obligations register, with our role under the AI rules, and the processor agreement checklist. This file is the contract side.

## Checks for this file

- [ ] Direction fixed; where both, §1 checked against §2.
- [ ] Every row present, absent or unusual.
- [ ] Each regulatory point cited, or `not verified`.
- [ ] AI terms in `Terms`; clicked terms saved with version and date.
