#!/usr/bin/env python3
"""Is each flow file ready to become screens?

    python3 check_flows.py docs/design/flows                 # every .md in the folder
    python3 check_flows.py flows/save-item.md flows/assign.md
    python3 check_flows.py flows --lang it                   # labels in Italian (detected when left out)
    python3 check_flows.py flows --labels labels.json        # another language, or more questions
    python3 check_flows.py --print-labels                    # the built-in labels, to copy and edit
    python3 check_flows.py --selftest

A flow file is Markdown (references/flows.md, section 3): a header of "- Key: value" lines before
the first "##" heading, then the sections Diagram, Steps, Questions, Measure, Other channels.
The check fails when:
  the header lacks the role, the task, the entry or the success
  there is no step table, or a step has an empty "If it goes wrong" or "Way back"
  a mandatory question is missing from the Questions table, or its answer is empty
    (the last one added: "Dangerous action", how a delete, an overwrite or a send for good
    is confirmed and undone, references/dangerous-actions.md)
  the Diagram, the Measure (it must carry a number) or the Other channels section is missing or empty
"not applicable" followed by a reason is an answer. An empty cell, a dash, a question mark, "tbd",
"todo" and a bare "not applicable" or "n/a" are not.

It reads files and prints. Standard library only, no network. Exit code 1 when any line is FAIL.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import unicodedata

LABELS = {
    "en": {
        "header": {"role": "Role", "task": "Task", "entry": "Entry", "success": "Success"},
        "wrong": "If it goes wrong",
        "back": "Way back",
        "question": "Question",
        "sections": {"diagram": "Diagram", "measure": "Measure", "channels": "Other channels"},
        "not_applicable": ["not applicable"],
        "questions": [
            "Needed first",
            "Not signed in",
            "Data missing",
            "Permission denied",
            "Session or link expired",
            "Outside service fails",
            "Network drops",
            "Sent twice",
            "Goes back",
            "Leaves and resumes tomorrow",
            "Arrives from an outside link midway",
            "Changes language or device",
            "Someone else changed the same item",
            "Dangerous action",
            "Next step",
        ],
    },
    "it": {
        "header": {"role": "Ruolo", "task": "Compito", "entry": "Ingresso", "success": "Riuscita"},
        "wrong": "Se va male",
        "back": "Ritorno",
        "question": "Domanda",
        "sections": {"diagram": "Diagramma", "measure": "Misura", "channels": "Altri canali"},
        "not_applicable": ["non si applica"],
        "questions": [
            "Cosa serve prima",
            "Senza accesso",
            "Dati mancanti",
            "Permesso negato",
            "Sessione o link scaduto",
            "Un servizio esterno fallisce",
            "La rete cade",
            "Doppio invio",
            "Torna indietro",
            "Chiude e riprende domani",
            "Arriva da un link esterno a metà",
            "Cambia lingua o dispositivo",
            "Un altro ha modificato lo stesso elemento",
            "Azione pericolosa",
            "Il passo dopo",
        ],
    },
}

EMPTY = {"", "tbd", "todo", "to do", "da fare", "n a", "na", "nd", "x"}
SKIP_FILES = {"readme.md", "index.md"}


def norm(text):
    """Lower case, no accents, no punctuation, single spaces: so a label matches however it is typed."""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def cells(line):
    parts = re.split(r"(?<!\\)\|", line.strip())
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [p.strip() for p in parts]


def tables(text):
    """Every Markdown table as (header cells, rows)."""
    out, block = [], []
    for line in text.split("\n") + [""]:
        if line.strip().startswith("|"):
            block.append(line)
            continue
        if len(block) >= 2:
            rows = [cells(l) for l in block]
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]
            if rows:
                out.append((rows[0], rows[1:]))
        block = []
    return out


def header_of(text):
    """The "- Key: value" lines before the first "##" heading."""
    out = {}
    for line in text.split("\n"):
        if line.startswith("## "):
            break
        m = re.match(r"^\s*[-*]?\s*\**([^:*|#]+?)\**\s*:\s*(.*)$", line)
        if m:
            out[norm(m.group(1))] = m.group(2).strip().strip("*").strip()
    return out


def sections_of(text):
    out, name, buf = {}, None, []
    for line in text.split("\n"):
        if line.startswith("## "):
            if name is not None:
                out[name] = "\n".join(buf).strip()
            name, buf = norm(line[3:]), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        out[name] = "\n".join(buf).strip()
    return out


def answered(cell, na_words):
    """(is it an answer, why not, is it a "not applicable")."""
    n = norm(cell)
    if n in EMPTY:
        return False, "is empty", False
    for na in na_words:
        if n.startswith(norm(na)):
            rest = n[len(norm(na)):].strip()
            if len(rest) < 3:
                return False, 'says "not applicable" with no reason', True
            return True, "", True
    return True, "", False


def detect(text, labels):
    """The label set whose header keys and section names the file uses most."""
    head, secs = header_of(text), sections_of(text)
    best, score = None, -1
    for lang, lab in labels.items():
        s = sum(norm(v) in head for v in lab["header"].values()) + sum(norm(v) in secs for v in lab["sections"].values())
        if s > score:
            best, score = lang, s
    return best


def check_text(text, lab):
    """The problems of one flow file, and the counts for its ok line."""
    bad = []
    head, secs = header_of(text), sections_of(text)

    found = 0
    for key, label in lab["header"].items():
        ok, why, _ = answered(head.get(norm(label), ""), lab["not_applicable"])
        if norm(label) not in head:
            bad.append(f'the header has no "{label}"')
        elif not ok:
            bad.append(f'the header line "{label}" {why}')
        else:
            found += 1

    wrong, back = norm(lab["wrong"]), norm(lab["back"])
    steps = None
    for hdr, rows in tables(text):
        names = [norm(h) for h in hdr]
        if wrong in names and back in names:
            steps = (names.index(wrong), names.index(back), rows)
            break
    n_steps = 0
    if steps is None:
        bad.append(f'no step table with the columns "{lab["wrong"]}" and "{lab["back"]}"')
    else:
        wi, bi, rows = steps
        n_steps = len(rows)
        if not rows:
            bad.append("the step table has no step")
        for i, row in enumerate(rows, 1):
            row = row + [""] * (max(wi, bi) + 1 - len(row))
            for idx, label in ((wi, lab["wrong"]), (bi, lab["back"])):
                ok, why, _ = answered(row[idx], lab["not_applicable"])
                if not ok:
                    bad.append(f'step {i}: "{label}" {why}')

    answers = {}
    for hdr, rows in tables(text):
        if hdr and norm(hdr[0]) == norm(lab["question"]):
            for row in rows:
                if row:
                    answers[norm(row[0])] = row[1] if len(row) > 1 else ""
    n_answered = n_na = 0
    for q in lab["questions"]:
        key = next((k for k in answers if k == norm(q) or k.startswith(norm(q) + " ")), None)
        if key is None:
            bad.append(f'question "{q}" is not in the Questions table')
            continue
        ok, why, na = answered(answers[key], lab["not_applicable"])
        if not ok:
            bad.append(f'question "{q}": the answer {why}')
        else:
            n_answered += 1
            n_na += na

    for key, label in lab["sections"].items():
        body = secs.get(norm(label))
        if body is None:
            bad.append(f'no section "{label}"')
        elif not answered(body, lab["not_applicable"])[0]:
            bad.append(f'the section "{label}" {answered(body, lab["not_applicable"])[1]}')
        elif key == "measure" and not re.search(r"\d", body):
            bad.append(f'the section "{label}" carries no number: steps, fields and decisions before the result')

    counts = (f"header {found} of {len(lab['header'])} · steps {n_steps} · "
              f"questions {n_answered} of {len(lab['questions'])} (not applicable {n_na})")
    return bad, counts


def flow_files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in sorted(os.walk(p)):
                out += [os.path.join(root, n) for n in sorted(names)
                        if n.lower().endswith(".md") and n.lower() not in SKIP_FILES and not n.startswith("_")]
        else:
            out.append(p)
    return out


def run(paths, labels, lang=None, out=print):
    files = flow_files(paths)
    if not files:
        out("FAIL not checked: no flow file found")
        return False
    ready = findings = 0
    for f in files:
        try:
            text = open(f, encoding="utf-8").read()
        except OSError as e:
            out(f"FAIL {f}: cannot be read ({e.strerror})")
            findings += 1
            continue
        lab = labels[lang or detect(text, labels)]
        bad, counts = check_text(text, lab)
        for b in bad:
            out(f"FAIL {f}: {b}")
        findings += len(bad)
        if not bad:
            ready += 1
            out(f"ok   {f}: {counts}")
    out(f"check flows: files {len(files)} · ready to become screens {ready} · findings {findings}")
    return findings == 0


GOOD = """# Flow: save an item for later

