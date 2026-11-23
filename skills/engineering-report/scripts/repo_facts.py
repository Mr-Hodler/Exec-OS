#!/usr/bin/env python3
"""Facts about a repository, each with how it was produced.

Stack-agnostic and read-only: it lists files, counts lines and asks git. It
never runs the project's own code, never reads the content of files that
usually hold secrets, and never prints a credential found in a remote URL.
A folder under another version control system, or under none, is read as a
plain folder and its history figures are reported as "not read".

    python3 repo_facts.py [REPO]                       # print the table
    python3 repo_facts.py REPO --since v1.2            # add figures since a tag, commit or date
    python3 repo_facts.py REPO --json docs/facts.json  # write or merge the figures
    python3 repo_facts.py REPO --model docs/system-model.json   # write or merge the model skeleton

Output paths that are not absolute are taken from the repository root.

Every figure carries `command` (how to get it again, or the pattern behind an
estimate), `date`, and `heuristic` (true when the value depends on naming
patterns). A command that fails gives "not read", never a zero. Figures other
tools or people added to the same file are kept: only this script's are replaced.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path, PurePosixPath

ORIGIN = "repo_facts"
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv",
             "__pycache__", ".next", ".nuxt", ".gradle", ".idea", ".terraform", "_OLD"}
# Never opened: their content is not a fact this script needs.
NEVER_READ = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|jks|keystore)|id_[rd]sa.*|.*secret.*)$", re.I)
MAX_BYTES = 1_000_000
MAX_FILES = 20_000
SHOWN = 12   # files listed per marker in the printed and saved output; the count is always complete

LANG = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
    ".kts": "Kotlin", ".cs": "C#", ".rb": "Ruby", ".php": "PHP", ".swift": "Swift", ".dart": "Dart",
    ".c": "C", ".h": "C", ".cc": "C++", ".cpp": "C++", ".hpp": "C++", ".ex": "Elixir", ".exs": "Elixir",
    ".scala": "Scala", ".sh": "Shell", ".bash": "Shell", ".sql": "SQL", ".html": "HTML", ".css": "CSS",
    ".scss": "CSS", ".vue": "Vue", ".svelte": "Svelte", ".md": "Markdown", ".mdx": "Markdown",
    ".yml": "YAML", ".yaml": "YAML", ".json": "JSON", ".toml": "TOML", ".tf": "Infrastructure code",
    ".hcl": "Infrastructure code", ".bicep": "Infrastructure code", ".proto": "Interface definitions",
    ".graphql": "Interface definitions", ".gql": "Interface definitions",
}
DOC_LANGS = {"Markdown", "YAML", "JSON", "TOML"}


def _name(*names):
    s = {n.lower() for n in names}
    return lambda p: PurePosixPath(p).name in s


def _rx(pattern):
    r = re.compile(pattern)
    return lambda p: bool(r.search(p))


MIGRATION_RX = r"(^|/)(migrations?|alembic/versions|db/migrate)/[^/]+$"
TEST_PATTERN = r"(^|/)(tests?|specs?|__tests__|e2e|integration)/|(_test|\.test|\.spec|_spec)\.[a-z0-9]+$|(^|/)test_[^/]+\.py$"
TEST_RX = re.compile(TEST_PATTERN)
TODO_RX = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")

# category -> [(label, test on the lower-cased posix path)]. Examples of markers, not a closed list.
MARKERS = {
    "manifests": [
        ("JavaScript or TypeScript package", _name("package.json")),
        ("Python project", _name("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Pipfile")),
        ("Go module", _name("go.mod")), ("Rust crate", _name("Cargo.toml")),
        ("JVM build", _name("pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts")),
        (".NET project", _rx(r"\.(csproj|fsproj|sln)$")), ("Ruby bundle", _name("Gemfile")),
        ("PHP package", _name("composer.json")), ("Dart or Flutter package", _name("pubspec.yaml")),
        ("Swift package", _name("Package.swift")), ("Elixir project", _name("mix.exs")),
        ("CMake project", _name("CMakeLists.txt")), ("Make targets", _name("Makefile", "justfile", "Taskfile.yml")),
    ],
    "workspace": [
        ("Package workspace", _name("pnpm-workspace.yaml", "lerna.json", "nx.json", "turbo.json", "rush.json")),
        ("Go workspace", _name("go.work")), ("Build graph", _name("WORKSPACE", "WORKSPACE.bazel", "MODULE.bazel", "BUCK")),
        ("Git submodules", _name(".gitmodules")),
    ],
    "ci": [
        ("Pipeline: host workflows", _rx(r"^\.github/workflows/[^/]+\.ya?ml$")),
        ("Pipeline: root pipeline file", _name(".gitlab-ci.yml", "azure-pipelines.yml", "bitbucket-pipelines.yml",
                                               ".drone.yml", ".travis.yml", "appveyor.yml", "cloudbuild.yaml",
                                               "buildspec.yml", ".woodpecker.yml")),
        ("Pipeline: build server file", _name("Jenkinsfile")),
        ("Pipeline: hosted CI folder", _rx(r"^\.(circleci|buildkite|semaphore|tekton)/")),
    ],
    "containers": [
        ("Container image definition", _rx(r"(^|/)(dockerfile|containerfile)(\.[^/]+)?$|(^|/)[^/]+\.(dockerfile|containerfile)$")),
        ("Compose file", _rx(r"(^|/)(docker-)?compose(\.[^/]+)?\.ya?ml$")),
    ],
    "infrastructure": [
        ("Infrastructure code", _rx(r"\.(tf|tofu|hcl|bicep)$")),
        ("Infrastructure stack", _name("pulumi.yaml", "cdk.json", "serverless.yml", "serverless.yaml",
                                       "template.yaml", "samconfig.toml")),
        ("Orchestrator chart", _name("chart.yaml", "kustomization.yaml", "helmfile.yaml", "skaffold.yaml")),
        ("Orchestrator manifests", _rx(r"(^|/)(k8s|kubernetes|manifests|deploy|helm|charts)/.*\.ya?ml$")),
        ("Hosting platform file", _name("vercel.json", "netlify.toml", "fly.toml", "render.yaml", "wrangler.toml",
                                        "wrangler.jsonc", "app.yaml", "procfile", "railway.json", "firebase.json",
                                        "amplify.yml", "heroku.yml", "now.json")),
        ("Configuration management", _rx(r"(^|/)(ansible|playbooks)/|(^|/)playbook\.ya?ml$")),
    ],
    "data": [
        ("Migrations", _rx(MIGRATION_RX)),
        ("Schema file", _name("schema.prisma", "schema.sql", "schema.rb", "structure.sql", "schema.graphql")),
    ],
    "interfaces": [
        ("API description", _rx(r"(^|/)(openapi|swagger)[^/]*\.(ya?ml|json)$")),
        ("Protocol definitions", _rx(r"\.proto$")), ("GraphQL schema", _rx(r"\.(graphql|gql)$")),
        ("Event schema", _rx(r"(^|/)asyncapi[^/]*\.(ya?ml|json)$")),
    ],
    "documentation": [
        ("Documentation site", _name("mkdocs.yml", "docusaurus.config.js", "docusaurus.config.ts", "conf.py",
                                     "book.toml", "antora.yml")),
        ("Decision records", _rx(r"(^|/)(adr|adrs|decisions)/|(^|/)docs/[0-9]*-?decisions?\.md$")),
        ("Diagram sources", _rx(r"\.(mmd|mermaid|puml|plantuml|dsl|drawio|d2)$")),
        ("Agent instructions", _name("claude.md", "agents.md")),
    ],
    "release": [
        ("Release tool configuration", _rx(r"(^|/)(release-please-config\.json|\.release-please-manifest\.json|"
                                           r"\.releaserc(\.[a-z]+)?|release\.config\.[cm]?js|cliff\.toml|"
                                           r"\.goreleaser\.ya?ml|\.versionrc(\.[a-z]+)?|\.changeset/config\.json|"
                                           r"towncrier\.toml|\.bumpversion\.cfg|\.cz\.toml)$")),
        ("Commit convention", _rx(r"(^|/)(commitlint\.config\.[cm]?[jt]s|\.commitlintrc(\.[a-z]+)?)$")),
        ("Changelog file", _rx(r"^(changelog|changes|history|news)(\.md|\.rst|\.txt)?$")),
    ],
    "signals": [
        ("Dependency updates", _rx(r"(^|/)(\.github/dependabot\.ya?ml|renovate\.json5?|\.renovaterc(\.json)?)$")),
        ("Code or secret scanning", _rx(r"(codeql|semgrep|trivy|gitleaks|snyk|sonar)[^/]*\.(ya?ml|json|toml|properties)$")),
        ("Error or performance monitoring", _rx(r"(sentry|datadog|newrelic|opentelemetry|otel|prometheus|grafana)[^/]*\.(ya?ml|json|js|ts|py|toml|properties)$")),
    ],
    "conventions": [
        ("Code owners", _name("codeowners")), ("Contribution guide", _name("contributing.md")),
        ("Pull request template", _rx(r"pull_request_template")), ("Licence", _rx(r"^(licen[cs]e|copying)(\.[a-z]+)?$")),
        ("Security policy", _name("security.md")), ("Editor and lint rules", _name(".editorconfig", ".pre-commit-config.yaml")),
    ],
}


def sh(repo: Path, *cmd: str) -> str | None:
    """stdout of a command, or None when it failed. None is never turned into a number."""
    try:
        r = subprocess.run(list(cmd), cwd=repo, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip("\n") if r.returncode == 0 else None


def num(out: str | None):
    return int(out) if out is not None and out.strip().isdigit() else "not read"


def lines_of(out: str | None):
    """Non-empty lines of a command's output, or None when the command failed."""
    return None if out is None else [l for l in out.split("\n") if l.strip()]


