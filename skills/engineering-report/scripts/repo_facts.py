#!/usr/bin/env python3
"""Facts about a repository, each with how it was produced.

Stack-agnostic and read-only: it lists files, counts lines and asks git. It
never runs the project's own code, never opens the files that usually hold
secrets, and never prints a value that looks like one.

    python3 repo_facts.py [REPO]                       # print the table
    python3 repo_facts.py REPO --since v1.2            # add figures since a tag, commit or date
    python3 repo_facts.py REPO --json docs/facts.json  # write or merge the figures
    python3 repo_facts.py REPO --model docs/system-model.json   # write or merge the model skeleton
    python3 repo_facts.py REPO --no-git                # git is never called
    python3 repo_facts.py REPO --security-out ~/internal/candidates.json   # outside any repository only

Output paths that are not absolute are taken from the repository root and must
stay inside it. No output is ever written through a symbolic link.

git is asked, not trusted. Before anything else the working copy's own git
configuration is listed; if it names a program (a filter, a diff driver, a
transport or ssh command, an include, an alias) the folder is read WITHOUT git
and that fact is reported. Every reference taken from the repository is passed
as a full reference after --end-of-options, so a tag cannot become an option.

Every figure carries `command` (how to get it again, or the pattern behind an
estimate), `date`, and `heuristic`. A command that fails gives "not read",
never a zero. Figures other tools or people added to the same file are kept.

Security candidates are printed and can be written with --security-out, never
into a repository: the figures file gets their count and nothing else. For a
secret shape the output is a masked descriptor (kind, path, line, variable
name, length, whether the path looks like a fixture, the last commit on that
line). The value is never printed, written or put on a command line.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath

ORIGIN = "repo_facts"
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", ".venv", "venv",
             "__pycache__", ".next", ".nuxt", ".gradle", ".idea", ".terraform", "_OLD"}
VCS_MARKERS = (".git", ".hg", ".svn", ".jj", ".bzr", "_darcs", ".pijul", ".fslckout")
MAX_BYTES = 1_000_000
MAX_FILES = 20_000
MAX_HITS = 2000        # descriptors kept in all
MAX_HITS_FILE = 20     # per file: a fixture folder cannot crowd out the rest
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

# Files that usually hold secrets: never opened, and flagged when tracked. One pattern for both.
SECRET_FILE = re.compile(
    r"(^|/)(\.env(\.[^/]*)?|[^/]+\.env(\.[^/]*)?|[^/]*\.(pem|key|p12|pfx|jks|keystore|kdbx|ovpn)|id_(rsa|dsa|ecdsa|ed25519)[^/]*"
    r"|credentials(\.[a-z]+)?|secrets?\.(ya?ml|json|toml|properties|txt|ini)|\.npmrc|\.pypirc|\.netrc|\.htpasswd|\.pgpass|\.dockercfg"
    r"|[^/]*\.tfstate(\.backup)?|[^/]*\.tfvars(\.json)?)$", re.I)
EXAMPLE_NAME = re.compile(r"\.(example|sample|template|dist|defaults|tpl)(\.|$)|^(example|sample)", re.I)   # tested on the file name only


def is_example(rel: str) -> bool:
    return bool(EXAMPLE_NAME.search(PurePosixPath(rel).name))


def holds_secrets(rel: str) -> bool:
    return bool(SECRET_FILE.search(rel.lower())) and not is_example(rel)
FIXTURE_PATH = re.compile(r"(^|/)(tests?|specs?|__tests__|fixtures?|mocks?|examples?|samples?|docs?|testdata)(/|$)|\.(example|sample|template)(\.|$)", re.I)

# A git configuration, local to the working copy, that names a program or pulls configuration from elsewhere.
# Kept narrow on purpose: an ordinary repository (hooks path, merge and diff options, url rewrites, credential
# helpers that only a network call would use) must not lose its history to this gate.
RISKY_GIT = re.compile(
    r"^(filter\..*\.(clean|smudge|process)|diff\..*\.(textconv|command)|diff\.external|merge\..*\.driver"
    r"|core\.(fsmonitor|sshcommand|gitproxy|pager|editor|askpass|alternaterefscommand)"
    r"|remote\..*\.(uploadpack|receivepack|vcs|promisor|partialclonefilter)|include\.path|includeif\..*|alias\..*"
    r"|gpg\.program|gpg\..*\.program|pager\..*|interactive\.difffilter|uploadpack\..*|sequence\.editor"
    r"|protocol\..*|extensions\.(partialclone|worktreeconfig))$", re.I)
SAFE_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/@^~{}+-]*$")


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

# Shapes of keys and tokens. A net, not a guarantee. (kind, pattern, group holding the value or 0)
TOKEN_SHAPES = [(k, re.compile(rx), g) for k, rx, g in (
    ("private key block", r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY-----", 0),
    ("cloud access key identifier", r"\bAKIA[0-9A-Z]{16}\b", 0),
    ("cloud secret key", r"(?i:aws_?secret_?access_?key)\s{0,5}[=:]\s{0,5}[\"']?([A-Za-z0-9/+=]{40})\b", 1),
    ("API key", r"\bAIza[0-9A-Za-z_-]{30,200}", 0),
    ("code host token", r"\bgh[pousr]_[A-Za-z0-9]{30,300}|\bgithub_pat_[A-Za-z0-9_]{30,300}|\bglpat-[A-Za-z0-9_-]{16,300}", 0),
    ("package registry token", r"\bnpm_[A-Za-z0-9]{30,200}|\bpypi-[A-Za-z0-9_-]{40,400}", 0),
    ("chat token", r"\bxox[abprs]-[A-Za-z0-9-]{10,300}", 0),
    ("payment or service key", r"\b[sr]k_live_[A-Za-z0-9]{16,300}|\bsk-[A-Za-z0-9_-]{20,300}|\bSG\.[A-Za-z0-9_-]{16,100}\.[A-Za-z0-9_-]{16,100}|\bGOCSPX-[A-Za-z0-9_-]{20,100}", 0),
    ("signed token", r"\beyJ[A-Za-z0-9_-]{15,2000}\.[A-Za-z0-9_-]{15,4000}\.", 0),
    ("credentials inside an address", r"://[^/\s:@]{1,200}:([^/\s:@]{1,300})@", 1),
    ("incoming webhook address", r"hooks\.slack\.com/services/\S{1,200}|discord(?:app)?\.com/api/webhooks/\S{1,200}", 0),
    ("assigned secret", r"(?i:(?<![A-Za-z0-9_.-])([A-Za-z0-9_.-]{0,40}(?:pass(?:word|wd)?|secret|token|api[_-]?key|private[_-]?key|access[_-]?key)[A-Za-z0-9_.-]{0,40}))[\"']?\s{0,5}[=:]\s{0,5}[\"']?([A-Za-z0-9+/=_!@#%^&*-]{8,200})", 2),
)]
ANY_SHAPE = re.compile("|".join(f"(?:{rx.pattern})" for _, rx, _g in TOKEN_SHAPES))
NOT_A_VALUE = re.compile(r"^(password|passwd|pass|secret|changeme|change[_-]?me|example|placeholder|redacted|none|null|true|false|undefined"
                         r"|your[_-].*|my[_-].*|x{3,}|\*{3,}|[a-z]+([_-][a-z]+)*)$", re.I)


def is_value(v: str) -> bool:
    """A literal that could be a real secret: not a name, not a word, not a placeholder. What it drops is counted."""
    if len(v) < 8 or NOT_A_VALUE.match(v) or not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
        return False
    if re.fullmatch(r"[A-Z][A-Z0-9_]*", v) and sum(ch.isdigit() for ch in v) < 4:      # NAME_V2 is a name; AB12CD34EF56 is not
        return False
    return True


# ---------------------------------------------------------------- reading, safely

GIT = ["git", "--no-optional-locks", "--no-pager", "-c", "core.fsmonitor=", "-c", "core.hooksPath=/dev/null",
       "-c", "log.showSignature=false", "-c", "core.quotePath=false", "-c", "protocol.allow=never"]
# git gets what it needs and nothing else: no token, no proxy, no agent socket from the caller's environment.
ENV = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "TMPDIR", "TEMP")}
ENV.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_PAGER="cat", PAGER="cat", LC_ALL="C",
           GIT_NO_LAZY_FETCH="1", GIT_ASKPASS="true", SSH_ASKPASS="true")
EOO = "--end-of-options"


def sh(repo: Path, *cmd: str) -> str | None:
    """stdout of a command, or None when it failed. None is never turned into a number."""
    if cmd and cmd[0] == "git":
        cmd = (*GIT, *cmd[1:])
    try:
        r = subprocess.run(list(cmd), cwd=repo, capture_output=True, timeout=60, env=ENV,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip("\n") if r.returncode == 0 else None


def clean(s, n: int = 200) -> str:
    """A name from the repository, made harmless: nothing invisible, no control or direction character, a bounded length."""
    s = "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") else ch for ch in str(s))
    return s if len(s) <= n else s[: n - 1] + "\u2026"


def num(out: str | None):
    return int(out) if out is not None and out.strip().isdigit() else "not read"


def lines_of(out: str | None):
    return None if out is None else [l for l in out.split("\n") if l.strip()]


def inside(repo: Path, p: Path) -> bool:
    try:
        p.resolve().relative_to(repo)
        return True
    except (ValueError, OSError):
        return False


def in_vcs_tree(path: Path) -> bool:
    """Inside a working copy of any version control system, or inside a bare git repository."""
    p = path.resolve()
    for d in [p.parent, *p.parent.parents]:
        if any((d / m).exists() for m in VCS_MARKERS) or ((d / "HEAD").is_file() and (d / "objects").is_dir() and (d / "refs").is_dir()):
            return True
    return False


def read_text(repo: Path, rel: str) -> str | None:
    """The text of a tracked file, or None when it is not read: a link, not a regular file, outside the
    repository, a file that usually holds secrets, too large, or binary."""
    p = repo / rel
    try:
        st = os.lstat(p)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_BYTES or not inside(repo, p):
            return None
        if holds_secrets(rel):
            return None
        raw = p.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="ignore")


def clean_remote(url: str) -> str:
    """Host and path only. A remote can carry user:token@ or ?token= and neither leaves this function."""
    if re.match(r"^\s*(ext|fd)::", url):                                      # a helper that runs a command: nothing of it is shown
        return "transport helper remote"
    url = re.sub(r"^(?:[A-Za-z][A-Za-z0-9+.-]*::)+", "", url.strip())          # other transport helper prefixes
    m = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*)://", url)
    if m:
        if m.group(1).lower() == "file":
            return "local path"
        url = url[m.end():]
    elif url.startswith(("/", ".", "~", "\\")) or re.match(r"^[A-Za-z]:[\\/]", url):
        return "local path"
    url = re.split(r"[?#]", url, 1)[0]
    head, sep, tail = url.partition("/")
    url = head.rsplit("@", 1)[-1] + sep + tail            # drop user and token, in the authority only
    url = re.sub(r"\.git$", "", url)
    m = re.match(r"^([^/:]+):(?!\d+(/|$))(.+)$", url)      # host:path, but not host:port/path
    return clean(f"{m.group(1)}/{m.group(3)}" if m else url)


def git_usable(repo: Path) -> tuple[bool, str]:
    """Whether git may be asked about this folder, and why not. Nothing here can make git run a program."""
    if sh(repo, "git", "rev-parse", "--is-inside-work-tree") != "true":
        return False, "not a git working tree"
    gdir = sh(repo, "git", "rev-parse", "--absolute-git-dir")
    if not gdir or not inside(repo, Path(gdir)):
        return False, "its git directory is outside the folder (a linked working tree, a submodule or a pointer): run on the main working copy"
    listing = sh(repo, "git", "config", "--show-scope", "--name-only", "--list")
    if listing is None:
        return False, "the git configuration could not be listed with its scope (git too old?)"
    names = set()
    for ln in listing.split("\n"):
        scope, _, name = ln.partition("\t")
        if scope.strip() in ("local", "worktree") and name.strip():
            names.add(name.strip().lower())
    risky = sorted(n for n in names if RISKY_GIT.match(n))
    if risky:
        return False, "the working copy's own git configuration names a program or another configuration (" + \
               ", ".join(clean(x, 40) for x in risky[:6]) + "): git was not asked"
    return True, ""


def list_files(repo: Path, is_git: bool) -> tuple[list[str], str]:
    if is_git:
        out = sh(repo, "git", "ls-files", "-z")
        if out is not None:
            return [f for f in out.split("\0") if f], "git ls-files"
    files = []
    for root, dirs, names in os.walk(repo, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            files.append(Path(root, n).relative_to(repo).as_posix())
    return files, "find . -type f"


def collect(repo: Path, since: str | None, use_git: bool = True) -> dict:
    today = dt.date.today().isoformat()
    is_git, why_not = git_usable(repo) if use_git else (False, "--no-git was given")
    files, files_cmd = list_files(repo, is_git)
    facts: list[dict] = []
    q = shlex.quote

    def add(fid, label, value, command, heuristic=False, note=""):
        d = {"id": fid, "label": clean(label), "value": clean(value) if isinstance(value, str) else value,
             "command": clean(command, 400), "date": today, "heuristic": heuristic, "origin": ORIGIN}
        if note:
            d["note"] = clean(note, 300)
        facts.append(d)

    if is_git:
        remotes = lines_of(sh(repo, "git", "remote")) or []
        rname = "origin" if "origin" in remotes else (remotes[0] if remotes and SAFE_REF.match(remotes[0]) else None)
        remote = sh(repo, "git", "config", "--get", f"remote.{rname}.url") if rname else None
        add("remote", "Remote (host and path)", clean_remote(remote) if remote else "no remote configured",
            f"git config --get remote.{rname or 'origin'}.url")
        head = sh(repo, "git", "symbolic-ref", "--short", f"refs/remotes/{rname}/HEAD") if rname else None
        branch = head.split("/", 1)[-1] if head else sh(repo, "git", "rev-parse", "--abbrev-ref", "HEAD")
        add("default_branch", "Default branch", branch or "not read", "git symbolic-ref --short refs/remotes/origin/HEAD",
            note="" if head else "the remote's HEAD is not set locally: the current branch is shown")
        add("commits", "Commits on HEAD", num(sh(repo, "git", "rev-list", "--count", "HEAD")), "git rev-list --count HEAD")
        roots = lines_of(sh(repo, "git", "rev-list", "--max-parents=0", "HEAD"))
        first = sh(repo, "git", "log", "-1", "--format=%ad", "--date=short", EOO, roots[-1]) if roots else None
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
        odd = [t for t in (tags or []) if not SAFE_REF.match(t)]
        if odd:
            add("odd_tags", "Tags whose name is not a plain reference", len(odd), "git tag",
                note="a name that begins with a dash or holds unusual characters: not used, and worth a look")
        good = [t for t in (tags or []) if SAFE_REF.match(t)]
        if good:
            ref = f"refs/tags/{good[0]}"
            tdate = sh(repo, "git", "log", "-1", "--format=%ad", "--date=short", EOO, ref)
            add("last_tag", "Last tag", f"{good[0]} ({tdate or 'date not read'})", "git tag --sort=-creatordate | head -1")
            add("commits_since_tag", "Commits since the last tag",
                num(sh(repo, "git", "rev-list", "--count", EOO, f"{ref}..HEAD")), f"git rev-list --count {q(good[0])}..HEAD")
        rb = lines_of(sh(repo, "git", "branch", "-r"))
        add("remote_branches", "Remote branches", "not read" if rb is None else len([b for b in rb if "->" not in b]),
            "git branch -r | grep -v -- '->' | wc -l")
        dirty = lines_of(sh(repo, "git", "status", "--porcelain", "--ignore-submodules=all"))
        add("uncommitted", "Files with uncommitted changes", "not read" if dirty is None else len(dirty), "git status --porcelain | wc -l")
        is_date = bool(since and re.fullmatch(r"\d{4}-\d{2}-\d{2}", since))
        since_ok = False
        if since and not is_date and (not SAFE_REF.match(since) or
                                      sh(repo, "git", "rev-parse", "--verify", "--quiet", EOO, f"{since}^{{commit}}") is None):
            add("since", "Since the reference given", "reference not found or not a plain reference: no figure produced",
                "git rev-parse --verify <reference>", note="give a tag, a commit or a date as YYYY-MM-DD")
        elif since:
            since_ok = True
            rng = [f"--since={since}", "HEAD"] if is_date else [EOO, f"{since}..HEAD"]
            shown = f"--since={since} HEAD" if is_date else f"{q(since)}..HEAD"
            add("commits_since", f"Commits since {since}", num(sh(repo, "git", "rev-list", "--count", *rng)), f"git rev-list --count {shown}")
            add("merges_since", f"Merges since {since}", num(sh(repo, "git", "rev-list", "--count", "--merges", *rng)), f"git rev-list --count --merges {shown}")
            stat_out = sh(repo, "git", "log", "--no-ext-diff", "--no-textconv", "--shortstat", "--format=", *rng)
            if stat_out is None:
                add("lines_since", f"Lines added and removed since {since}", "not read", f"git log --shortstat --format= {shown}")
            else:
                ins = sum(int(x) for x in re.findall(r"(\d+) insertion", stat_out))
                dele = sum(int(x) for x in re.findall(r"(\d+) deletion", stat_out))
                add("lines_since", f"Lines added and removed since {since}", f"+{ins} / -{dele}", f"git log --shortstat --format= {shown}")
            names = sh(repo, "git", "log", "--name-only", "--format=", *rng)
            add("files_since", f"Files touched since {since}", "not read" if names is None else len({n for n in names.split("\n") if n}),
                f"git log --name-only --format= {shown} | sort -u | grep -c .")
        weeks = 26
        act = sh(repo, "git", "log", f"--since={weeks}.weeks", "--format=%cd", "--date=format:%G-W%V")
        if act is not None:
            per = Counter(l for l in act.split("\n") if l)
            now, series = dt.date.today(), []
            for k in range(weeks - 1, -1, -1):
                iso = (now - dt.timedelta(weeks=k)).isocalendar()
                key = f"{iso[0]}-W{iso[1]:02d}"
                series.append([key, per.get(key, 0)])
            add("activity_weekly", f"Commits per week, last {weeks} weeks", sum(v for _, v in series),
                f"git log --since={weeks}.weeks --format=%cd --date=format:%G-W%V | sort | uniq -c")
            facts[-1]["series"] = series
        churn_rng = ([f"--since={since}", "HEAD"] if is_date else [EOO, f"{since}..HEAD"]) if since_ok else ["--since=90.days", "HEAD"]
        ch = sh(repo, "git", "log", "--name-only", "--format=", *churn_rng)
        if ch is not None:
            top = Counter(n for n in ch.split("\n") if n and not (set(PurePosixPath(n).parts[:-1]) & SKIP_DIRS)
                          and not re.search(r"(^|/)[^/]*(\.lock|-lock\.[a-z]+|\.sum)$", n)).most_common(10)
            if top:
                span = f"since {since}" if since_ok else "last 90 days"
                add("churn", f"Files changed most often, {span}", f"{top[0][0]} ({top[0][1]})",
                    "git log --name-only --format= <range> | sort | uniq -c | sort -rn | head")
                facts[-1]["series"] = [[clean(n), c] for n, c in top]
    else:
        add("history", "History (commits, tags, contributors)", "not read", "git rev-parse --is-inside-work-tree",
            note=f"read as a plain folder: {why_not}")

    add("files", "Files", len(files), f"{files_cmd} | wc -l")

    lines, todo, by_folder = Counter(), 0, Counter()
    shape_hits: list[dict] = []
    cov = {"scanned": 0, "binary_or_large": 0, "not_opened": 0, "links": 0, "dropped": 0, "long_lines": 0,
           "beyond_cap": 0, "capped_files": 0, "total": len(files)}
    countable = [f for f in files if not (set(PurePosixPath(f).parts[:-1]) & SKIP_DIRS)]
    countable_set = set(countable)
    for i, rel in enumerate(files):
        if i >= MAX_FILES:
            cov["beyond_cap"] = len(files) - MAX_FILES
            break
        low = rel.lower()
        if os.path.islink(repo / rel):
            cov["links"] += 1
            continue
        text = read_text(repo, rel)
        if text is None:
            cov["not_opened" if holds_secrets(rel) else "binary_or_large"] += 1
            continue
        cov["scanned"] += 1
        lang = LANG.get(PurePosixPath(low).suffix) if rel in countable_set else None
        if lang:
            lines[lang] += text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            if lang not in DOC_LANGS:
                todo += len(TODO_RX.findall(text))
                by_folder[rel.split("/")[0] if "/" in rel else "(root)"] += text.count("\n") + 1
        if not ANY_SHAPE.search(text):
            continue
        fixture, in_file = bool(FIXTURE_PATH.search(rel)), 0
        for ln, line in enumerate(text.split("\n"), 1):
            long_line = len(line) > 4000                  # a minified line: the fixed shapes only, on a bounded slice
            if long_line:
                cov["long_lines"] += 1
                line = line[:100_000]
            for kind, rx, grp in TOKEN_SHAPES:
                if long_line and kind == "assigned secret":
                    continue
                for m in rx.finditer(line):
                    val = m.group(grp)
                    if kind in ("assigned secret", "credentials inside an address") and not is_value(val):
                        cov["dropped"] += 1
                        continue
                    if in_file >= MAX_HITS_FILE or len(shape_hits) >= MAX_HITS:
                        in_file += 1
                        break
                    hit = {"kind": kind, "path": clean(rel), "line": ln, "length": len(val), "fixture_path": fixture}
                    if kind == "assigned secret":
                        hit["variable"] = clean(m.group(1), 60)
                    shape_hits.append(hit)                 # never the value
                    in_file += 1
                    break
        if in_file > MAX_HITS_FILE:
            cov["capped_files"] += 1
    shape_hits.sort(key=lambda h: (h["fixture_path"], h["path"], h["line"]))    # what is not a fixture comes first
    code = {k: v for k, v in lines.items() if k not in DOC_LANGS}
    wc = "git ls-files -z | xargs -0 wc -l"
    add("lines_code", "Lines of code", sum(code.values()), wc, heuristic=True,
        note="source extensions only; vendored and build folders left out")
    top = ", ".join(f"{k} {round(100 * v / max(1, sum(code.values())))}%" for k, v in Counter(code).most_common(5))
    add("languages", "Languages by share of code lines", top or "none found", wc, heuristic=True, note="grouped by file extension")
    if code:
        facts[-1]["series"] = [[k, v] for k, v in Counter(code).most_common(8)]
    if by_folder:
        head = by_folder.most_common(10)
        rest = sum(by_folder.values()) - sum(v for _, v in head)
        add("code_by_folder", "Lines of code by top-level folder", f"{len(by_folder)} folders", wc, heuristic=True)
        facts[-1]["series"] = [[clean(k), v] for k, v in head] + ([["other", rest]] if rest else [])
    add("lines_docs", "Lines of documentation and configuration", sum(v for k, v in lines.items() if k in DOC_LANGS),
        "git ls-files -z '*.md' '*.mdx' '*.yml' '*.yaml' '*.json' '*.toml' | xargs -0 wc -l", heuristic=True)
    add("test_files", "Test files", len([f for f in countable if TEST_RX.search(f.lower())]),
        f"git ls-files | grep -Eic {q(TEST_PATTERN)}", heuristic=True)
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
        add("migrations", "Migration files", len(mig), f"git ls-files | grep -Eic {q(MIGRATION_RX)}", heuristic=True)
    for cat, label in (("ci", "Pipeline definitions"), ("containers", "Container and compose files"),
                       ("infrastructure", "Infrastructure definition files")):
        add(f"{cat}_files", label, sum(d["count"] for d in detected.get(cat, [])),
            f"repo_facts.py: marker files listed under detected.{cat}", heuristic=True)

    rel_ = {d["what"] for d in detected.get("release", [])}
    if "Release tool configuration" in rel_:
        writer = "a release tool configured in the repository"
    elif "Changelog file" in rel_:
        writer = "a changelog file exists, no release tool found: writer to confirm"
    else:
        writer = "no changelog file and no release tool found"
    add("changelog_writer", "Changelog writer", writer, "repo_facts.py: marker files listed under detected.release", heuristic=True)

    if is_git:                                            # the last commit on each line, so the line itself is never opened
        for h in shape_hits[:40]:
            out = sh(repo, "git", "blame", "--no-textconv", "--porcelain", "-L", f"{h['line']},{h['line']}", "HEAD", "--", h["path"])
            m = re.match(r"^([0-9a-f]{40})", out or "")
            t = re.search(r"^committer-time (\d+)", out or "", re.M)
            if m:
                h["last_commit"] = m.group(1)[:10] + (f" ({dt.date.fromtimestamp(int(t.group(1))).isoformat()})" if t else "")
    security = candidates(repo, files, detected, shape_hits, is_git, why_not, cov)
    add("security_candidates", "Security candidates to read (detail kept out of the repository)",
        len([c for c in security if c["result"] == "flag"]),
        "repo_facts.py: mechanical checks, see references/security-review.md", heuristic=True,
        note=f"{len([c for c in security if c['result'] == 'not read'])} checks not read; a candidate is not a finding until placed")

    return {"repository": clean(repo.name), "generated": today, "since": clean(since) if since else None,
            "facts": facts, "detected": detected, "security": security}


# ---------------------------------------------------------------- security candidates (restricted: never saved in a repository)

LOCKS = {"package.json": ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock", "npm-shrinkwrap.json"),
         "cargo.toml": ("cargo.lock",), "go.mod": ("go.sum",), "gemfile": ("gemfile.lock",),
         "composer.json": ("composer.lock",), "pipfile": ("pipfile.lock",),
         "pyproject.toml": ("poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock", "requirements.txt")}


def candidates(repo: Path, files: list[str], detected: dict, shape_hits: list[dict], is_git: bool,
               why_not: str, cov: dict) -> list[dict]:
    low = {f.lower(): f for f in files}
    out: list[dict] = []

    def c(cid, area, check, hits, note="", result=None, unread=()):
        res = result or ("flag" if hits else ("not read" if unread else "ok"))
        out.append({"id": cid, "area": area, "check": check, "result": res, "count": len(hits),
                    "evidence": [clean(h) if isinstance(h, str) else h for h in hits],     # all of them: none has to be found by hand
                    "not_read": [clean(u) for u in unread], "note": note})

    if not is_git and "configuration names" in why_not:
        c("git-config", "Infrastructure", "The working copy's git configuration names a program", [why_not],
          "git was not asked: find out who wrote that configuration before trusting this working copy")
    c("secret-files", "Secrets", "Files that usually hold secrets, tracked",
      [f for f in files if holds_secrets(f)],
      "not opened by this script and not to be opened by the agent: the owner says what each holds; anything real is rotated, then removed from the history")
    c("secret-shapes", "Secrets", "Shapes of keys and tokens in tracked text", shape_hits,
      "masked: kind, path, line, variable, length, fixture path, last commit on the line. Placed from this descriptor: "
      "the line is not opened and the value is never quoted. Whether it is live is asked of the owner")
    c("secret-coverage", "Secrets", "What the shape scan did not cover", [], result="not read",
      note=f"{cov['scanned']} of {cov['total']} tracked files scanned for shapes; not scanned: {cov['not_opened']} secret-like files (never opened), "
           f"{cov['binary_or_large']} binary or over 1 MB, {cov['links']} links, {cov['beyond_cap']} beyond the {MAX_FILES}-file limit. "
           f"{cov['long_lines']} lines over 4,000 characters were tested for fixed shapes only. "
           f"{cov['dropped']} assignments were not flagged because the value looked like a name, a word or a placeholder, or had no digit. "
           f"{cov['capped_files']} files reached the limit of {MAX_HITS_FILE} descriptors each"
           + (f"; the list stopped at {MAX_HITS} descriptors" if len(shape_hits) >= MAX_HITS else "")
           + ". The history was not scanned: a secret removed from the tree can still be in it, and only a scanner at the host can say")
    if is_git:
        ign = sh(repo, "git", "check-ignore", "-q", EOO, ".env")
        c("env-ignored", "Secrets", "A local environment file would be ignored by version control",
          [] if ign is not None else [".gitignore has no rule for .env"], "one accidental commit away otherwise")
    no_lock = []
    for lf, orig in low.items():
        name = PurePosixPath(lf).name
        if name in LOCKS:
            here = PurePosixPath(lf).parent
            if not any((str(d / lk) if str(d) != "." else lk) in low for d in [here, *here.parents] for lk in LOCKS[name]):
                no_lock.append(orig)
    c("lock-files", "Dependencies", "Manifests with no lock file beside or above them", no_lock,
      "normal for a library, a gap for anything deployed: installs are not reproducible")
    movable, outside, unread = [], [], []
    for d in detected.get("ci", []):
        for f in d["files"]:
            text = read_text(repo, f)
            if text is None:
                unread.append(f)
                continue
            n = len([m for m in re.findall(r"uses:\s*([^\s@#]+)@([^\s#]+)", text) if not m[0].startswith("./") and not re.fullmatch(r"[0-9a-f]{40}", m[1])])
            n += len([m for m in re.findall(r"^\s*image:\s*[\"']?([^\s\"'#]+)", text, re.M) if "@sha256:" not in m])
            if n:
                movable.append(f"{f} ({n})")
            if re.search(r"pull_request_target|workflow_run", text):
                outside.append(f)
    c("pipeline-refs", "Dependencies", "Pipeline steps or images referenced by a movable tag", movable,
      "whoever controls the tag controls the step: pin to an immutable reference", unread=unread)
    c("pipeline-events", "Delivery", "Pipeline events that can run with secrets on an outside contribution", outside,
      "to verify: what the job checks out and which secrets it can reach", unread=unread)
    latest, rootuser, unread = [], [], []
    for d in detected.get("containers", []):
        if d["what"] != "Container image definition":
            continue
        for f in d["files"]:
            text = read_text(repo, f)
            if text is None:
                unread.append(f)
                continue
            froms = re.findall(r"^\s*FROM\s+(?:--\S+\s+)*(\S+)", text, re.M | re.I)
            if any(("@sha256:" not in x) and (":" not in x.split("/")[-1] or x.endswith(":latest")) and x.lower() != "scratch" for x in froms):
                latest.append(f)
            if froms and not re.search(r"^\s*USER\s+(?!root\b|0\b)\S+", text, re.M | re.I):
                rootuser.append(f)
    c("image-tags", "Dependencies", "Base images with no tag or with latest", latest, "the build changes when the image does", unread=unread)
    c("image-user", "Infrastructure", "Container images with no unprivileged user declared", rootuser,
      "runs as root unless the platform sets a user: to verify", unread=unread)
    have = {d["what"] for cat in ("conventions", "signals") for d in detected.get(cat, [])}
    for cid, area, what, label, note in (
        ("policy", "Detection and response", "Security policy", "A security policy with a contact for reports", "an outsider who finds a problem has nowhere to send it"),
        ("owners", "Access and identity", "Code owners", "Code owners declared", "review is not routed to who knows the area"),
        ("updates", "Dependencies", "Dependency updates", "A dependency update tool configured", "known vulnerabilities wait for someone to notice"),
        ("scanning", "Detection and response", "Code or secret scanning", "Code or secret scanning configured in the repository",
         "may be switched on at the host instead: to verify there")):
        c(cid, area, label, [] if what in have else ["not found in the repository"], note)
    return out


# ---------------------------------------------------------------- model skeleton

def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:80] or "root"


def compose_services(text: str) -> list[str]:
    """Top-level service names of a compose file, without a YAML parser."""
    out, inside_, indent = [], False, None
    for line in text.split("\n"):
        if re.match(r"^services:\s*(#.*)?$", line):
            inside_ = True
            continue
        if inside_:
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
    name = clean(repo.name)

    def node(nid, label, kind, views, source, group="", note=""):
        source = clean(source)
        if nid in nodes:                                  # same thing declared in a second file: one node, both sources
            if source not in nodes[nid]["source"].split(", "):
                nodes[nid]["source"] += ", " + source
            return
        nodes[nid] = {"id": nid, "label": clean(label, 120), "kind": kind, "views": views, "group": clean(group, 80),
                      "level": "declared", "state": "", "source": source, "verified": today,
                      "note": note, "origin": ORIGIN}

    def edge(a, b, kind, views, source):
        edges.setdefault((a, b, kind), {"from": a, "to": b, "kind": kind, "views": views, "label": "",
                                         "level": "declared", "source": clean(source), "verified": today, "origin": ORIGIN})

    rid = f"repo:{slug(repo.name)}"
    node(rid, name, "repository", ["code", "delivery"], ".")
    for d in det.get("manifests", []):
        if d["what"] == "Make targets":
            continue
        for f in d["files"]:
            folder = str(PurePosixPath(f).parent)
            pid = f"pkg:{slug(folder)}"
            node(pid, name if folder == "." else folder, "package", ["code"], f, note=d["what"])
            edge(rid, pid, "contains", ["code"], f)
    for d in det.get("ci", []):
        for f in d["files"]:
            pid = f"pipeline:{slug(f)}"
            node(pid, PurePosixPath(f).name, "pipeline", ["delivery"], f, note=d["what"])
            edge(rid, pid, "builds", ["delivery"], f)
    for d in det.get("containers", []):
        for f in d["files"]:
            if d["what"] == "Compose file":
                for n in compose_services(read_text(repo, f) or ""):
                    node(f"svc:{slug(n)}", n, "service", ["runtime", "network", "data"], f, group=PurePosixPath(f).name)
            else:
                folder = str(PurePosixPath(f).parent)
                node(f"image:{slug(f)}", "image " + (name if folder == "." else folder), "service",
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
    return {"product": name, "generated": today,
            "sources_read": [{"resource": "repository working tree", "reached_by": "local files and git", "date": today}],
            "sources_not_read": [{"resource": "running platforms", "why": "this script reads the repository only",
                                  "would_need": "a connector, a command-line tool or an API for each platform"}],
            "nodes": list(nodes.values()), "edges": list(edges.values()),
            "units": [], "drift": []}


def merge_model(old, new: dict) -> dict:
    """Keep everything a person or an earlier run wrote; refresh only what this pass can vouch for."""
    if not isinstance(old, dict):
        return new
    if old.get("external"):
        sys.exit("--model: that file is an external model. The full model is kept beside the internal dossier: give that path")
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
    for k in ("units", "drift", "sources_not_read", "product"):
        out.setdefault(k, new[k])
    return out


def merge_facts(old, new: dict) -> dict:
    """Figures this script did not produce (from the host, the tracker, a person) stay as they are."""
    if not isinstance(old, dict):
        return new
    if old.get("external"):
        sys.exit("--json: that file is an external copy. The full figures are kept beside the internal dossier: give that path")
    kept = [f for f in old.get("facts", []) if isinstance(f, dict) and f.get("origin") != ORIGIN]
    mine = {f["id"] for f in new["facts"]}
    new["facts"] = new["facts"] + [f for f in kept if f.get("id") not in mine]
    return new


def out_path(repo: Path, given: str, what: str) -> Path:
    """Where an output goes. Relative paths stay inside the repository; nothing is written through a link."""
    p = Path(given).expanduser()
    if not p.is_absolute():
        p = repo / p
        if not inside(repo, p.parent) or not inside(repo, p):
            sys.exit(f"{what}: the path resolves outside the repository (a link on the way?): nothing written")
    if p.is_symlink():
        sys.exit(f"{what}: the path is a symbolic link: nothing written")
    return p


def load_json(p: Path):
    """An existing output to merge into, or None. A path that exists and is not a regular file stops the run."""
    if not p.is_file():
        sys.exit("the output path exists and is not a regular file: nothing written")
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError, RecursionError, MemoryError):
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--since", help="tag, commit or YYYY-MM-DD")
    ap.add_argument("--json", dest="json_out", help="write or merge the figures into this file")
    ap.add_argument("--model", help="write or merge the system model skeleton")
    ap.add_argument("--no-git", action="store_true", help="never call git")
    ap.add_argument("--security-out", help="write the security candidates to a file outside any repository")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if not repo.is_dir():
        sys.exit("not a folder: " + clean(repo))
    sec_path = None
    if a.security_out:
        sec_path = Path(a.security_out).expanduser()
        if sec_path.is_symlink() or inside(repo, sec_path) or in_vcs_tree(sec_path):
            sys.exit("--security-out must point outside every repository and not at a link: candidate detail is never kept in one")
    json_path = out_path(repo, a.json_out, "--json") if a.json_out else None
    model_path = out_path(repo, a.model, "--model") if a.model else None

    data = collect(repo, a.since, use_git=not a.no_git)
    security = data.pop("security")

    w = max(len(f["label"]) for f in data["facts"])
    v = min(46, max(len(str(f["value"])) for f in data["facts"]))
    print(f"{data['repository']}, {data['generated']}\n")
    for f in data["facts"]:
        mark = "~" if f["heuristic"] else " "
        print(clean(f"{f['label']:<{w}} {mark} {str(f['value']):<{v}}  {f['command']}", 600))
    print("\n~ estimate: depends on naming patterns or file extensions\n\nDetected:")
    for cat, items in data["detected"].items():
        print(clean(f"  {cat}: " + "; ".join(f"{d['what']} ({d['count']})" for d in items), 600))
    missing = [c for c in MARKERS if c not in data["detected"]]
    if missing:
        print("  nothing found for: " + ", ".join(missing))
    print("\nSecurity candidates (to be placed by the review; detail is never written into a repository):")
    for c in security:
        mark = {"flag": "!", "ok": " ", "not read": "?"}[c["result"]]
        tail = str(c["count"]) if c["result"] == "flag" else ("not read" if c["result"] == "not read" else "none found")
        print(clean(f"  {mark} {c['area']:<24} {c['check']}: {tail}", 400))
        for ev in c["evidence"][:SHOWN] if c["result"] == "flag" else []:
            if isinstance(ev, dict):
                ev = (f"{ev['path']}:{ev['line']}  {ev['kind']}" + (f", variable {ev['variable']}" if ev.get("variable") else "")
                      + f", {ev['length']} characters" + (", fixture path" if ev.get("fixture_path") else "")
                      + (f", last commit {ev['last_commit']}" if ev.get("last_commit") else ""))
            print(clean(f"      {ev}", 400))
        if c["result"] == "flag" and c["count"] > SHOWN:
            print(f"      ... and {c['count'] - SHOWN} more, all of them in --security-out")
        for u in c["not_read"][:SHOWN]:
            print(clean(f"      not read: {u}", 400))
        if c["result"] == "not read" and c["note"]:
            print(clean(f"      {c['note']}", 600))
    print("  'none found' means the pattern did not match where the script looked, not that the area is clean.")

    if model_path:
        new = skeleton(repo, data)
        if model_path.exists():
            new = merge_model(load_json(model_path), new)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n")
        print(f"\nmodel written to {clean(model_path)}: {len(new['nodes'])} nodes, {len(new['edges'])} edges; "
              "this pass adds only what the repository declares")
    if json_path:
        saved = dict(data, detected={c: [dict(d, files=[clean(x) for x in d["files"][:SHOWN]]) for d in items]
                                     for c, items in data["detected"].items()})
        if json_path.exists():
            saved = merge_facts(load_json(json_path), saved)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
        print(f"figures written to {clean(json_path)}: {len(saved['facts'])} ({len(saved['facts']) - len(data['facts'])} kept from other sources)")
    if sec_path:
        sec_path.parent.mkdir(parents=True, exist_ok=True)
        sec_path.write_text(json.dumps({"repository": data["repository"], "generated": data["generated"], "candidates": security},
                                       indent=2, ensure_ascii=False) + "\n")
        print(f"candidates written to {clean(sec_path)}: delete the file once they are placed")


if __name__ == "__main__":
    main()
