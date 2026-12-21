#!/usr/bin/env python3
"""Build every skill in skills/ into an installable dist/<name>.skill package.

A .skill file is a zip with SKILL.md at the archive root.

Two things this script exists to prevent, both of which shipped silently once:

1. **Frontmatter that does not parse.** A description written as a plain scalar
   containing ": " breaks YAML. The file looks fine, the skill never installs,
   and nothing says why. Descriptions are therefore validated as real YAML.

2. **Shared references that never reach the package.** Skills that cite a
   repo-root-relative path only resolve standalone if that file travels with
   them, so SHARED is bundled into every archive. Without it, an installed
   skill points at files that are not there.

Usage:
    python3 scripts/build.py                 # build all
    python3 scripts/build.py gtm risk-strategy   # build named skills
    python3 scripts/build.py --check         # verify only, build nothing
"""
from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "skills", ROOT / "dist"

# archive path -> source dir. Bundled into EVERY package so repo-root-relative
# citations resolve when a skill is installed on its own.
SHARED = {
    "guide": ROOT / "guide",          # the explorer ships with every skill
    "standards": ROOT / "standards",  # evidence, intake, KPIs, print and build, verification
    "knowledge": ROOT / "knowledge",  # the RealEstate-OS method, mirrored by scripts/sync_re_mirror.py
}

SKIP_NAMES = {".DS_Store", "Thumbs.db"}
SKIP_DIRS = {"__pycache__", ".ipynb_checkpoints"}
DESC_LIMIT = 1024  # hard frontmatter limit; over this the skill will not install


def parse_frontmatter(text: str) -> tuple[dict, str | None]:
    """Return (fields, error). Uses PyYAML when available: it is the same parser
    the loader uses, so it catches breakage a regex would wave through."""
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}, "no YAML frontmatter"
    block = m.group(1)

    try:
        import yaml  # type: ignore
    except ImportError:
        pass
    else:
        try:
            d = yaml.safe_load(block)
        except Exception as e:  # noqa: BLE001 - report whatever YAML complains about
            return {}, f"YAML does not parse: {str(e).splitlines()[0]}"
        return (d if isinstance(d, dict) else {}), None

    # Fallback parser. Approximates YAML, so it also checks the one construct
    # that silently breaks it: a plain scalar containing ": ".
    out, key, buf, folded = {}, None, [], False
    for line in block.split("\n"):
        m2 = re.match(r"^([a-zA-Z_-]+):\s*(.*)$", line)
        if m2 and not (folded and line.startswith(("  ", "\t"))):
            if key:
                out[key] = " ".join(buf).strip()
            key, rest = m2.group(1), m2.group(2).strip()
            folded = rest in (">-", ">", "|", "|-")
            if not folded and ": " in rest and rest[0] not in "\"'":
                return {}, f"'{key}' is a plain scalar containing ': ' - YAML will not parse it"
            buf = [] if folded else [rest]
        elif key:
            buf.append(line.strip())
    if key:
        out[key] = " ".join(buf).strip()
    return out, None


def check(name: str) -> list[str]:
    """Problems that would stop this skill installing."""
    p = SRC / name / "SKILL.md"
    if not p.exists():
        return [f"no SKILL.md in skills/{name}/"]
    fm, err = parse_frontmatter(p.read_text())
    if err:
        return [err]
    problems = []
    if fm.get("name") != name:
        problems.append(f"frontmatter name '{fm.get('name')}' != folder '{name}'")
    d = len((fm.get("description") or "").strip())
    if d == 0:
        problems.append("empty description")
    elif d >= DESC_LIMIT:
        problems.append(f"description {d} chars, limit {DESC_LIMIT}")
    return problems


# A skill that tells the agent to read a file which is not there does not error.
# It just proceeds without the rules it was told to follow, which is worse.
# config/ is exempt: those resolve to a gitignored personal copy, then to the
# committed .example.md fallback, which is a documented pattern rather than a gap.
CITATION = re.compile(
    r"(?<![\w/.-])((?:references|templates|examples|adapters|knowledge|standards)"
    r"/[A-Za-z0-9_./-]+\.(?:md|yml|yaml|json|csv|html))"
)


# A skill may legitimately name a file it has not written yet, as long as it says
# so. Those lines are declarations of intent, not broken reads, so they are not
# reported - but only when the skill is explicit about it.
DEFERRED = ("not yet created", "to create", "to be created", "roadmap", "planned",
            "created at runtime", "to be written", "future", "placeholder")