def clean_remote(url: str) -> str:
    """Host and path only. A remote can carry user:token@ or ?token= and neither leaves this function."""
    url = re.sub(r"^[a-z+]+://", "", url.strip())
    url = re.split(r"[?#]", url, 1)[0]
    head, sep, tail = url.partition("/")
    url = head.rsplit("@", 1)[-1] + sep + tail            # drop user and token, in the authority only
    url = re.sub(r"\.git$", "", url)
    m = re.match(r"^([^/:]+):(?!\d+(/|$))(.+)$", url)      # host:path, but not host:port/path
    return f"{m.group(1)}/{m.group(3)}" if m else url


def list_files(repo: Path, is_git: bool) -> tuple[list[str], str]:
    if is_git:
        out = sh(repo, "git", "-c", "core.quotePath=false", "ls-files", "-z")
        if out is not None:
            return [f for f in out.split("\0") if f], "git ls-files"
    files = []
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            files.append(Path(root, n).relative_to(repo).as_posix())
    return files, "find . -type f (not under version control that this script reads)"


def collect(repo: Path, since: str | None) -> dict:
    today = dt.date.today().isoformat()
    is_git = sh(repo, "git", "rev-parse", "--is-inside-work-tree") == "true"
    files, files_cmd = list_files(repo, is_git)
    facts: list[dict] = []

    def add(fid, label, value, command, heuristic=False, note=""):
        d = {"id": fid, "label": label, "value": value, "command": command, "date": today,
             "heuristic": heuristic, "origin": ORIGIN}
        if note:
            d["note"] = note
        facts.append(d)

    if is_git:
        remotes = lines_of(sh(repo, "git", "remote")) or []
        rname = "origin" if "origin" in remotes else (remotes[0] if remotes else None)
        remote = sh(repo, "git", "remote", "get-url", rname) if rname else None
        add("remote", "Remote (host and path)", clean_remote(remote) if remote else "no remote configured",
            f"git remote get-url {rname or 'origin'}")
        head = sh(repo, "git", "symbolic-ref", "--short", f"refs/remotes/{rname}/HEAD") if rname else None
        branch = head.split("/", 1)[-1] if head else sh(repo, "git", "rev-parse", "--abbrev-ref", "HEAD")
        add("default_branch", "Default branch", branch or "not read", "git symbolic-ref --short refs/remotes/origin/HEAD",
            note="" if head else "the remote's HEAD is not set locally: the current branch is shown")
        add("commits", "Commits on HEAD", num(sh(repo, "git", "rev-list", "--count", "HEAD")), "git rev-list --count HEAD")
        roots = lines_of(sh(repo, "git", "rev-list", "--max-parents=0", "HEAD"))
        first = sh(repo, "git", "log", "-1", "--format=%ad", "--date=short", roots[-1]) if roots else None
        add("first_commit", "First commit", first or "not read", "git log -1 --format=%ad --date=short $(git rev-list --max-parents=0 HEAD | tail -1)")
        add("last_commit", "Last commit", sh(repo, "git", "log", "-1", "--format=%ad %h", "--date=short") or "not read",
            "git log -1 --format='%ad %h' --date=short")
        authors = lines_of(sh(repo, "git", "shortlog", "-sn", "HEAD"))
        if authors is None:
            add("contributors", "Contributors", "not read", "git shortlog -sn HEAD | wc -l")
        else:
            counts = [int(l.split("\t")[0]) for l in authors if l.split("\t")[0].strip().isdigit()]
            add("contributors", "Contributors", len(counts), "git shortlog -sn HEAD | wc -l")
            if counts:
                add("top_contributor_share", "Share of commits by the most active contributor",
                    f"{round(100 * counts[0] / max(1, sum(counts)))}%", "git shortlog -sn HEAD",
                    note="above about 80% the knowledge sits with one person")
        tags = lines_of(sh(repo, "git", "tag", "--sort=-creatordate"))
        add("tags", "Tags", "not read" if tags is None else len(tags), "git tag | wc -l")
        if tags:
            tdate = sh(repo, "git", "log", "-1", "--format=%ad", "--date=short", tags[0])
            add("last_tag", "Last tag", f"{tags[0]} ({tdate or 'date not read'})", "git tag --sort=-creatordate | head -1")
            add("commits_since_tag", "Commits since the last tag",
                num(sh(repo, "git", "rev-list", "--count", f"{tags[0]}..HEAD")), f"git rev-list --count {tags[0]}..HEAD")
        rb = lines_of(sh(repo, "git", "branch", "-r"))
        add("remote_branches", "Remote branches", "not read" if rb is None else len([b for b in rb if "->" not in b]),
            "git branch -r | grep -v -- '->' | wc -l")
        dirty = lines_of(sh(repo, "git", "status", "--porcelain"))
        add("uncommitted", "Files with uncommitted changes", "not read" if dirty is None else len(dirty), "git status --porcelain | wc -l")
        is_date = bool(since and re.fullmatch(r"\d{4}-\d{2}-\d{2}", since))
        if since and not is_date and sh(repo, "git", "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}") is None:
            add("since", f"Since {since}", "reference not found: no figure produced", f"git rev-parse --verify {since}",
                note="give a tag, a commit or a date as YYYY-MM-DD")
        elif since:
            rng = [f"--since={since}", "HEAD"] if is_date else [f"{since}..HEAD"]
            shown = f"--since={since} HEAD" if is_date else f"{since}..HEAD"
            add("commits_since", f"Commits since {since}", num(sh(repo, "git", "rev-list", "--count", *rng)), f"git rev-list --count {shown}")
            add("merges_since", f"Merges since {since}", num(sh(repo, "git", "rev-list", "--count", "--merges", *rng)), f"git rev-list --count --merges {shown}")
            stat = sh(repo, "git", "log", "--shortstat", "--format=", *rng)
            if stat is None:
                add("lines_since", f"Lines added and removed since {since}", "not read", f"git log --shortstat --format= {shown}")
            else:
                ins = sum(int(x) for x in re.findall(r"(\d+) insertion", stat))
                dele = sum(int(x) for x in re.findall(r"(\d+) deletion", stat))
                add("lines_since", f"Lines added and removed since {since}", f"+{ins} / -{dele}", f"git log --shortstat --format= {shown}")
            names = sh(repo, "git", "-c", "core.quotePath=false", "log", "--name-only", "--format=", *rng)
            add("files_since", f"Files touched since {since}", "not read" if names is None else len({n for n in names.split("\n") if n}),
                f"git log --name-only --format= {shown} | sort -u | grep -c .")
    else:
        add("history", "History (commits, tags, contributors)", "not read", "git rev-parse --is-inside-work-tree",
            note="not a git working tree: read as a plain folder")

    add("files", "Files", len(files), f"{files_cmd} | wc -l")

    lines, todo, read, skipped = Counter(), 0, 0, 0
    countable = [f for f in files if not (set(PurePosixPath(f).parts[:-1]) & SKIP_DIRS)]
    for rel in countable[:MAX_FILES]:
        low = rel.lower()
        lang = LANG.get(PurePosixPath(low).suffix)
        if not lang or NEVER_READ.search(low):
            continue
        p = repo / rel
        try:
            if p.stat().st_size > MAX_BYTES:
                skipped += 1
                continue
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        read += 1
        lines[lang] += text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        if lang not in DOC_LANGS:
            todo += len(TODO_RX.findall(text))
    code = {k: v for k, v in lines.items() if k not in DOC_LANGS}
    note = f"{read} files read by extension, vendored and build folders left out" + (f", {skipped} over 1 MB skipped" if skipped else "") + \
           (f", first {MAX_FILES} files only" if len(countable) > MAX_FILES else "")
    wc = "git ls-files -z | xargs -0 wc -l"
    add("lines_code", "Lines of code", sum(code.values()), wc, heuristic=True, note=note + "; source extensions only")
    top = ", ".join(f"{k} {round(100 * v / max(1, sum(code.values())))}%" for k, v in Counter(code).most_common(5))
    add("languages", "Languages by share of code lines", top or "none found", wc, heuristic=True, note="grouped by file extension")
    add("lines_docs", "Lines of documentation and configuration", sum(v for k, v in lines.items() if k in DOC_LANGS),
        "git ls-files -z '*.md' '*.mdx' '*.yml' '*.yaml' '*.json' '*.toml' | xargs -0 wc -l", heuristic=True)
    add("test_files", "Test files", len([f for f in countable if TEST_RX.search(f.lower())]),
        f"git ls-files | grep -Eic '{TEST_PATTERN}'", heuristic=True)
    add("todo_markers", "TODO, FIXME, HACK markers in code", todo,
        "git grep -EwIo 'TODO|FIXME|HACK|XXX' -- . ':!*.md' ':!*.mdx' ':!*.yml' ':!*.yaml' ':!*.json' ':!*.toml' | wc -l", heuristic=True)

    detected: dict[str, list[dict]] = {}
    for cat, rules in MARKERS.items():
        for label, test in rules:
            hits = [f for f in files if test(f.lower())]
            if hits:
                detected.setdefault(cat, []).append({"what": label, "count": len(hits), "files": hits})
    mig = [f for f in files if re.search(MIGRATION_RX, f.lower())]
    if mig:
        add("migrations", "Migration files", len(mig), f"git ls-files | grep -Eic '{MIGRATION_RX}'", heuristic=True)
    for cat, label in (("ci", "Pipeline definitions"), ("containers", "Container and compose files"),
                       ("infrastructure", "Infrastructure definition files")):
        add(f"{cat}_files", label, sum(d["count"] for d in detected.get(cat, [])),
            f"repo_facts.py: marker files listed under detected.{cat}", heuristic=True)

    rel = {d["what"] for d in detected.get("release", [])}
    if "Release tool configuration" in rel:
        writer = "a release tool configured in the repository"
    elif "Changelog file" in rel:
        writer = "a changelog file exists, no release tool found: writer to confirm"
    else:
        writer = "no changelog file and no release tool found"
    add("changelog_writer", "Changelog writer", writer, "repo_facts.py: marker files listed under detected.release", heuristic=True)

    return {"repository": repo.name, "generated": today, "since": since, "facts": facts, "detected": detected}