- Role: visitor
- Task: keep an item to come back to it, from a list or from the item page
- Entry: the list, the item page, a link in a message
- Success: the item is in the saved list and the control shows it as saved
- Use case: none

## Diagram

```mermaid
flowchart TD
  A[Item page] -->|Save for later| B{Signed in?}
  B -->|yes| C[Saved, confirmed in place]
  B -->|no| D[Sign in] --> C
```

## Steps

| Step | Screen | Sees | Action | State | Outcome | If it goes wrong | Way back |
|---|---|---|---|---|---|---|---|
| 1 | Item page | the item and the control | Save for later | any | saved in place, the control changes | the control says the item was not saved and offers to retry | stays on the page |
| 2 | Sign in | why signing in is asked | Sign in | any | back on the item page, the item saved | the expired link page offers a new link | back to the item, nothing lost |

## Questions

| Question | Answer |
|---|---|
| Needed first | nothing |
| Not signed in | sign in, then back to the same item with the save done and confirmed |
| Data missing | not applicable: the action needs only the item |
| Permission denied | not applicable: every visitor may save |
| Session or link expired | a page in the same language and brand offers a new link |
| Outside service fails | the same page, with a way to retry |
| Network drops | the control says not saved and retries when the network returns |
| Sent twice | the second tap removes nothing: the item stays saved once |
| Goes back | the list keeps its position and shows the item as saved |
| Leaves and resumes tomorrow | the item is in the saved list |
| Arrives from an outside link midway | the link opens the item, signed in or not |
| Changes language or device | the saved list follows the account |
| Someone else changed the same item | the saved list shows the item as it is now |
| Dangerous action | removing a saved item is undone in place, with no confirmation |
| Next step | open the saved list |