def dangling(name: str) -> list[str]:
    """Input files a skill says it reads, that do not exist."""
    skill_dir = SRC / name
    missing: set[str] = set()
    for f in skill_dir.rglob("*.md"):
        section, block = "", ""   # section holds until the next heading; block until a blank line
        for line in f.read_text(errors="ignore").split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                section, block = stripped.lower(), ""
            elif stripped.startswith("**") and not CITATION.search(stripped):
                block = stripped.lower()
            elif not stripped:
                block = ""
            context = f"{section} {block} {stripped}".lower()
            if any(d in context for d in DEFERRED):
                continue
            for cite in CITATION.findall(line):
                if not ((skill_dir / cite).exists() or (ROOT / cite).exists()):
                    missing.add(cite)
    return sorted(missing)


PACKABLE = {".md", ".py", ".css", ".html", ".json", ".svg", ".txt", ".yml", ".yaml", ".csv", ".js"}


def tracked(base: Path) -> list[Path] | None:
    """The files git tracks under a folder, or None when this is not a git checkout.
    A package is built from these and nothing else: an ignored file (a local config, a state file,
    an output with real figures) or a file nobody added must never reach dist/, which is committed.
    A symbolic link stops the build: a package holds files, not pointers to somewhere else."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "-s", "--", str(base.relative_to(ROOT))],
                           capture_output=True, text=True)
    except OSError:
        return None
    if r.returncode != 0:
        return None
    out = []
    for rec in r.stdout.split("\0"):
        if not rec:
            continue
        meta, _, path = rec.partition("\t")
        if meta.split()[0] == "120000":
            sys.exit(f"refused: {path} is a symbolic link; a package holds files, not pointers")
        out.append(ROOT / path)
    return out


def untracked(base: Path) -> list[str]:
    """Files under a bundled folder that git does not track and does not ignore: add them or remove them."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--others", "--exclude-standard", "--",
                            str(base.relative_to(ROOT))], capture_output=True, text=True)
    except OSError:
        return []
    return [p for p in r.stdout.split("\0") if p and "__pycache__" not in p] if r.returncode == 0 else []


# The browser kit lives in two skills, because each package must stand alone. A fix made in one copy
# and not in the other ships two kits that disagree, and nothing says so.
TWINS = (SRC / "pentest-ops" / "scripts", SRC / "app-quality-ops" / "scripts")


def twins_differ() -> list[str]:
    """Names of the files present in both kit folders whose content is not identical."""
    a, b = TWINS
    if not (a.is_dir() and b.is_dir()):
        return []
    return sorted(f.name for f in a.iterdir() if f.is_file() and f.name not in SKIP_NAMES
                  and (b / f.name).is_file() and f.read_bytes() != (b / f.name).read_bytes())


def members(base: Path) -> list[Path]:
    files = tracked(base)
    if files is None:                                    # not a git checkout: the strict fallback
        files = [f for f in sorted(base.rglob("*")) if f.is_file() and not f.is_symlink()
                 and not f.name.startswith(".") and f.suffix.lower() in PACKABLE]
    return sorted(f for f in files if f.is_file() and not f.is_symlink())


def contents(name: str) -> dict[str, bytes]:
    """What the package of one skill holds, member by member, in the order it is written: the skill's own
    tracked files, then the shared folders. The build writes exactly this; --check compares it with dist/."""
    skill_dir = SRC / name
    out: dict[str, bytes] = {}

    def add(f: Path, arc: str) -> None:
        if f.name in SKIP_NAMES or any(part in SKIP_DIRS for part in f.parts):
            return
        if f.suffix == ".pyc" or re.search(r"\.(bak[0-9]*|tmp|orig|rej)$", f.name):
            return
        out.setdefault(arc, f.read_bytes())

    for f in members(skill_dir):
        add(f, str(f.relative_to(skill_dir)))
    for arc_prefix, base in SHARED.items():
        if base.exists():
            for f in members(base):
                add(f, f"{arc_prefix}/{f.relative_to(base)}")
    return out