# ---------------------------------------------------------------- model skeleton

def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "root"


def compose_services(text: str) -> list[str]:
    """Top-level service names of a compose file, without a YAML parser."""
    out, inside, indent = [], False, None
    for line in text.split("\n"):
        if re.match(r"^services:\s*(#.*)?$", line):
            inside = True
            continue
        if inside:
            if line.strip() and not line.startswith((" ", "\t", "#")):
                break
            m = re.match(r"^(\s+)[\"']?([A-Za-z0-9_.-]+)[\"']?:\s*(#.*)?$", line)
            if m and (indent is None or len(m.group(1)) == indent):
                indent = len(m.group(1))
                out.append(m.group(2))
    return out


def skeleton(repo: Path, data: dict) -> dict:
    today, det = data["generated"], data["detected"]
    nodes: dict[str, dict] = {}
    edges: dict[tuple, dict] = {}

    def node(nid, label, kind, views, source, group="", note=""):
        if nid in nodes:                                  # same thing declared in a second file: one node, both sources
            if source not in nodes[nid]["source"].split(", "):
                nodes[nid]["source"] += ", " + source
            return
        nodes[nid] = {"id": nid, "label": label, "kind": kind, "views": views, "group": group,
                      "level": "declared", "state": "", "source": source, "verified": today,
                      "note": note, "origin": ORIGIN}

    def edge(a, b, kind, views, source):
        edges.setdefault((a, b, kind), {"from": a, "to": b, "kind": kind, "views": views, "label": "",
                                         "level": "declared", "source": source, "verified": today, "origin": ORIGIN})

    rid = f"repo:{slug(repo.name)}"
    node(rid, repo.name, "repository", ["code", "delivery"], ".")
    for d in det.get("manifests", []):
        if d["what"] == "Make targets":
            continue
        for f in d["files"]:
            folder = str(PurePosixPath(f).parent)
            pid = f"pkg:{slug(folder)}"
            node(pid, repo.name if folder == "." else folder, "package", ["code"], f, note=d["what"])
            edge(rid, pid, "contains", ["code"], f)
    for d in det.get("ci", []):
        for f in d["files"]:
            pid = f"pipeline:{slug(f)}"
            node(pid, PurePosixPath(f).name, "pipeline", ["delivery"], f, note=d["what"])
            edge(rid, pid, "builds", ["delivery"], f)
    for d in det.get("containers", []):
        for f in d["files"]:
            if d["what"] == "Compose file":
                try:
                    names = compose_services((repo / f).read_text(errors="ignore"))
                except OSError:
                    names = []
                for n in names:
                    node(f"svc:{slug(n)}", n, "service", ["runtime", "network", "data"], f, group=PurePosixPath(f).name)
            else:
                folder = str(PurePosixPath(f).parent)
                node(f"image:{slug(f)}", "image " + (repo.name if folder == "." else folder), "service",
                     ["runtime", "delivery"], f, note="container image definition")
    groups = Counter()
    for d in det.get("infrastructure", []):
        for f in d["files"]:
            groups[(d["what"], str(PurePosixPath(f).parent))] += 1
    for (what, folder), n in groups.items():
        node(f"infra:{slug(what + '-' + folder)}", f"{what}: {folder}", "environment", ["runtime", "delivery"],
             folder, note=f"{n} definition files, to be read for the services and stores they define")
    mig = {str(PurePosixPath(f).parent) for d in det.get("data", []) if d["what"] == "Migrations" for f in d["files"]}
    for folder in sorted(mig):
        node(f"store:{slug(folder)}", f"data store behind {folder}", "datastore", ["runtime", "data"], folder,
             note="inferred from a migrations folder: engine and location to be read")
    return {"product": repo.name, "generated": today,
            "sources_read": [{"resource": "repository working tree", "reached_by": "local files and git", "date": today}],
            "sources_not_read": [{"resource": "running platforms", "why": "this script reads the repository only",
                                  "would_need": "a connector, a command-line tool or an API for each platform"}],
            "nodes": list(nodes.values()), "edges": list(edges.values()),
            "units": [], "signals": [], "drift": []}


