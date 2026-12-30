#!/usr/bin/env python3
"""Is each proposal to the design system a whole row: reason, measure, addressee, form, status?

    python3 check_proposals.py docs/design/system-gaps.md
    python3 check_proposals.py docs/design/system-gaps.md --home code
    python3 check_proposals.py system-gaps.md --statuses statuses.json   # another language
    python3 check_proposals.py --selftest

This skill never applies one of its defaults over a value the project decided, and never reverts a
correction the owner made by hand: it writes a proposal to whoever owns the design system
(references/system-proposals.md). The proposals are the rows of the first table under the heading
"Proposals" ("Proposte") of system-gaps.md:

  | Where | Decided value, and where it is decided | Proposed | Reason | Measure | For | Form | Status |

The check fails when:
  the table lacks one of the eight columns
  a cell is empty, a dash, a question mark, "tbd" or "todo"
  the proposed value is the same as the decided one
  the reason is a word of taste alone ("better", "nicer", "cleaner", "più bello")
  the status is not one of: proposed, accepted, declined, deferred (proposta, accettata,
    rifiutata, rinviata)
A measure that says "judgement" ("giudizio") is an answer, and is counted apart.

--home says where the design system lives (code, design-tool, document). A form that does not name
what that home accepts (a token change request, a note for the tool, a wording) is printed as a
"look" line: a person reads it, it does not fail the check.

A file with no Proposals section has no proposals: that is a pass with zero rows, said on the line.
It reads one file and prints. Standard library only, no network. Exit code 1 when any line is FAIL.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import unicodedata

HEADINGS = ("proposals", "proposte")
COLUMNS = {
    "where": ("where", "dove"),
    "decided": ("decided", "deciso"),
    "proposed": ("proposed", "proposta", "proposto"),
    "reason": ("reason", "motivo", "ragione"),
    "measure": ("measure", "misura"),
    "for": ("for", "per"),
    "form": ("form", "forma"),
    "status": ("status", "stato"),
}
STATUSES = {
    "proposed": ("proposed", "proposta", "proposto"),
    "accepted": ("accepted", "accettata", "accettato"),
    "declined": ("declined", "rifiutata", "rifiutato"),
    "deferred": ("deferred", "rinviata", "rinviato"),
}
EMPTY = {"", "-", "?", "tbd", "todo", "n/a"}
TASTE = {"better", "nicer", "cleaner", "prettier", "it looks better", "looks better", "more modern",
         "piu bello", "piu pulito", "migliore", "sta meglio", "piu moderno"}
JUDGEMENT = ("judgement", "judgment", "giudizio")
HOME_WORDS = {
    "code": ("token", "variable", "variabile"),
    "design-tool": ("note", "nota", "frame", "component", "componente"),
    "document": ("wording", "paragraph", "testo", "paragrafo", "formulazione"),
}


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.replace("`", "").replace("*", "")).strip().lower()


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def proposals_table(text):
    """The header and the rows of the first table under the Proposals heading, or (None, [])."""
    inside, header, rows = False, None, []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("#"):
            if inside and header is not None:
                break
            inside = norm(s.lstrip("#")).split(" ")[0].strip(":") in HEADINGS
            continue
        if not inside or s.startswith("```"):
            continue
        if s.startswith("|"):
            if re.fullmatch(r"\|?[\s:|-]+\|?", s):
                continue
            if header is None:
                header = cells(s)
            else:
                rows.append(cells(s))
        elif header is not None and rows and not s:
            break
    return header, rows


def column_index(header):
    idx = {}
    for i, h in enumerate(header):
        words = norm(h).split(",")[0].split(" ")       # the words before the first comma
        for key, names in COLUMNS.items():
            if key not in idx and any(w in names for w in words):
                idx[key] = i
                break
    return idx


def check_text(text, home=None, statuses=None):
    """Return (the FAIL lines, the look lines, the counts by status, rows, judged by judgement)."""
    statuses = statuses or STATUSES
    bad, look, counts = [], [], {k: 0 for k in statuses}
    header, rows = proposals_table(text)
    if header is None:
        return bad, look, counts, 0, 0, False
    idx = column_index(header)
    missing = [k for k in COLUMNS if k not in idx]
    if missing:
        bad.append("the Proposals table has no column: " + ", ".join(missing))
        return bad, look, counts, len(rows), 0, True
    judged = 0
    for n, row in enumerate(rows, 1):
        get = lambda k: row[idx[k]] if idx[k] < len(row) else ""
        for k in COLUMNS:
            if norm(get(k)) in EMPTY:
                bad.append(f'row {n}: "{header[idx[k]]}" is empty')
        if norm(get("proposed")) not in EMPTY and norm(get("proposed")) == norm(get("decided")):
            bad.append(f"row {n}: the proposed value is the decided one")
        if norm(get("reason")).rstrip(".") in TASTE:
            bad.append(f"row {n}: the reason is taste alone: say what a person gains")
        if any(j in norm(get("measure")) for j in JUDGEMENT):
            judged += 1
        st = norm(get("status"))
        key = next((k for k, names in statuses.items() if st in names), None)
        if key:
            counts[key] += 1
        elif st not in EMPTY:
            bad.append(f'row {n}: the status "{get("status")}" is not one of: ' + ", ".join(statuses))
        if home in HOME_WORDS and norm(get("form")) not in EMPTY and not any(
                w in norm(get("form")) for w in HOME_WORDS[home]):
            look.append(f'row {n}: the form "{get("form")}" does not name what a system kept in {home} accepts')
    return bad, look, counts, len(rows), judged, True


def run(path, home=None, statuses=None, out=print):
    if not os.path.isfile(path):
        out(f"FAIL {path}: no such file")
        return False
    with open(path, encoding="utf-8") as f:
        bad, look, counts, rows, judged, found = check_text(f.read(), home, statuses)
    for b in bad:
        out(f"FAIL {path}: {b}")
    for line in look:
        out(f"look {path}: {line}")
    if not found:
        out(f"ok   {path}: no Proposals section, so no proposals")
    by_status = " · ".join(f"{k} {v}" for k, v in counts.items())
    out(f"check proposals: rows {rows} · {by_status} · measured by judgement {judged} · "
        f"to read {len(look)} · findings {len(bad)}")
    return not bad


GOOD = """# System gaps