## Measure

Steps 1 when signed in, 2 when not. Fields 1 (the email: needed to sign in). Decisions 0.

## Other channels

The sign-in message: same language, same brand, the link returns to the item.
"""

BAD = GOOD.replace("- Role: visitor\n", "") \
    .replace("| back to the item, nothing lost |", "|  |") \
    .replace("| Sent twice | the second tap removes nothing: the item stays saved once |", "| Sent twice | |") \
    .replace("| Permission denied | not applicable: every visitor may save |", "| Permission denied | not applicable |") \
    .replace("| Next step | open the saved list |\n", "") \
    .replace("Steps 1 when signed in, 2 when not. Fields 1 (the email: needed to sign in). Decisions 0.", "Short.")

ITALIAN = """# Flusso: assegnare un lavoro a un collega

- Ruolo: coordinatore
- Compito: affidare un lavoro a un collega dalla lista
- Ingresso: la lista dei lavori, un link in una notifica
- Riuscita: il lavoro porta il nome del collega e la lista lo mostra

## Diagramma

Lista, scelta del collega, conferma sul posto.

## Passi

| Passo | Schermata | Vede | Azione | Esito | Se va male | Ritorno |
|---|---|---|---|---|---|---|
| 1 | Lista | i lavori liberi | Assegna | assegnato, confermato sul posto | dice che il lavoro è già preso e da chi | Annulla riporta allo stato di prima |

## Domande

| Domanda | Risposta |
|---|---|
| Cosa serve prima | un lavoro libero |
| Senza accesso | accesso, poi ritorno alla lista |
| Dati mancanti | la lista vuota dice come creare un lavoro |
| Permesso negato | al posto del comando, una riga dice chi può assegnare |
| Sessione o link scaduto | nuovo accesso, poi la stessa lista |
| Un servizio esterno fallisce | non si applica: nessun servizio esterno |
| La rete cade | il lavoro resta non assegnato e lo dice |
| Doppio invio | la seconda volta non cambia niente |
| Torna indietro | la lista tiene la posizione |
| Chiude e riprende domani | l'assegnazione resta |
| Arriva da un link esterno a metà | il link apre il lavoro |
| Cambia lingua o dispositivo | stesso stato |
| Un altro ha modificato lo stesso elemento | dice chi lo ha preso, senza toccare quello che si sta scrivendo |
| Azione pericolosa | togliere l'assegnazione si annulla sul posto, senza conferma |
| Il passo dopo | il collega riceve la notifica |

## Misura

Passi 1, campi 0, decisioni 1.

## Altri canali

