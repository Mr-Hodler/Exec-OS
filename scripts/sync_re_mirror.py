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


def plain_file(src: Path, f: Path) -> bytes:
    """A mirrored file is a regular file inside the source. A link could point at anything."""
    if f.is_symlink() or not f.is_file() or src.resolve() not in f.resolve().parents:
        sys.exit(f"refused: {f} is a link or lies outside the source. Nothing mirrored.")
    return f.read_bytes()


def source_files(src: Path) -> dict[str, bytes]:
    """What is mirrored: the named files, and from the template folders their README.md and nothing else.
    A template someone filled in place (an identity document, a bank file) must never travel."""
    out = {}
    for s in FILES:
        out[s] = plain_file(src, src / s)
    for s in DIRS:
        for f in sorted((src / s).rglob("*")):
            if f.is_symlink():
                sys.exit(f"refused: {f} is a symbolic link inside a mirrored folder. Nothing mirrored.")
            if f.is_dir() or f.name == ".DS_Store":
                continue
            if f.name != "README.md":
                sys.exit(f"refused: {f.relative_to(src)} is not a README.md. Only the folder notes of the template are "
                         "mirrored: move the file out of the template in the source repository.")
            out[str(f.relative_to(src))] = plain_file(src, f)
    return out


def body(text: str) -> str:
    """A mirrored file without the one comment this script puts on top."""
    return re.sub(r"^<!-- MIRROR of .*? -->\n\n", "", text, count=1, flags=re.S)


def local_drift(src_files: dict[str, bytes]) -> list[str]:
    """Mirror files edited or planted here: the copy must equal the source, and hold nothing else."""
    bad = []
    for s, d in FILES.items():
        want = src_files[s].decode("utf-8", errors="replace")
        if s.endswith("SKILL.md"):
            want = strip_frontmatter(want)
        dest = ROOT / d
        if not dest.is_file() or dest.is_symlink() or body(dest.read_text(errors="replace")) != want:
            bad.append(d)
    for s, d in DIRS.items():
        have = {str(f.relative_to(ROOT / d)) for f in (ROOT / d).rglob("*") if f.is_file() or f.is_symlink()} if (ROOT / d).exists() else set()
        want = {k[len(s) + 1:]: v for k, v in src_files.items() if k.startswith(s + "/")}
        for rel in sorted(have | set(want)):
            f = ROOT / d / rel
            if rel not in want or not f.is_file() or f.is_symlink() or f.read_bytes() != want[rel]:
                bad.append(f"{d}/{rel}")
    return bad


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
        local = local_drift(source_files(src))
        if local:
            print(f"the mirror was edited here, or holds a file the source does not have, on {len(local)} file(s):")
            for k in local:
                print(f"  {k}")
            print("a mirror is never edited in place: run python3 scripts/sync_re_mirror.py")
            return 1
        print(f"real-estate mirror in sync ({len(current)} files, source and local copy)")
        return 0

    commit = subprocess.run(["git", "--no-optional-locks", "-c", "core.fsmonitor=", "-c", "core.hooksPath=/dev/null",
                             "-C", str(src), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    files = source_files(src)                               # read once, with every refusal, before anything is written
    date = dt.date.today().isoformat()

    for s, d in FILES.items():
        text = files[s].decode("utf-8")
        if s.endswith("SKILL.md"):
            text = strip_frontmatter(text)
        dest = ROOT / d
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(HEADER.format(src=s, commit=commit, date=date, extra=EXTRA.get(s, "")) + text)
    for s, d in DIRS.items():
        dest = ROOT / d
        if dest.exists():
            shutil.rmtree(dest)
        for k, v in files.items():                          # one file at a time: nothing but what was read above
            if k.startswith(s + "/"):
                out = dest / k[len(s) + 1:]
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(v)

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