def merge_model(old: dict, new: dict) -> dict:
    """Keep everything a person or an earlier run wrote; refresh only what this pass can vouch for."""
    out = dict(old)
    out["generated"] = new["generated"]
    by_id = {n["id"]: n for n in old.get("nodes", []) if isinstance(n, dict) and n.get("id")}
    for n in new["nodes"]:
        cur = by_id.get(n["id"])
        if cur is None:
            by_id[n["id"]] = n
        elif cur.get("level", "declared") == "declared":
            cur["verified"] = n["verified"]      # seen again in the repository today; an observed reading keeps its own date
    out["nodes"] = list(by_id.values())
    key = lambda e: (e.get("from"), e.get("to"), e.get("kind"))
    ek = {key(e): e for e in old.get("edges", []) if isinstance(e, dict)}
    for e in new["edges"]:
        cur = ek.get(key(e))
        if cur is None:
            ek[key(e)] = e
        elif cur.get("level", "declared") == "declared":
            cur["verified"] = e["verified"]
    out["edges"] = list(ek.values())
    repo_row = new["sources_read"][0]
    rows = [r for r in old.get("sources_read", []) if isinstance(r, dict) and r.get("resource") != repo_row["resource"]]
    out["sources_read"] = [repo_row] + rows
    for k in ("units", "signals", "drift", "sources_not_read", "product"):
        out.setdefault(k, new[k])
    return out