La notifica al collega.
"""


def selftest():
    passed, failed = 0, []

    def check(name, cond):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failed.append(name)

    lab = LABELS["en"]
    bad, counts = check_text(GOOD, lab)
    check("a complete flow has no finding", bad == [])
    check("the ok line counts 15 questions, 2 not applicable", "questions 15 of 15 (not applicable 2)" in counts)
    bad, _ = check_text(BAD, lab)
    joined = " | ".join(bad)
    check("a missing role is found", 'the header has no "Role"' in joined)
    check("an empty way back is found", 'step 2: "Way back" is empty' in joined)
    check("an empty answer is found", 'question "Sent twice": the answer is empty' in joined)
    check("not applicable with no reason is found", 'question "Permission denied": the answer says "not applicable" with no reason' in joined)
    check("a missing question is found", 'question "Next step" is not in the Questions table' in joined)
    no_danger = GOOD.replace("| Dangerous action | removing a saved item is undone in place, with no confirmation |\n", "")
    check("a flow that does not answer for its dangerous actions is found",
          'question "Dangerous action" is not in the Questions table' in " | ".join(check_text(no_danger, lab)[0]))
    check("a measure with no number is found", 'the section "Measure" carries no number' in joined)
    check("exactly six findings on the broken flow", len(bad) == 6)
    check("no section is found", any("no section" in b for b in check_text(GOOD.split("## Other channels")[0], lab)[0]))
    check("no step table is found", any("no step table" in b for b in check_text(GOOD.replace("If it goes wrong", "Errors"), lab)[0]))
    check("Italian labels are detected", detect(ITALIAN, LABELS) == "it")
    check("a complete Italian flow has no finding", check_text(ITALIAN, LABELS["it"])[0] == [])
    check("a dash is not an answer", not answered("-", lab["not_applicable"])[0])
    check("a question mark is not an answer", not answered("?", lab["not_applicable"])[0])
    check("n/a is not an answer", not answered("n/a", lab["not_applicable"])[0])
    check("not applicable with a reason is an answer", answered("Not applicable: no account is needed", lab["not_applicable"])[0])

    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, "flows"))
        for name, text in (("save-item.md", GOOD), ("broken.md", BAD), ("assegna.md", ITALIAN), ("README.md", "# Flows\n")):
            with open(os.path.join(d, "flows", name), "w", encoding="utf-8") as f:
                f.write(text)
        lines = []
        ok = run([os.path.join(d, "flows")], LABELS, out=lines.append)
        check("a folder with a broken flow fails", ok is False)
        check("the folder's index file is skipped", "files 3 · ready to become screens 2 · findings 6" in lines[-1])
        lines = []
        check("the good flows alone pass", run([os.path.join(d, "flows", "save-item.md"), os.path.join(d, "flows", "assegna.md")], LABELS, out=lines.append))
        check("an empty folder is not a pass", run([os.path.join(d, "none")], LABELS, out=lines.append) is False)

    for name in failed:
        print(f"FAIL selftest: {name}")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    return not failed


def main():
    p = argparse.ArgumentParser(description="Check that each flow file answers every mandatory question.")
    p.add_argument("paths", nargs="*", help="flow files, or folders of flow files")
    p.add_argument("--lang", help="the label set to use (detected per file when left out)")
    p.add_argument("--labels", help="a JSON file of label sets, added to the built-in ones")
    p.add_argument("--print-labels", action="store_true")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    labels = {k: dict(v) for k, v in LABELS.items()}
    if a.labels:
        for lang, lab in json.load(open(a.labels, encoding="utf-8")).items():
            base = labels.get(lang, LABELS["en"])
            merged = {**base, **lab}
            if "questions" in lab and len(lab["questions"]) < len(base["questions"]):
                print(f"FAIL the label set {lang} has {len(lab['questions'])} mandatory questions, the built-in set has "
                      f"{len(base['questions'])}: a project may rename or add a question, never remove one")
                return 2
            labels[lang] = merged
    if a.print_labels:
        print(json.dumps(labels, indent=2, ensure_ascii=False))
        return 0
    if a.lang and a.lang not in labels:
        print(f"FAIL no label set named {a.lang}: have {', '.join(sorted(labels))}")
        return 1
    if not a.paths:
        p.print_usage()
        return 2
    return 0 if run(a.paths, labels, a.lang) else 1


if __name__ == "__main__":
    sys.exit(main())