## Tokens to propose

| Name | Value | Where |
|---|---|---|
| space-7 | 28 | the gap above a section title |

## Proposals

| Where | Decided value, and where it is decided | Proposed | Reason | Measure | For | Form | Status |
|---|---|---|---|---|---|---|---|
| Body text of the detail page | a measure of 96 characters, the text token of the guide | 70 characters | a line this long is lost on the way back to its start | 96 characters counted on the widest declared width | the developers | a token change request, as text | proposed |
| Gap under a field label | 12, set by the owner by hand on the form | 12 as the token for every form | the owner's correction, 2027-01-14 | judgement | the owner | a token change request, as text | accepted |

## Divergences

| Where | Drawing or system says | Code says | Outcome | Decision or rule | Next |
|---|---|---|---|---|---|
"""

BAD = GOOD.replace("| a line this long is lost on the way back to its start |", "| better |") \
    .replace("| 96 characters counted on the widest declared width |", "| |") \
    .replace("| the owner | a token change request, as text | accepted |", "| the owner | a token change request, as text | done |") \
    .replace("| 12 as the token for every form |", "| 12, set by the owner by hand on the form |")

ITALIAN = """# Lacune del sistema

## Proposte

| Dove | Valore deciso, e dove è deciso | Proposta | Motivo | Misura | Per | Forma | Stato |
|---|---|---|---|---|---|---|---|
| Testo della pagina di dettaglio | riga di 96 caratteri, nella guida | 70 caratteri | una riga così lunga si perde tornando a capo | 96 caratteri contati | chi cura lo strumento di disegno | una nota per lo strumento | rinviata |
"""


def selftest():
    passed, failed = 0, []

    def check(name, cond):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failed.append(name)

    bad, look, counts, rows, judged, found = check_text(GOOD)
    check("two whole proposals have no finding", bad == [] and rows == 2 and found)
    check("the statuses are counted", counts["proposed"] == 1 and counts["accepted"] == 1)
    check("a measure by judgement is counted, not failed", judged == 1)
    check("the tables before and after the section are not read", rows == 2)
    bad, _, _, _, _, _ = check_text(BAD)
    joined = " | ".join(bad)
    check("a reason of taste alone is found", "row 1: the reason is taste alone" in joined)
    check("an empty measure is found", 'row 1: "Measure" is empty' in joined)
    check("an unknown status is found", 'row 2: the status "done" is not one of' in joined)
    check("a proposal equal to the decided value is found", "row 2: the proposed value is the decided one" in joined)
    check("exactly four findings on the broken file", len(bad) == 4)
    bad, look, counts, rows, _, _ = check_text(ITALIAN, home="design-tool")
    check("Italian headings and statuses are read", bad == [] and rows == 1 and counts["deferred"] == 1)
    check("a note fits a system kept in a design tool", look == [])
    _, look, _, _, _, _ = check_text(GOOD, home="design-tool")
    check("a token request for a system kept in a design tool is a line to read, not a failure", len(look) == 2)
    _, look, _, _, _, _ = check_text(GOOD, home="code")
    check("a token request fits a system kept in code", look == [])
    bad, _, _, rows, _, found = check_text("# System gaps\n\n## Divergences\n\n| Where | Outcome |\n|---|---|\n| a | b |\n")
    check("no Proposals section is zero rows, not a failure", bad == [] and rows == 0 and found is False)
    bad, _, _, _, _, _ = check_text(GOOD.replace("| Reason ", "| Why "))
    check("a missing column is found", any("no column: reason" in b for b in bad))

    with tempfile.TemporaryDirectory() as d:
        good, broken = os.path.join(d, "system-gaps.md"), os.path.join(d, "broken.md")
        for path, text in ((good, GOOD), (broken, BAD)):
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        lines = []
        check("the good file passes", run(good, out=lines.append) is True)
        check("the count line says rows and statuses",
              "rows 2 · proposed 1 · accepted 1 · declined 0 · deferred 0 · measured by judgement 1 · to read 0 · findings 0" in lines[-1])
        check("the broken file fails", run(broken, out=lines.append) is False)
        check("a file that is not there is not a pass", run(os.path.join(d, "none.md"), out=lines.append) is False)

    for name in failed:
        print(f"FAIL selftest: {name}")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    return not failed


def main():
    p = argparse.ArgumentParser(description="Check that each proposal to the design system is a whole row.")
    p.add_argument("path", nargs="?", help="the system gaps file")
    p.add_argument("--home", choices=sorted(HOME_WORDS), help="where the design system lives")
    p.add_argument("--statuses", help="a JSON object: each of the four statuses to its names in another language")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    if not a.path:
        p.print_usage()
        return 2
    statuses = None
    if a.statuses:
        extra = json.load(open(a.statuses, encoding="utf-8"))
        unknown = [k for k in extra if k not in STATUSES]
        if unknown:
            print("FAIL --statuses names a status that does not exist: " + ", ".join(unknown))
            return 2
        statuses = {k: tuple(STATUSES[k]) + tuple(norm(x) for x in extra.get(k, [])) for k in STATUSES}
    return 0 if run(a.path, a.home, statuses) else 1


if __name__ == "__main__":
    sys.exit(main())