def merge_facts(old: dict, new: dict) -> dict:
    """Figures this script did not produce (from the host, the tracker, a person) stay as they are."""
    kept = [f for f in old.get("facts", []) if isinstance(f, dict) and f.get("origin") != ORIGIN]
    mine = {f["id"] for f in new["facts"]}
    new["facts"] = new["facts"] + [f for f in kept if f.get("id") not in mine]
    return new


def out_path(repo: Path, given: str) -> Path:
    p = Path(given)
    return p if p.is_absolute() else repo / p


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--since", help="tag, commit or YYYY-MM-DD")
    ap.add_argument("--json", dest="json_out", help="write or merge the figures into this file")
    ap.add_argument("--model", help="write or merge the system model skeleton")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if not repo.is_dir():
        sys.exit(f"not a folder: {repo}")
    data = collect(repo, a.since)

    w = max(len(f["label"]) for f in data["facts"])
    v = min(46, max(len(str(f["value"])) for f in data["facts"]))
    print(f"{repo.name}, {data['generated']}\n")
    for f in data["facts"]:
        mark = "~" if f["heuristic"] else " "
        print(f"{f['label']:<{w}} {mark} {str(f['value']):<{v}}  {f['command']}")
    print("\n~ estimate: depends on naming patterns or file extensions\n\nDetected:")
    for cat, items in data["detected"].items():
        print(f"  {cat}: " + "; ".join(f"{d['what']} ({d['count']})" for d in items))
    missing = [c for c in MARKERS if c not in data["detected"]]
    if missing:
        print("  nothing found for: " + ", ".join(missing))

    if a.model:
        p = out_path(repo, a.model)
        new = skeleton(repo, data)
        if p.exists():
            new = merge_model(json.loads(p.read_text()), new)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n")
        print(f"\nmodel written to {p}: {len(new['nodes'])} nodes, {len(new['edges'])} edges; "
              "this pass adds only what the repository declares")
    if a.json_out:
        p = out_path(repo, a.json_out)
        saved = dict(data, detected={c: [dict(d, files=d["files"][:SHOWN]) for d in items] for c, items in data["detected"].items()})
        if p.exists():
            saved = merge_facts(json.loads(p.read_text()), saved)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
        print(f"figures written to {p}: {len(saved['facts'])} ({len(saved['facts']) - len(data['facts'])} kept from other sources)")


if __name__ == "__main__":
    main()
