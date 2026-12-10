# Threat presets: the checklists a threat model is held against

Read when a prototype compares ways of building something a person must keep safe, before writing `threats` (keys in `references/data-schema.md`). A preset is a checklist: every row is a threat of the table or is omitted with its reason, and the engine refuses a table that skips one.

## How a threat model is written

- **Rows are threats, columns are variants.** Each cell is a verdict from a closed list: `holds`, `partial` (shown as "holds in part"), `fails`, `not applicable`. Each carries its `reason` in one sentence and, where the defence holds in full or in part, `stops`: where it stops. The page shows the verdicts in the table and the reason and where it stops when the row or the cell is clicked.
- **A threat is written as what happens, in the viewer's words**: "The phone is taken while unlocked", not "device compromise".
- **Every variant loses at least one row** (`fails` or `partial`), in every state of the assumption switch. A column with no weakness means a threat is missing, and the engine refuses it.
- **Verdicts are judged as built today** unless the page carries an assumption switch: then the second state ("finished") changes the verdicts the data lists, the open items say what is missing, and the stamps stay what they are.
- **A row of the preset that does not apply to any variant** is omitted with its reason (`threats.omitted`), never dropped.
- **"Not applicable"** is a verdict about one variant (there is no helper, so a helper cannot be fooled), never a way to avoid a row.
- A sentence that compares threats across variants is a claim with its assertion (`claims`, metric `threats`).

## Preset `consumer custody`: custody of money or keys by a consumer

For any product where a person, a family or a small business holds money, or the keys that move it, without an institution that can undo a mistake: a savings or payment app, a key manager, a vault for codes, a device that signs. The fourteen rows, by id:

| Id | The threat, in plain words | What it tests |
|---|---|---|
| `theft-unlocked` | The device is taken while it is unlocked | whether one object in a thief's hand is enough |
| `loss-no-backup` | The device is lost and there is no backup | whether a single loss is final |
| `loss-cloud-locked` | The device is lost and the cloud account that holds the backup is locked | whether recovery depends on an account the person may lose |
| `phishing-fake-app` | A phishing message or a fake app asks for approval | whether the person can see what they approve |
| `malware-update` | Malware, or a malicious update of the app, reaches the device | whether the device alone can move the money |
| `provider-breach-order` | A provider is breached, or ordered by a court or an authority to hand over what it holds | what a provider holds, and what that is enough for |
| `cloud-takeover` | Someone takes over the person's cloud account | whether the cloud account is a key |
| `provider-fooled` | A provider releases a factor to someone who fooled it | how a provider checks who asks |
| `vendor-gone` | The company behind the product disappears | whether the person can still reach the money |
| `hardware-loss` | A piece of hardware (a card, a signing device) is lost or breaks | whether the hardware is a single point of failure |
| `home-disaster` | Fire, flood or burglary at home | whether everything kept at home goes at once |
| `two-losses` | Two of the things that open it are lost at once | what the design survives beyond the first loss |
| `coercion` | Someone forces the holder to pay or to open it | whether anything slows or limits a forced payment |
| `inheritance` | The holder dies or can no longer act | whether the people entitled to it can reach it, and how |

## Adding a preset

A preset is a list of ids in the engine (`THREAT_PRESETS` in `scripts/build_demo.py`) and its table here, written for a kind of product, never for one product. It is added when a second product of the same kind needs it, with the owner of the skill.