def build(name: str) -> Path:
    OUT.mkdir(exist_ok=True)
    target = OUT / f"{name}.skill"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, data in contents(name).items():
            # Fixed timestamp: a rebuild with no content change must produce an
            # identical file, or every build shows up as a diff in git.
            info = zipfile.ZipInfo(arc, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    return target


def stale(name: str) -> str:
    """Why the committed package no longer matches its sources, or "" when it does. Compared member by member
    on content, not on the zip's bytes, so a different compression library on another machine does not count."""
    p = OUT / f"{name}.skill"
    if not p.is_file():
        return "no package in dist/"
    try:
        with zipfile.ZipFile(p) as z:
            have = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
    except (zipfile.BadZipFile, OSError):
        return "the package in dist/ cannot be read"
    want = contents(name)
    if set(have) != set(want):
        extra, missing = sorted(set(have) - set(want)), sorted(set(want) - set(have))
        return "files differ: " + ", ".join([f"+{m}" for m in extra[:3]] + [f"-{m}" for m in missing[:3]])
    changed = sorted(a for a in want if have[a] != want[a])
    return f"{len(changed)} file(s) changed since it was built, e.g. {changed[0]}" if changed else ""


# A SKILL.md an agent reads end to end. Past this length it applies the start and the end and loses the middle:
# the detail belongs in references read at the step that needs them.
LONG_SKILL_WORDS = 8000


def main() -> None:
    unknown = [a for a in sys.argv[1:] if a.startswith("-") and a != "--check"]
    if unknown:                                          # an unknown flag used to build everything
        print(f"unknown option {unknown[0]}: usage is  build.py [--check] [skill ...]")
        sys.exit(2)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check_only = "--check" in sys.argv
    names = args or sorted(d.name for d in SRC.iterdir() if d.is_dir())

    failed, warned = 0, 0
    loose = sorted({p for b in [SRC, *SHARED.values()] if b.exists() for p in untracked(b)})
    if loose:
        failed += 1
        print("  FAIL files that git does not track sit in a bundled folder. Add them or remove them: a package is built "
              "from tracked files only, so they would be silently missing.")
        for p in loose[:20]:
            print(f"       {p}")
    drift = twins_differ()
    if drift:
        failed += 1
        print("  FAIL kit scripts kept as two copies differ. Apply the change to both: a file with the same name under "
              "skills/pentest-ops/scripts and skills/app-quality-ops/scripts must be identical.")
        for f in drift:
            print(f"       skills/pentest-ops/scripts/{f} != skills/app-quality-ops/scripts/{f}")
    for n in names:
        problems = check(n)
        if problems:
            failed += 1
            print(f"  FAIL {n:24s} {'; '.join(problems)}")
            continue
        gaps = dangling(n)
        if check_only:
            why = stale(n)
            if why:
                failed += 1
                print(f"  FAIL {n:24s} dist/{n}.skill does not match its sources ({why}): run scripts/build.py {n}")
                continue
            print(f"  ok   {n}")
        else:
            p = build(n)
            with zipfile.ZipFile(p) as z:
                names_in = z.namelist()
                shared_ok = not SHARED or any(k in m for m in names_in for k in SHARED)
            flag = "" if shared_ok else "   <-- SHARED MISSING"
            print(f"  ok   {n:24s} {len(names_in):3} files  {p.stat().st_size/1024:7.1f} KB{flag}")
        words = len((SRC / n / "SKILL.md").read_text(encoding="utf-8", errors="replace").split())
        if words > LONG_SKILL_WORDS:
            print(f"       warn: SKILL.md has {words} words, over {LONG_SKILL_WORDS}: move detail into references")
        if gaps:
            warned += 1
            print(f"       cites {len(gaps)} file(s) that do not exist: {', '.join(gaps)}")

    # A package git ignores is built, looks fine locally and never ships. That
    # happened once: dist/ sat in .gitignore and four packages stayed on one disk.
    if not check_only:
        import subprocess
        ignored = [n for n in names if subprocess.run(
            ["git", "-C", str(ROOT), "check-ignore", "-q", f"dist/{n}.skill"]).returncode == 0]
        if ignored:
            failed += len(ignored)
            print(f"\n  FAIL packages ignored by git, they will not ship: {', '.join(ignored)}")

    print(f"\n{len(names) - failed}/{len(names)} "
          f"{'verified' if check_only else 'built'}"
          f"{'' if not failed else f', {failed} FAILED'}"
          f"{'' if not warned else f', {warned} with dangling citations'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
