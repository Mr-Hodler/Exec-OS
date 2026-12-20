"""The closing criterion of a quality round, as a check. Standard library only.
A round is one complete pass: every automatic check, the visual review of every screen, every role covered.
The work is closed when the last two rounds are both complete and neither found a High or a Critical defect.
  add     writes the dated record of a round: the count by severity, whether the automatic pass and the visual
          review were complete, the routes covered per role, the environment it ran in
  (none)  prints every round with the difference from the one before, and the verdict; exit 0 only when closed
Counts come from the flags, or from a findings file (security-findings.json: the "severity" of each open finding).
Config, block "rounds", optional: dir ("rounds").
  KIT_CONFIG=kit.config.json python3 round_close.py add --date YYYY-MM-DD --automatic complete --review complete \\
      --coverage 14/14 [--findings security-findings.json | --critical 0 --high 0 --medium 2 --low 5] [--env "<os, browser>"]
  KIT_CONFIG=kit.config.json python3 round_close.py"""
import glob, json, os, sys

C = json.load(open(os.environ["KIT_CONFIG"])) if os.environ.get("KIT_CONFIG") else {}
DIR = (C.get("rounds") or {}).get("dir", "rounds")
SEV = ("critical", "high", "medium", "low")

def rounds():
    return [json.load(open(f)) for f in sorted(glob.glob(os.path.join(DIR, "round-*.json")))]

def complete(r):
    n, m = r["coverage"]; return r["automatic"] == "complete" and r["review"] == "complete" and m > 0 and n == m

def add(args):
    opt = {args[i][2:]: args[i + 1] for i in range(0, len(args) - 1, 2) if args[i].startswith("--")}
    for k in ("date", "automatic", "review", "coverage"):
        if k not in opt: sys.exit(f"refused: --{k} is required")
    if opt["automatic"] not in ("complete", "partial") or opt["review"] not in ("complete", "partial", "none"): sys.exit("refused: --automatic is complete or partial; --review is complete, partial or none")
    if "findings" in opt:
        found = [f for f in json.load(open(opt["findings"])).get("findings", []) if f.get("status", "open") == "open"]
        sev = {s: sum(f.get("severity") == s for f in found) for s in SEV}
    else:
        if any(s not in opt for s in SEV): sys.exit("refused: give --findings <file>, or all of --critical --high --medium --low")
        sev = {s: int(opt[s]) for s in SEV}
    n, m = (int(x) for x in opt["coverage"].split("/")); os.makedirs(DIR, exist_ok=True); no = len(rounds()) + 1
    path = os.path.join(DIR, f"round-{no:03d}.json")
    json.dump({"round": no, "date": opt["date"], "automatic": opt["automatic"], "review": opt["review"], "coverage": [n, m], "severity": sev, "env": opt.get("env", "")}, open(path, "x"), indent=1)
    print(f"round {no} recorded in {path}")

def main():
    if sys.argv[1:2] == ["add"]: add(sys.argv[2:])
    rs = rounds()
    if not rs: print("closed: no (no round recorded)"); return False
    prev = None
    for r in rs:
        s = r["severity"]; delta = "" if prev is None else " · against the round before: " + ", ".join(f"{k} {s[k] - prev['severity'][k]:+d}" for k in SEV)
        print(f"round {r['round']} {r['date']}: critical {s['critical']} · high {s['high']} · medium {s['medium']} · low {s['low']} · automatic {r['automatic']} · visual review {r['review']} · "
              f"routes per role covered {r['coverage'][0]} of {r['coverage'][1]}" + (f" · {r['env']}" if r.get("env") else "") + delta)
        if prev is not None and r.get("env") != prev.get("env"): print(f"note: round {r['round']} ran in another environment than round {prev['round']}: visual baselines compare only within one environment")
        prev = r
    last = rs[-2:]; why = []
    if len(rs) < 2: why.append("one round only: two complete consecutive rounds are needed")
    for r in last:
        if not complete(r): why.append(f"round {r['round']} is not complete (automatic {r['automatic']}, visual review {r['review']}, routes {r['coverage'][0]} of {r['coverage'][1]})")
        if r["severity"]["critical"] or r["severity"]["high"]: why.append(f"round {r['round']} found {r['severity']['critical']} Critical and {r['severity']['high']} High")
    print("closed: no (" + "; ".join(why) + ")" if why else f"closed: yes (rounds {last[0]['round']} and {last[1]['round']} complete, no High and no Critical in either)")
    return not why

sys.exit(0 if main() else 1)
