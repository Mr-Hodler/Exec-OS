#!/usr/bin/env python3
"""The actions the flows and the screen specs declare, against the actions the application shows.

    python3 actions_diff.py --declared docs/design/flows docs/design/screens --shown shown-actions.json
    python3 actions_diff.py --declared flows screens --shown shown.jsonl --aliases aliases.json
    python3 actions_diff.py --selftest

Two lists come out, per role and state:
  declared and absent      the files say the role has the action in that state, and no view shows it
  present and undeclared   a view shows an action no file declares for that role and state
                           (or that a file declares as "cannot" or "hidden": said on the line)
and one more that is never a pass:
  not compared             a declared role and state with no view in the shown file

What is declared, read from Markdown (references/flows.md, references/screens-and-states.md):
  a flow file      the header line "- Role: <role>" (several roles separated by commas), and in the
                   step table (the one with a "Step" or "Screen" column) the column "Action" and,
                   when present, the column "State". An empty
                   state is "any". Several actions in one cell are separated by ";". A cell holding
                   "none" or a dash declares nothing.
  a screen spec    the header line "- Route: <route>" when the screen has one, and the table whose
                   first two columns are "Action" and "State": every further column is a role, and
                   its cells say "can", "cannot" (a line says who can, no enabled control) or
                   "hidden" (nothing is shown). Anything else in a cell, "not applicable" included,
                   declares nothing.
Italian labels are read too: Ruolo, Rotta, Azione, Stato, "può", "non può", "non la vede".

What is shown, read from one JSON file. app-quality-ops shown_logic.py prints lines; what it writes
is its row in the kit's run ledger (role, route, viewport, no actions) and, when asked, a pinned
accessibility tree of the whole view. route_coverage.py reads that ledger and writes a history of
counts. Neither holds the actions per role and state, so this shape is this script's own. It keeps
the keys of the run ledger (role, route, viewport, fixture) and adds three:
  {"read_on": "2026-12-27", "source": "walk on the test copy",
   "views": [{"role": "editor", "state": "draft", "route": "#detail", "viewport": "desktop",
              "fixture": "", "actions": ["edit", "publish"], "disabled": ["delete"]}]}
A bare list of such rows, or one row per line (JSON Lines), is read too. "actions" are the visible,
enabled actions of that view, named by their data-action or their label; "disabled" are visible and
not enabled. A row with no state matches any declared state.

Names are compared in lower case with single spaces. --aliases is a JSON object that maps a shown
name to the declared one ({"btn-publish": "publish"}).

A screen spec with a route is compared only with the views of that route (/items/:id, /items/[id]
and /items/* are one route). A flow has no route: it is compared with every view of its role.

It reads files and prints. Standard library only, no network. Exit code 1 when any list is not empty.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import unicodedata

ROLE_KEYS = {"role", "roles", "ruolo", "ruoli"}
ROUTE_KEYS = {"route", "rotta"}
ACTION_COLS = {"action", "azione"}
STATE_COLS = {"state", "stato"}
STEP_COLS = {"step", "passo", "screen", "schermata", "if it goes wrong", "se va male"}
CANNOT = ("cannot", "can not", "can t", "non puo")
CAN = ("can", "puo")
HIDDEN = ("hidden", "non la vede", "nascosta", "nascosto")
NOTHING = {"", "none", "nessuna", "nessuno"}
ANY = "any"


def norm(text):
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def name(text):
    """An action, a role or a state as compared: lower case, single spaces, no quotes or backticks."""
    return re.sub(r"\s+", " ", str(text).replace("`", "").strip(" \"'*").lower())


def state_of(text):
    s = name(text)
    return ANY if norm(s) in {"", "any", "qualsiasi", "tutti", "all"} else s


def shape(route):
    """A route with its parameters written one way."""
    route = str(route).strip().strip("`")
    if route.startswith("#"):
        return route.split("?")[0]
    path = route.split("?")[0].split("#")[0]
    segs = ["*" if re.search(r"^\[.*\]$|^:|^\{.*\}$|^\*$", s) else s for s in path.strip("/").split("/") if s]
    return "/" + "/".join(segs)


def same_route(a, b):
    a, b = shape(a), shape(b)
    if a.startswith("#") or b.startswith("#"):
        return a == b
    pa, pb = a.strip("/").split("/"), b.strip("/").split("/")
    return len(pa) == len(pb) and all(x == y or "*" in (x, y) for x, y in zip(pa, pb))


def cells(line):
    parts = re.split(r"(?<!\\)\|", line.strip())
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [p.strip() for p in parts]


def tables(text):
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
    out = {}
    for line in text.split("\n"):
        if line.startswith("## "):
            break
        m = re.match(r"^\s*[-*]?\s*\**([^:*|#]+?)\**\s*:\s*(.*)$", line)
        if m:
            out[norm(m.group(1))] = m.group(2).strip().strip("*").strip()
    return out


def read_declared(path):
    """Rows (role, state, action, kind, route, file) declared by one Markdown file.
    kind is "can" (shown and enabled), "cannot" or "hidden"."""
    text = open(path, encoding="utf-8").read()
    head = header_of(text)
    route = next((head[k] for k in ROUTE_KEYS if head.get(k)), None)
    roles = [name(r) for k in ROLE_KEYS if head.get(k) for r in re.split(r"[,;]", head[k]) if name(r)]
    out = []
    for hdr, rows in tables(text):
        cols = [norm(h) for h in hdr]
        if len(cols) >= 3 and cols[0] in ACTION_COLS and cols[1] in STATE_COLS:      # a screen spec
            for row in rows:
                row = row + [""] * (len(hdr) - len(row))
                for i in range(2, len(hdr)):
                    word = norm(row[i])
                    kind = ("cannot" if word.startswith(CANNOT) else "can" if word.startswith(CAN)
                            else "hidden" if word.startswith(HIDDEN) else None)
                    if kind and name(row[0]):
                        out.append((name(hdr[i]), state_of(row[1]), name(row[0]), kind, route, path))
        elif any(c in ACTION_COLS for c in cols) and any(c in STEP_COLS for c in cols) and roles:   # a flow's step table
            ai = next(i for i, c in enumerate(cols) if c in ACTION_COLS)
            si = next((i for i, c in enumerate(cols) if c in STATE_COLS), None)
            for row in rows:
                row = row + [""] * (len(hdr) - len(row))
                for act in re.split(r";", row[ai]):
                    if norm(act) in NOTHING:
                        continue
                    for role in roles:
                        out.append((role, state_of(row[si]) if si is not None else ANY, name(act), "can", None, path))
    return out


def md_files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, names in sorted(os.walk(p)):
                out += [os.path.join(root, n) for n in sorted(names) if n.lower().endswith(".md") and not n.startswith("_")]
        else:
            out.append(p)
    return out


def read_shown(path, aliases=None):
    """Rows {role, state, route, viewport, actions, disabled} from the shown file."""
    raw = open(path, encoding="utf-8").read().strip()
    try:
        data = json.loads(raw)
    except ValueError:
        data = [json.loads(line) for line in raw.split("\n") if line.strip()]
    rows = data.get("views", []) if isinstance(data, dict) else data
    alias = {name(k): name(v) for k, v in (aliases or {}).items()}
    out = []
    for r in rows:
        if "role" not in r or "actions" not in r:
            raise ValueError(f"a view needs at least role and actions: {json.dumps(r)[:120]}")
        out.append({"role": name(r["role"]), "state": state_of(r.get("state", "")), "route": r.get("route", ""),
                    "viewport": name(r.get("viewport", "")) or "one width",
                    "actions": {alias.get(name(a), name(a)) for a in r["actions"]},
                    "disabled": {alias.get(name(a), name(a)) for a in r.get("disabled", [])}})
    return out


def diff(declared, shown):
    """(absent, undeclared, not_compared), each a sorted list of printable lines."""
    absent, undeclared, uncompared = set(), set(), set()

    def views_for(role, state, route):
        return [v for v in shown if v["role"] == role and (state == ANY or v["state"] in (state, ANY))
                and (route is None or same_route(route, v["route"]))]

    for role, state, action, kind, route, path in declared:
        views = views_for(role, state, route)
        where = f"{role}, state {state}" + (f", {shape(route)}" if route else "")
        if not views:
            uncompared.add(f"{where}: no view of this role and state in the shown file ({os.path.basename(path)})")
            continue
        if kind != "can":
            continue
        for vp in sorted({v["viewport"] for v in views}):
            here = [v for v in views if v["viewport"] == vp]
            if not any(action in v["actions"] for v in here):
                note = " (shown, not enabled)" if any(action in v["disabled"] for v in here) else ""
                absent.add(f'{where}, {vp}: "{action}" is declared in {os.path.basename(path)} and not shown{note}')

    for v in shown:
        rows = [d for d in declared if d[0] == v["role"] and (d[4] is None or same_route(d[4], v["route"]))
                and (d[1] == ANY or v["state"] == ANY or d[1] == v["state"])]
        where = f'{v["role"]}, state {v["state"]}' + (f', {shape(v["route"])}' if v["route"] else "") + f', {v["viewport"]}'
        for action in sorted(v["actions"]):
            kinds = {d[3] for d in rows if d[2] == action}
            if "can" in kinds:
                continue
            note = f" (declared as {' and '.join(sorted(kinds))})" if kinds else ""
            undeclared.add(f'{where}: "{action}" is shown and not declared{note}')
        for action in sorted(v["disabled"]):
            if "hidden" in {d[3] for d in rows if d[2] == action}:
                undeclared.add(f'{where}: "{action}" is shown, not enabled, and declared as hidden')
    return sorted(absent), sorted(undeclared), sorted(uncompared)


def run(declared_paths, shown_path, aliases=None, out=print):
    files = md_files(declared_paths)
    declared = [row for f in files for row in read_declared(f)]
    if not declared:
        out("FAIL not checked: no action declared in the files given")
        return False
    shown = read_shown(shown_path, aliases)
    absent, undeclared, uncompared = diff(declared, shown)
    for line in absent:
        out("FAIL declared and absent: " + line)
    for line in undeclared:
        out("FAIL present and undeclared: " + line)
    for line in uncompared:
        out("FAIL not compared: " + line)
    out(f"actions diff: files {len(files)} · declared {len({d[:4] for d in declared})} · views {len(shown)} · "
        f"declared and absent {len(absent)} · present and undeclared {len(undeclared)} · not compared {len(uncompared)}")
    return not (absent or undeclared or uncompared)


FLOW = """# Flow: publish an item

