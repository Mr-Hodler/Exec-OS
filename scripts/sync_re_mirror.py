#!/usr/bin/env python3
"""Mirror the real-estate method from RealEstate-OS into Exec-OS, unchanged.

Exec-OS carries a real-estate mode in investor-pitch-ops and a real-estate
profile in data-room-ops. Both must be the SAME method as RealEstate-OS, not a
paraphrase that drifts. RealEstate-OS stays the only place that method is
edited; this script copies it here verbatim and records exactly what it copied.

    python3 scripts/sync_re_mirror.py            # copy, write knowledge/MIRROR.json
    python3 scripts/sync_re_mirror.py --check    # report drift, change nothing (exit 1 on drift)
    python3 scripts/sync_re_mirror.py --source /path/to/RealEstate-OS-Repo

Source path, in order: --source, `realestate_os_repo` in .exec-os-config(.local).yml,
then ../RealEstate-OS-Repo next to this repo.

Each mirrored Markdown file gets one HTML comment on top saying it is a mirror
and how names resolve inside Exec-OS. Below that comment the content is
byte-identical to the source; the recorded hash is the hash of the source.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# source path (relative to RealEstate-OS) -> destination (relative to Exec-OS)
FILES = {
    "knowledge/house-brain.md": "knowledge/house-brain.md",
    "knowledge/deal-intake.md": "knowledge/deal-intake.md",
    "knowledge/evidence-standard.md": "knowledge/evidence-standard.md",
    "knowledge/kpi-definitions.md": "knowledge/kpi-definitions.md",
    "knowledge/fee-waterfall-reference.md": "knowledge/fee-waterfall-reference.md",
    "knowledge/glossary.md": "knowledge/glossary.md",
    "knowledge/dd-checklist.md": "knowledge/dd-checklist.md",
    "skills/investor-teaser/SKILL.md": "skills/investor-pitch-ops/references/real-estate/teaser.md",
    "skills/investor-teaser/references/build-notes.md": "skills/investor-pitch-ops/references/build-notes.md",
    "skills/dd-dataroom/SKILL.md": "skills/data-room-ops/references/real-estate/dd-dataroom.md",
}
DIRS = {
    "templates/dataroom": "skills/data-room-ops/templates/dataroom",
}

HEADER = (
    "<!-- MIRROR of RealEstate-OS `{src}` at commit {commit}, synced {date}. "
    "Do not edit here: edit it in RealEstate-OS and run scripts/sync_re_mirror.py. "
    "Inside Exec-OS, `knowledge/...` is this mirror; the RealEstate-OS skills named below "
    "(business-plan, market-research, deal-validator, folder-management, foreign-investment-compliance, "
    "capital-structuring, investor-teaser, dd-dataroom) run from the realestate-os plugin when it is "
    "installed, otherwise follow the routing table in the Exec-OS skill that cites this file.{extra} -->\n\n"
)
EXTRA = {
    "knowledge/house-brain.md": (
        " The 'we' in this file is the RealEstate-OS company. For any other issuer the Voice, the "
        "Non-negotiables and the Working principles apply as written; the typical deal structure and the "
        "anchor ranges are sanity benchmarks only; the returns across past deals are never the issuer's "
        "track record, which comes from the issuer."
    ),
}


def source_root(argv: list[str]) -> Path:
    if "--source" in argv:
        return Path(argv[argv.index("--source") + 1]).expanduser()
    for name in (".exec-os-config.local.yml", ".exec-os-config.yml"):
        f = ROOT / name
        if f.exists():
            m = re.search(r'^realestate_os_repo:\s*"?([^"\n#]+?)"?\s*(?:#.*)?$', f.read_text(), re.M)
            if m and m.group(1).strip():
                configured = Path(m.group(1).strip()).expanduser()
                if configured.exists():
                    return configured
    return ROOT.parent / "RealEstate-OS-Repo"   # the sibling folder, as in the Skill Factory layout


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def strip_frontmatter(text: str) -> str:
    return re.sub(r"^---\n.*?\n---\n+", "", text, count=1, flags=re.S)


def source_files(src: Path) -> dict[str, bytes]:
    out = {}
    for s in FILES:
        out[s] = (src / s).read_bytes()
    for s in DIRS:
        for f in sorted((src / s).rglob("*")):
            if f.is_file() and f.name != ".DS_Store":
                out[str(f.relative_to(src))] = f.read_bytes()
    return out


def main(argv: list[str]) -> int:
    src = source_root(argv)
    if not (src / "skills" / "investor-teaser" / "SKILL.md").exists():
        print(f"RealEstate-OS not found at {src}. Pass --source or set realestate_os_repo.")
        return 2
    manifest_path = ROOT / "knowledge" / "MIRROR.json"
    current = {k: sha(v) for k, v in source_files(src).items()}

    if "--check" in argv:
        if not manifest_path.exists():
            print("no knowledge/MIRROR.json: run the sync once")
            return 1
        recorded = json.loads(manifest_path.read_text())["files"]
        drift = sorted(k for k in set(recorded) | set(current) if recorded.get(k) != current.get(k))
        if drift:
            print(f"real-estate mirror is behind RealEstate-OS on {len(drift)} file(s):")
            for k in drift:
                print(f"  {k}")
            print("run: python3 scripts/sync_re_mirror.py")
            return 1
        print(f"real-estate mirror in sync ({len(current)} files)")
        return 0

    commit = subprocess.run(["git", "-C", str(src), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    date = dt.date.today().isoformat()

    for s, d in FILES.items():
        text = (src / s).read_text()
        if s.endswith("SKILL.md"):
            text = strip_frontmatter(text)
        dest = ROOT / d
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(HEADER.format(src=s, commit=commit, date=date, extra=EXTRA.get(s, "")) + text)
    for s, d in DIRS.items():
        dest = ROOT / d
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src / s, dest, ignore=shutil.ignore_patterns(".DS_Store"))

    manifest = {
        "source": "RealEstate-OS",
        "commit": commit,
        "synced": date,
        "note": "Hashes are of the source files. Mirrored .md files carry one HTML comment header; "
                "SKILL.md sources lose their frontmatter, because a mirror is a reference file, not a skill.",
        "files": current,
    }
    manifest_path.parent.mkdir(exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"mirrored {len(current)} files from RealEstate-OS {commit}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