- Role: editor
- Task: publish a draft
- Entry: the item page
- Success: the item is published and says so

## Steps

| Step | Screen | Sees | Action | State | Outcome | If it goes wrong | Way back |
|---|---|---|---|---|---|---|---|
| 1 | Item page | the draft | Publish | draft | published, confirmed in place | says what is missing | Undo |
| 2 | Item page | the published item | Share; Unpublish | published | a link to copy | says the link was not made | closes the panel |
| 3 | Item page | the confirmation | none | published | reads it | not applicable: nothing to fail | stays |
"""

SCREEN = """# Screen: item page

- Route: /items/:id
- Roles: editor, viewer
- Question it answers: what is this item and what can I do with it now

## Controls

| Control | Action | Disabled when |
|---|---|---|
| the main button | Archive | never |

## Roles and actions

| Action | State | editor | viewer |
|---|---|---|---|
| Edit | draft | can | hidden |
| Publish | draft | can | cannot, sees why |
| Delete | draft | can | hidden |
| Share | published | can | can |
| Unpublish | published | can | hidden |
| Edit | archived | not applicable | not applicable |
"""

SHOWN = {"read_on": "2026-12-27", "source": "selftest", "views": [
    {"role": "editor", "state": "draft", "route": "/items/41", "viewport": "desktop", "actions": ["edit", "btn-publish", "delete"]},
    {"role": "editor", "state": "draft", "route": "/items/41", "viewport": "phone", "actions": ["edit", "btn-publish"], "disabled": ["delete"]},
    {"role": "editor", "state": "published", "route": "/items/42", "viewport": "desktop", "actions": ["share", "unpublish", "export"]},
    {"role": "viewer", "state": "draft", "route": "/items/41", "viewport": "desktop", "actions": ["publish"], "disabled": ["edit"]},
    {"role": "viewer", "state": "published", "route": "/items/42", "viewport": "desktop", "actions": ["share"]},
    {"role": "editor", "state": "draft", "route": "/list", "viewport": "desktop", "actions": ["new item"]},
]}

CLEAN = {"views": [
    {"role": "editor", "state": "draft", "route": "/items/41", "actions": ["Edit", "Publish", "Delete"]},
    {"role": "editor", "state": "published", "route": "/items/42", "actions": ["Share", "Unpublish"]},
    {"role": "viewer", "state": "draft", "route": "/items/41", "actions": []},
    {"role": "viewer", "state": "published", "route": "/items/42", "actions": ["Share"]},
]}


def selftest():
    passed, failed = 0, []

    def check(label, cond):
        nonlocal passed
        if cond:
            passed += 1
        else:
            failed.append(label)

    check("a route with a parameter is one route however it is written",
          same_route("/items/:id", "/items/41") and same_route("/items/[id]", "/items/{id}") and not same_route("/items/:id", "/list"))
    check("a hash route is compared as written", same_route("#detail", "#detail?x=1") and not same_route("#detail", "#list"))

    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "flows"))
        os.makedirs(os.path.join(d, "screens"))
        paths = {}
        for rel, text in (("flows/publish.md", FLOW), ("screens/item-page.md", SCREEN)):
            paths[rel] = os.path.join(d, rel)
            with open(paths[rel], "w", encoding="utf-8") as f:
                f.write(text)
        shown_path, clean_path, lines_path = (os.path.join(d, n) for n in ("shown.json", "clean.json", "shown.jsonl"))
        json.dump(SHOWN, open(shown_path, "w"))
        json.dump(CLEAN, open(clean_path, "w"))
        with open(lines_path, "w") as f:
            f.write("\n".join(json.dumps(v) for v in CLEAN["views"]) + "\n")

        flow_rows = read_declared(paths["flows/publish.md"])
        check("a flow declares its step actions for its role", {(r[0], r[1], r[2]) for r in flow_rows}
              == {("editor", "draft", "publish"), ("editor", "published", "share"), ("editor", "published", "unpublish")})
        screen_rows = read_declared(paths["screens/item-page.md"])
        check("a screen spec declares can, cannot and hidden per role", len(screen_rows) == 10
              and ("viewer", "draft", "publish", "cannot", "/items/:id", paths["screens/item-page.md"]) in screen_rows
              and ("viewer", "draft", "edit", "hidden", "/items/:id", paths["screens/item-page.md"]) in screen_rows)
        check("not applicable declares nothing", not any(r[1] == "archived" for r in screen_rows))
        check("another table of a screen spec is not read as a step table", not any(r[2] == "archive" for r in screen_rows))

        declared = flow_rows + screen_rows
        absent, undeclared, uncompared = diff(declared, read_shown(shown_path, {"btn-publish": "publish"}))
        check("an action dropped on the phone is declared and absent, and said to be disabled",
              absent == ['editor, state draft, /items/*, phone: "delete" is declared in item-page.md and not shown (shown, not enabled)'])
        check("an action no file declares is present and undeclared",
              'editor, state published, /items/42, desktop: "export" is shown and not declared' in undeclared
              and 'editor, state draft, /list, desktop: "new item" is shown and not declared' in undeclared)
        check("an action declared as cannot and shown is flagged with that word",
              'viewer, state draft, /items/41, desktop: "publish" is shown and not declared (declared as cannot)' in undeclared)
        check("a disabled control declared as hidden is flagged",
              'viewer, state draft, /items/41, desktop: "edit" is shown, not enabled, and declared as hidden' in undeclared)
        check("exactly four undeclared and nothing uncompared", len(undeclared) == 4 and uncompared == [])
        check("without the alias the renamed action is on both lists",
              any('"publish" is declared' in a for a in diff(declared, read_shown(shown_path))[0])
              and any('"btn-publish" is shown' in u for u in diff(declared, read_shown(shown_path))[1]))

        lines = []
        check("a clean application passes", run([os.path.join(d, "flows"), os.path.join(d, "screens")], clean_path, out=lines.append))
        check("the summary line counts", lines[-1] == "actions diff: files 2 · declared 10 · views 4 · declared and absent 0 · present and undeclared 0 · not compared 0")
        check("JSON Lines is read the same", run([d], lines_path, out=lines.append))
        lines = []
        check("differences fail the run", run([d], shown_path, {"btn-publish": "publish"}, out=lines.append) is False)

        only_editor = {"views": [v for v in CLEAN["views"] if v["role"] == "editor"]}
        json.dump(only_editor, open(clean_path, "w"))
        lines = []
        ok = run([d], clean_path, out=lines.append)
        check("a declared role with no view is not compared, never a pass",
              ok is False and sum(l.startswith("FAIL not compared: viewer") for l in lines) == 2)
        lines = []
        os.makedirs(os.path.join(d, "empty"))
        check("no declared action is not a pass", run([os.path.join(d, "empty")], clean_path, out=lines.append) is False
              and lines[-1].startswith("FAIL not checked"))

    for label in failed:
        print(f"FAIL selftest: {label}")
    print(f"selftest: {passed} checks passed, {len(failed)} failed")
    return not failed


def main():
    p = argparse.ArgumentParser(description="Declared actions against shown actions, per role and state.")
    p.add_argument("--declared", nargs="+", help="flow files and screen specs, or their folders")
    p.add_argument("--shown", help="the JSON file of what the application shows")
    p.add_argument("--aliases", help="a JSON object: shown name to declared name")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    if not a.declared or not a.shown:
        p.print_usage()
        return 2
    aliases = json.load(open(a.aliases, encoding="utf-8")) if a.aliases else None
    try:
        return 0 if run(a.declared, a.shown, aliases) else 1
    except (OSError, ValueError) as e:
        print(f"FAIL not checked: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
