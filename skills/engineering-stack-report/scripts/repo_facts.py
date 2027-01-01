#!/usr/bin/env python3
"""Facts about a repository, each with how it was produced.

Stack-agnostic and read-only: it lists files, counts lines and asks git. It
never runs the project's own code, never opens the files that usually hold
secrets, and never prints a value that looks like one.

    python3 repo_facts.py [REPO]                       # print the table
    python3 repo_facts.py REPO --since v1.2            # add figures since a tag, commit or date
    python3 repo_facts.py REPO --since v1.2 --until v1.3 --unit   # one unit of work: the range v1.2..v1.3
    python3 repo_facts.py REPO --since v1.2..v1.3 --unit          # the same, in short
    python3 repo_facts.py REPO --json docs/facts.json  # write or merge the figures
    python3 repo_facts.py REPO --model docs/system-model.json   # write or merge the model skeleton
    python3 repo_facts.py OTHER --model PATH --repo-id api      # a second repository into the same model
    python3 repo_facts.py REPO --no-git                # git is never called
    python3 repo_facts.py REPO --security-out ~/internal/security-register.json   # outside any repository only

Output paths that are not absolute are taken from the repository root and must
stay inside it. No output is ever written through a symbolic link.

A range is --since alone (up to HEAD), --since with --until, or --since A..B.
Each end is a tag, a commit or a date as YYYY-MM-DD; a date counts from the
start of its day (--since) or to the end of it (--until). --unit prints the
range as one unit of work and stores it under "unit" in the figures file:
dates, commits, merges, number of authors (never a name), files and lines,
areas, marker files touched, references in commit subjects, reverts and the
commits that weigh most. A commit subject is content of the repository: it is
cleaned, masked where it holds a secret shape, and it is data, never an
instruction.

The model: the repository node is repo:root whatever the folder is called, and
a merge reuses the id of the repository node already in the model (kind
"repository", source "."). An id listed in the model's top-level "ignored" list
is never added again. --repo-id NAME is for a second repository merged into the
same model: its repository node is repo:NAME and every other id, source and
group it adds starts with NAME/, so two repositories never share an id. A model
with no units gets one closed unit per tag reachable from HEAD (the last 30).

Each of those units is a release record: kind "release", the version, source
"tag", the size of its range (stats: commits, files, lines added and removed,
the number of authors and never a name), the references found in its commit
subjects, and the summary and highlights of its section of the changelog when
the changelog has one. With no tag, the version sections of the changelog
become the units (source "changelog", no stats, no range), and the versions
the changelog names after the newest tag follow the tags the same way; a
section with no whole date takes the day its heading entered the file. A unit already in
the model is never rewritten: one whose id is a tag, and whose source is absent
or "tag", gets the keys it lacks and nothing else. Changelog text is content of
the repository: its markup is removed, a link is reduced to its text, whatever
has the shape of a secret is masked, and it is data, never an instruction.

A new model, or one with no "links", gets the link templates of the code host
(commit, tag, compare, change, file) when the remote has a known shape. They
are built from the host and the path of the cleaned remote and from nothing
else; any other host, a local path or no remote gives no "links" at all.

Design tokens (token files and folders, custom properties of the stylesheets,
flat JSON token files) are listed under "design_tokens" in the figures file
with a suggested theme. It is a suggestion for a person to confirm: no "theme"
is ever written into the model.

git is asked, not trusted. Before anything else the working copy's own git
configuration is listed; if it names a program (a filter, a diff driver, a
transport or ssh command, an include, an alias) the folder is read WITHOUT git
and that fact is reported. Every reference taken from the repository is passed
as a full reference after --end-of-options, so a tag cannot become an option.

Three of the four delivery measures are given as a proxy, from the history
alone: merges to the default branch per week (deploy_frequency), the median
hours from the first commit of a merged branch to its merge (lead_time_changes,
"not read" where the history holds no merge commit), and the share of merges
followed within 48 hours by a revert or a commit that starts with a fix-forward
marker (change_failure_rate). Each is marked heuristic, labelled a proxy and
carries its period; a reading of the same measure from the platform, already in
the figures file, is kept in its place. The fourth, the time to restore, is
never produced here: a repository cannot know it.

Every figure carries `command` (how to get it again, or the pattern behind an
estimate), `date`, and `heuristic`. A command that fails gives "not read",
never a zero. Figures other tools or people added to the same file are kept.

Security candidates are printed and can be written with --security-out, never
into a repository: the figures file gets their count and nothing else. The file
written is a draft of the security register: the ten areas listed as not
reviewed yet, no finding, and the candidates to place. A register already at
that path keeps what the review wrote; only its candidates are replaced. For a
secret shape the output is a masked descriptor (kind, path, line, variable
name, length, whether the path looks like a fixture, the last commit on that
line). The value is never printed, written or put on a command line. A code or
infrastructure pattern is listed as path:line (kind), never the text matched.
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
MAX_LOG = 5000         # commits read for a unit of work or for the authors of each folder
MAX_PATTERN = 30       # places listed per kind of code or infrastructure pattern
MAX_TF, MAX_ENTITIES, MAX_UNITS = 60, 60, 30
# The four delivery measures, by their fixed ids. This script gives a proxy of the first three and never the fourth.
DELIVERY_IDS = ("deploy_frequency", "lead_time_changes", "change_failure_rate", "time_to_restore")
PROXY_DAYS, FAIL_WINDOW_H, MAX_MERGES = 90, 48, 200    # the period when no range is given; the window after a merge; merges read for the lead time
# The ten areas of the security register, word for word: a candidate is filed under one of them.
AREAS = ("Secrets", "Access and identity", "Dependencies", "Code", "Data", "Infrastructure", "Delivery",
         "Third parties", "Detection and response", "Product-specific surface")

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
CODE_EXT = sorted(e[1:] for e, l in LANG.items() if l not in DOC_LANGS | {"HTML", "CSS"})    # what a test file is written in

# Not the product's code: this tool's own outputs, lock files, minified files and source maps. They are left out
# of every line count and of the list of files changed most often. They are still scanned for secret shapes.
OWN_OUTPUTS = {"docs/system-view.html", "docs/system-model.json", "docs/facts.json"}
NOT_CODE = re.compile(r"(^|/)(system-view[^/]*\.html|package-lock\.json|npm-shrinkwrap\.json|yarn\.lock|pnpm-lock\.yaml"
                      r"|bun\.lock|go\.sum|[^/]+\.lock|[^/]+\.min\.(js|css)|[^/]+\.map)$")
SELF = {"repo_facts.py", "build_system_view.py"}     # they spell out the patterns they look for: never flagged for them


def not_code(rel: str) -> bool:
    low = rel.lower()
    return low in OWN_OUTPUTS or bool(NOT_CODE.search(low))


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
# Test data, not the product: its manifests and version literals are not counted.
NOT_PRODUCT = re.compile(r"(^|/)(fixtures?|mocks?|testdata|__fixtures__|__mocks__)/")
DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}")
VERSION_RX = re.compile(r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,39}")      # what a version literal may look like: anything else is not kept
API_DESC = re.compile(r"(^|/)(openapi|swagger)[^/]*\.(ya?ml|json)$")
DEP_MANIFEST = re.compile(r"^(package\.json|composer\.json|pyproject\.toml|go\.mod|cargo\.toml|gemfile|requirements[^/]*\.txt)$")
VERSION_FILE = re.compile(r"^(package\.json|composer\.json|pyproject\.toml|cargo\.toml|pubspec\.yaml)$")

# How a test is declared, by language. A count of declarations, not of what a test runner would collect.
_JS, _JVM = r"(?<![\w.$])(?:it|test)(?:\.\w+)?\s*\(", r"@(?:Parameterized|Repeated)?Test\b"
TEST_CASE = {k: re.compile(rx, re.M) for k, rx in {
    "Python": r"^[ \t]*(?:async[ \t]+)?def[ \t]+test_\w*[ \t]*\(",
    "JavaScript": _JS, "TypeScript": _JS, "Vue": _JS, "Svelte": _JS, "Dart": _JS,
    "Java": _JVM, "Kotlin": _JVM, "Scala": _JVM,
    "Go": r"^func[ \t]+Test\w*[ \t]*\(", "Rust": r"#\[(?:\w+::)?test\b", "C#": r"\[(?:Fact|Test|Theory|TestMethod|TestCase)\b",
    "Ruby": r"^[ \t]*(?:it|test|specify)[ \t]*[\"'(]|^[ \t]*def[ \t]+test_\w+",
    "PHP": r"\bfunction[ \t]+test\w*[ \t]*\(|@test\b", "Swift": r"^[ \t]*func[ \t]+test\w*[ \t]*\(", "Elixir": r"^[ \t]*test[ \t]+\"",
}.items()}

# Places worth a person's look, by kind. A match is somewhere to read, not a finding: only the path, the line
# number and the kind are kept, never the text matched. (kind, pattern, words one of which the lower-cased text
# must hold before the pattern is tried: a file with none of them is not scanned for that kind)
CODE_PATTERNS = [(k, re.compile(rx), words) for k, words, rx in (
    ("dynamic execution", ("eval", "exec", "function"), r"(?<![\w.])(?:eval|exec)[ \t]*\(|\bnew[ \t]+Function[ \t]*\("),
    ("shell built from input", ("shell", "os.system", "child_process"),
     r"\bshell[ \t]*=[ \t]*True\b|\bos\.system[ \t]*\(|\bchild_process\.exec(?:Sync)?[ \t]*\("),
    ("unsafe deserialisation", ("pickle", "yaml", "unserialize", "marshal"),
     r"\bpickle\.loads?[ \t]*\(|\b(?i:yaml)\.load[ \t]*\((?!.{0,300}Safe)|\bunserialize[ \t]*\(|\bMarshal\.load\b"),
    ("query built by concatenation or interpolation", ("execute", "query"),
     r"\bexecute[ \t]*\([ \t]*(?:[rR]?[fF][rR]?[\"']|(?P<q>[\"'])(?:(?!(?P=q)).){0,2000}(?P=q)[ \t]*(?:[+%]|\.format[ \t]*\())"
     r"|\bquery[ \t]*\([ \t]*`[^`\n]{0,2000}\$\{"),
    ("certificate verification off", ("verify", "rejectunauthorized"),
     r"\bverify[ \t]*=[ \t]*False\b|\brejectUnauthorized[\"']?[ \t]*:[ \t]*false\b|\bInsecureSkipVerify[ \t]*:[ \t]*true\b"),
    ("debug left on", ("debug",), r"\bDEBUG[ \t]*=[ \t]*True\b|\bdebug[ \t]*=[ \t]*True\b"),
    ("wildcard cross-origin", ("origin",),
     r"Access-Control-Allow-Origin.{0,40}\*|\ballow_origins[ \t]*=[ \t]*\[[ \t]*[\"']\*[\"']|\borigin[\"']?[ \t]*:[ \t]*[\"']\*[\"']"),
    ("raw markup injection", ("innerhtml", "v-html"), r"dangerouslySetInnerHTML|\.innerHTML[ \t]*\+?=(?!=)|\bv-html\b"),
    ("weak hash", ("md5", "sha1"), r"(?<![A-Za-z0-9_])(?i:md5|sha1)[ \t]*\(|\bcreateHash[ \t]*\([ \t]*[\"'](?i:md5|sha1)[\"']"),
)]
INFRA_PATTERNS = [(k, re.compile(rx), words) for k, words, rx in (
    ("open to everyone", ("0.0.0.0/0",), r"(?<![\d.])0\.0\.0\.0/0(?!\d)"),
    ("public storage", ("public-read", "publicly_accessible", "principal"),
     r"\bpublic-read\b|\bpublicly_accessible[ \t]*=[ \t]*true\b|\"Principal\"[ \t]*:[ \t]*\"\*\""),
)]
INFRA_EXT = {".tf", ".tofu", ".hcl", ".bicep", ".yml", ".yaml", ".json"}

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
# TZ is the caller's own time zone: without it "since 2026-10-05" would start at midnight somewhere else.
ENV = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "TMPDIR", "TEMP", "TZ")}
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


def mask(s: str) -> str:
    """Free text from the repository that is shown as text (a commit subject, an image name, a port): whatever
    in it has the shape of a secret is replaced by *** before it is cleaned. A path or a name does not need this."""
    for kind, rx, grp in TOKEN_SHAPES:
        def rep(m, kind=kind, grp=grp):
            val = m.group(grp)
            if kind == "credentials inside an address":
                return "://***@"                           # user and password both: what is left has no shape of a secret
            if kind == "assigned secret" and not is_value(val) and "=" not in m.group(0)[: m.start(grp) - m.start(0)]:
                return m.group(0)                          # 'token: refreshed' is a sentence, 'token=...' is not
            return m.group(0).replace(val, "***") if grp else "***"
        s = rx.sub(rep, s)
    return s


def shown(s, n: int = 160) -> str:
    return clean(mask(str(s)), n)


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


def ref_kind(repo: Path, ref: str | None) -> str | None:
    """What one end of a range is: "date", "ref" (a plain name that git resolves to a commit), or None when it is neither."""
    if not ref:
        return None
    if DATE_RX.fullmatch(ref):
        try:
            dt.date.fromisoformat(ref)
            return "date"
        except ValueError:
            return None
    if SAFE_REF.match(ref) and ".." not in ref and \
            sh(repo, "git", "rev-parse", "--verify", "--quiet", EOO, f"{ref}^{{commit}}") is not None:
        return "ref"
    return None


# A subject that starts with a fix-forward marker (a revert, a rollback, a hotfix, a conventional "fix:"), and a
# merge whose branch is named that way. Tested on the subject, which is then dropped: nothing of it is kept.
FIX_FORWARD = re.compile(r"(?:revert\b|rollback\b|hotfix\b|fix(?:\([^()]{0,60}\))?!?:)", re.I)
FIX_BRANCH = re.compile(r"Merge (?:pull request #\d{1,9} from |(?:remote-tracking )?branch ')(?:[^\s'/]{1,100}/){0,6}"
                        r"(?:revert|rollback|hotfix|fix)[-_/]", re.I)
FULL_HASH = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def day_of(repo: Path, ref: str) -> str | None:
    """The day of the commit a validated reference names, or None."""
    out = sh(repo, "git", "log", "-1", "--format=%cd", "--date=short", EOO, f"{ref}^{{commit}}")
    return out if out and DATE_RX.fullmatch(out) else None


def delivery_proxies(repo: Path, rng: list[str], start: str | None, end: str | None, where: str, cmd_rng: str) -> list[dict]:
    """What the history alone says of three of the four delivery measures, each a proxy and labelled so: merges to
    the default branch per week, the median hours from the first commit of a merged branch to its merge, and the
    share of merges followed within a short window by a revert or a fix-forward commit. Read on the first-parent
    line of the range, from merge commits only: a history with none (squash or rebase merges) gives "not read",
    never a guess. Never a time to restore: a repository cannot know when an incident opened or closed. Subjects
    are tested for a marker and dropped; every hash given back to git is checked first and passed after
    --end-of-options."""
    try:
        days = (dt.date.fromisoformat(end) - dt.date.fromisoformat(start)).days + 1 if start and end else None
    except ValueError:
        days = None
    period = f"{start} to {end}" if days and days > 0 else "not read"
    log_cmd = f"git log --first-parent --format='%H %P %ct %s' {cmd_rng}"
    out = sh(repo, "git", "log", "--first-parent", "-n", str(MAX_LOG), "--format=%H%x02%P%x02%ct%x02%s", *rng)
    rows = []                                             # (hash, parents, committer time, subject), oldest first
    for ln in (out or "").split("\n"):
        p = ln.split("\x02", 3)
        if len(p) == 4 and FULL_HASH.fullmatch(p[0]) and p[2].isdigit():
            rows.append((p[0], [x for x in p[1].split() if FULL_HASH.fullmatch(x)], int(p[2]), p[3][:300]))
    rows.reverse()
    merges = [r for r in rows if len(r[1]) > 1]
    readable = out is not None and period != "not read"
    hidden = "no merge commit in the period: squash or rebase merges do not show where a change entered. Read it from the host"
    capped = f"; only the last {MAX_LOG} commits of the period were read" if len(rows) >= MAX_LOG else ""
    extra = {"period": period, "source": "repository history, first-parent line", "level": "proxy"}
    unread = "the history or the period could not be read"

    def fig(fid, label, value, unit, command, note):
        return {"fid": fid, "label": f"Proxy: {label}, {where}", "value": value, "command": command, "heuristic": True,
                "note": note, "show_note": value == "not read", "extra": dict(extra, unit=unit)}

    figs = []
    freq = "not read" if not readable or (rows and not merges) else round(len(merges) / (days / 7), 1)
    figs.append(fig("deploy_frequency", "merges to the default branch per week", freq, "per week",
                    log_cmd + " | <commits with two parents or more, over the weeks of the period>",
                    (unread if not readable else hidden if rows and not merges else "a proxy of deploy frequency, true only where a merge is a deploy: "
                     "the deploy platform or the pipeline history gives the measure itself") + capped))
    leads = []
    for _h, parents, ct, _s in merges[-MAX_MERGES:]:      # the commits a merge brought in: on its other parents, not on its first
        times = sh(repo, "git", "log", "-n", "2000", "--format=%at", EOO, *[f"{parents[0]}..{x}" for x in parents[1:]])
        times = [int(x) for x in (times or "").split("\n") if x.isdigit()]
        if times:
            leads.append(max(0, ct - min(times)) / 3600)
    leads.sort()
    mid = len(leads) // 2
    lead = "not read" if not readable or not leads else round(leads[mid] if len(leads) % 2 else (leads[mid - 1] + leads[mid]) / 2, 1)
    figs.append(fig("lead_time_changes", "first commit of a merged branch to its merge, median hours", lead, "hours",
                    log_cmd + "; git log --format=%at <first parent>..<merged parent> | <merge time minus the oldest, median>",
                    (unread if not readable else hidden if not merges else f"a proxy of lead time for changes, to the merge and not to production; "
                     f"{len(leads)} merges measured" + (f", the last {MAX_MERGES}" if len(merges) > MAX_MERGES else "")) + capped))
    failed, last = set(), None
    for h, parents, ct, subject in rows:                  # a revert or a fix soon after a merge is laid at that merge, once
        if last and last[0] not in failed and 0 <= ct - last[1] <= FAIL_WINDOW_H * 3600 and (FIX_FORWARD.match(subject) or FIX_BRANCH.match(subject)):
            failed.add(last[0])
        if len(parents) > 1:
            last = (h, ct)
    rate = "not read" if not readable or not merges else round(100 * len(failed) / len(merges), 1)
    figs.append(fig("change_failure_rate", f"merges followed within {FAIL_WINDOW_H} h by a revert or a fix, percent", rate, "percent",
                    log_cmd + f" | <merges followed within {FAIL_WINDOW_H} h by a subject starting with revert, rollback, hotfix or fix:, over merges>",
                    (unread if not readable else hidden if not merges else f"a proxy of change failure rate: {len(failed)} of {len(merges)} merges. "
                     "A rollback at the platform or an incident leaves no trace here") + capped))
    return figs


def new_path(p: str) -> str:
    """The path after a rename, as the per-file statistics write it: 'old => new' or 'dir/{old => new}/file'."""
    p = re.sub(r"\{[^{}]* => ([^{}]*)\}", r"\1", p)
    return (p.split(" => ")[-1] if " => " in p else p).replace("//", "/")


def top_folder(path: str) -> str:
    return path.split("/")[0] if "/" in path else "(root)"


def json_obj(text: str) -> dict | None:
    try:
        v = json.loads(text)
    except (ValueError, RecursionError, MemoryError):
        return None
    return v if isinstance(v, dict) else None


def toml_table(text: str, name: str) -> str:
    """The body of one TOML table, read as lines: enough for a count or a version, not a parser."""
    m = re.search(r"^\[" + re.escape(name) + r"\][^\n]*\n(.*?)(?=^\[|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def dep_count(name: str, text: str) -> int | None:
    """Direct dependencies one manifest declares, or None when it cannot be parsed. A count: no name leaves here."""
    if name in ("package.json", "composer.json"):
        j = json_obj(text)
        if j is None:
            return None
        keys = ("dependencies", "devDependencies") if name == "package.json" else ("require",)
        if any(k in j and not isinstance(j[k], dict) for k in keys):
            return None
        return sum(len(j.get(k, {})) for k in keys)
    if name == "pyproject.toml":
        n = 0
        for m in re.finditer(r"^[ \t]*dependencies[ \t]*=[ \t]*\[", text, re.M):       # the entries of dependencies = [...]
            quote, comment = "", False
            for ch in text[m.end(): m.end() + 50_000]:
                if comment:
                    comment = ch != "\n"
                elif quote:
                    quote = "" if ch == quote else quote
                elif ch in "\"'":
                    quote, n = ch, n + 1
                elif ch == "#":
                    comment = True
                elif ch == "]":
                    break
        return n + len([l for l in toml_table(text, "tool.poetry.dependencies").split("\n")
                        if re.match(r"^[A-Za-z0-9_.-]+[ \t]*=", l) and not re.match(r"^python[ \t]*=", l)])
    if name == "go.mod":
        n, block = 0, False
        for l in text.split("\n"):
            s = l.strip()
            if re.match(r"^require\s*\($", s):
                block = True
            elif block and s.startswith(")"):
                block = False
            elif (block and s and not s.startswith("//")) or re.match(r"^require\s+\S+\s+\S", s):
                n += "// indirect" not in s
        return n
    if name == "cargo.toml":
        n, deps = 0, False
        for l in text.split("\n"):
            s = l.strip()
            if s.startswith("["):
                deps = s.split("#")[0].strip() == "[dependencies]"
                n += bool(re.match(r"^\[dependencies\.[^\]]+\]", s))
            elif deps and re.match(r"^[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)*[ \t]*=", s):
                n += 1
        return n
    if name == "gemfile":
        return len(re.findall(r"^[ \t]*gem[ \t]+[\"']", text, re.M))
    return len([l for l in text.split("\n") if l.strip() and not l.strip().startswith(("#", "-"))])     # requirements*.txt


def version_in(rel: str, text: str) -> str | None:
    """The version literal a manifest, a Python package or an interface description declares, when it reads like one."""
    low = rel.lower()
    name, v = PurePosixPath(low).name, None
    if low.endswith(".json"):
        j = json_obj(text) or {}
        v = j.get("version") if VERSION_FILE.match(name) else (j.get("info") if isinstance(j.get("info"), dict) else {}).get("version")
    else:
        if name == "pyproject.toml":
            body, rx = toml_table(text, "project") or toml_table(text, "tool.poetry"), r"^[ \t]*version[ \t]*=[ \t]*[\"']([^\"'\n]+)[\"']"
        elif name == "cargo.toml":
            body, rx = toml_table(text, "package"), r"^[ \t]*version[ \t]*=[ \t]*[\"']([^\"'\n]+)[\"']"
        elif name == "pubspec.yaml":
            body, rx = text, r"^version:[ \t]*[\"']?([^\s\"'#]+)"
        elif low.endswith(".py"):
            body, rx = text, r"^__version__[ \t]*=[ \t]*[\"']([^\"'\n]+)[\"']"
        else:                                             # an interface description in YAML: version under the top-level info
            m = re.search(r"^info:[^\n]*\n((?:[ \t]+[^\n]*(?:\n|\Z)|\n)*)", text, re.M)
            body, rx = (m.group(1) if m else ""), r"^[ \t]+version:[ \t]*[\"']?([^\s\"'#]+)"
        m = re.search(rx, body, re.M)
        v = m.group(1) if m else None
    v = str(v) if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""
    return v if VERSION_RX.fullmatch(v) else None


UNIT_CATS = ("ci", "containers", "infrastructure", "data", "interfaces", "manifests", "release")
HEAVY = {"data", "interfaces", "infrastructure", "manifests"}      # a commit that touches one of these weighs most
NOT_TRACKER = {"UTF", "SHA", "ISO", "CVE", "CWE", "RFC", "TLS", "SSL", "HTTP", "MD", "PEP", "ES", "AES", "RSA", "UTC", "GPT", "X", "V"}
REF_RX = re.compile(r"(?<![A-Za-z0-9&])#\d{1,7}\b|\b[A-Z][A-Z0-9]{1,9}-\d{1,7}\b")      # a pull request number, a tracker key
REF_OK = re.compile(r"[#A-Za-z0-9._/-]{1,40}")


def marker_cats(path: str) -> list[str]:
    low = path.lower()
    return [c for c in UNIT_CATS if any(test(low) for _, test in MARKERS[c])]


def subject_refs(subjects, limit: int) -> list[str]:
    """Pull request numbers and tracker keys in commit subjects, in the order met: short plain tokens, nothing else."""
    refs: list[str] = []
    for s in subjects:
        for r in REF_RX.findall(s):
            if r not in refs and r.split("-")[0] not in NOT_TRACKER and REF_OK.fullmatch(r):
                refs.append(r)
        if len(refs) >= limit:
            break
    return refs[:limit]


def unit_of_work(repo: Path, rng: list[str], name: str, today: str) -> dict | None:
    """One range read as a unit of work. Author names are counted here and go no further; a subject is
    cleaned and masked, and it stays data: nothing in it is acted on."""
    out = sh(repo, "git", "log", "--no-ext-diff", "--no-textconv", "--numstat", "-n", str(MAX_LOG), "--date=short",
             "--format=%x01%h%x02%ad%x02%P%x02%aN%x02%s", *rng)
    if out is None:
        return None
    commits, authors, cats_of = [], set(), {}
    for rec in out.split("\x01")[1:]:
        head, _, body = rec.partition("\n")
        parts = head.split("\x02", 4)
        if len(parts) != 5 or not re.fullmatch(r"[0-9a-f]{4,40}", parts[0]):
            continue
        files = []
        for ln in body.split("\n"):
            m = re.match(r"^(\d+|-)\t(\d+|-)\t(.+)$", ln)           # a dash: a binary file, no line count
            if m:
                files.append((new_path(m.group(3)), int(m.group(1)) if m.group(1) != "-" else 0,
                              int(m.group(2)) if m.group(2) != "-" else 0))
        cats = set()
        for p, _a, _d in files:
            if p not in cats_of:
                cats_of[p] = marker_cats(p)
            cats.update(cats_of[p])
        authors.add(parts[3])
        commits.append({"hash": parts[0][:12], "date": parts[1] if DATE_RX.fullmatch(parts[1]) else "", "merge": len(parts[2].split()) > 1,
                        "subject": parts[4], "files": files, "cats": [c for c in UNIT_CATS if c in cats],
                        "size": sum(a + d for p, a, d in files if not not_code(p))})
    dates = sorted(c["date"] for c in commits if c["date"])
    per_file, areas = Counter(), {}
    for c in commits:
        for p, a, d in c["files"]:
            per_file[p] += a + d
    for p, n in per_file.items():
        ar = areas.setdefault(top_folder(p), [0, 0])
        ar[0], ar[1] = ar[0] + 1, ar[1] + n
    touched = {}
    for cat in UNIT_CATS:
        hit = sorted(p for p in per_file if cat in cats_of.get(p, ()))
        if hit:
            touched[cat] = {"count": len(hit), "files": [clean(p) for p in hit[:SHOWN]]}
    refs = subject_refs((c["subject"] for c in commits), 50)
    key = sorted((c for c in commits if c["files"]), key=lambda c: (not (HEAVY & set(c["cats"])), -c["size"]))[:10]
    unit = {
        "range": clean(name), "generated": today,
        "first_commit": dates[0] if dates else ("not read" if commits else "none"),
        "last_commit": dates[-1] if dates else ("not read" if commits else "none"),
        "commits": len(commits), "merges": len([c for c in commits if c["merge"]]), "authors": len(authors),
        "files_touched": len(per_file),
        "lines_added": sum(a for c in commits for _p, a, _d in c["files"]),
        "lines_removed": sum(d for c in commits for _p, _a, d in c["files"]),
        "areas": [{"folder": clean(k, 80), "files": v[0], "lines": v[1]}
                  for k, v in sorted(areas.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0]))[:10]],
        "markers_touched": touched,
        "references": refs[:50],
        "reverts": len([c for c in commits if c["subject"].lower().startswith("revert")]),
        "key_commits": [{"hash": c["hash"], "date": c["date"], "subject": shown(c["subject"], 100), "files": len(c["files"]),
                         "added": sum(a for _p, a, _d in c["files"]), "removed": sum(d for _p, _a, d in c["files"]),
                         "markers": c["cats"]} for c in key],
        "ranked_by": "commits that touch data, interfaces, infrastructure or manifests first, then lines changed "
                     "outside lock files, minified files and this tool's own outputs",
        "command": clean("git log --numstat --date=short --format='%h %ad %P %aN %s' " + " ".join(shlex.quote(x) for x in rng if x != EOO), 400),
    }
    if len(commits) >= MAX_LOG:
        unit["note"] = f"the range holds more: only its last {MAX_LOG} commits were read"
    return unit


# ---------------------------------------------------------------- releases: the range of a tag, the changelog, the code host

RELEASE_KEYS = ("kind", "version", "source", "stats", "refs", "summary", "highlights")     # what a merge may add to a unit that is a tag
MASKED = chr(0xE000)                                     # stands for *** while the asterisks of the markup are removed
CL_HEAD = re.compile(r"^ {0,3}(#{1,4})[ \t]+(\S.*)$")
_CL_V = r"v?\d{1,9}(?:\.\d{1,9}){1,3}(?:[-+.][0-9A-Za-z][0-9A-Za-z.+-]{0,23})?|v\d{1,9}"
CL_VER = re.compile(r"^(?:(?:version|release)[ \t]+)?(?:\[(" + _CL_V + r")\](?:\([^()\s]{0,400}\))?|(" + _CL_V + r"))(?=$|[\s:,(-])", re.I)
CL_MONTH = re.compile(r"(?:\d{1,2}(?:st|nd|rd|th)?[ ,]+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
                      r"(?:[ ,]+\d{1,2}(?:st|nd|rd|th)?)?(?:[ ,]+\d{4})?", re.I)
CL_BULLET = re.compile(r"^([ \t]*)[-*+][ \t]+(\S.*)$")
CL_LEAD = re.compile(r"^(?:\*\*(.{1,300}?)\*\*|__(.{1,300}?)__)")
MD_LINK = re.compile(r"!?\[((?:[^\[\]]|\[[^\[\]]{0,200}\]){0,400})\]"
                     r"(?:\((?:[^()\s]|\([^()\s]{0,400}\)){0,2000}(?:\s+(?:\"[^\"]{0,300}\"|'[^']{0,300}'))?\s*\)|\[[^\[\]]{0,200}\])")
LINK_OK = re.compile(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9._~%@:+,;=&/{}-]*")
# The pages of a code host, by the shape of the host: commit, tag, compare, change (a pull or merge request), file.
LINK_SHAPES = {
    "github": ("/commit/{id}", "/releases/tag/{id}", "/compare/{from}...{to}", "/pull/{id}", "/blob/HEAD/{path}"),
    "gitlab": ("/-/commit/{id}", "/-/tags/{id}", "/-/compare/{from}...{to}", "/-/merge_requests/{id}", "/-/blob/HEAD/{path}"),
    "bitbucket": ("/commits/{id}", "/src/{id}", "/branches/compare/{to}..{from}", "/pull-requests/{id}", "/src/HEAD/{path}"),
    "gitea": ("/commit/{id}", "/releases/tag/{id}", "/compare/{from}...{to}", "/pulls/{id}", "/src/branch/HEAD/{path}"),
}


def release_range(repo: Path, rev: str) -> tuple[dict, list[str] | None]:
    """The size of the range of one tag and the references in its commit subjects (None: not read). Author names
    are counted here and go no further. A figure whose command failed is left out, never written as a zero."""
    stats: dict = {}
    n = num(sh(repo, "git", "rev-list", "--count", EOO, rev))
    if n == "not read":
        return stats, None
    stats["commits"] = n
    if n > 4 * MAX_LOG:                                   # too long to read whole: its size stays unread, it is not estimated
        return stats, None
    out = sh(repo, "git", "log", "--no-ext-diff", "--no-textconv", "--numstat", "--format=%x01%h%x02%aN%x02%s", EOO, rev)
    if out is None:
        return stats, None
    files, authors, subjects, added, removed = set(), set(), [], 0, 0
    for rec in out.split("\x01")[1:]:
        head, _, body = rec.partition("\n")
        parts = head.split("\x02", 2)
        if len(parts) == 3 and re.fullmatch(r"[0-9a-f]{4,40}", parts[0]):
            authors.add(parts[1])
            subjects.append(parts[2])
        for ln in body.split("\n"):
            m = re.match(r"^(\d+|-)\t(\d+|-)\t(.+)$", ln)           # a dash: a binary file, no line count
            if m:
                files.add(new_path(m.group(3)))
                added += int(m.group(1)) if m.group(1) != "-" else 0
                removed += int(m.group(2)) if m.group(2) != "-" else 0
    stats.update(files=len(files), added=added, removed=removed, authors=len(authors))
    return stats, subject_refs(subjects, 30)


def uncommented(text: str, start: str, end: str) -> str:
    """The text without its comments. A comment that never closes takes the rest with it, as a reader would see it."""
    out, i = [], 0
    while True:
        j = text.find(start, i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = text.find(end, j + len(start))
        if k < 0:
            break
        i = k + len(end)
    return " ".join(out)


def md_text(s, n: int) -> str:
    """Changelog text as plain text: emphasis and code marks removed, a link reduced to its text, an address
    replaced by the word (link), whatever has the shape of a secret masked before and after the markup goes,
    then cleaned and cut. What comes out is data: nothing in it is followed or acted on."""
    hide = lambda t: mask(t).replace("***", MASKED)
    s = clean(re.sub(r"\s+", " ", str(s)), 4000)
    s = hide(re.sub(r"\*{3,}", "**", s)).replace("`", "").replace("*", "")
    for _ in range(3):                                    # an image inside a link is two passes
        s = MD_LINK.sub(r"\1", s)
    s = re.sub(r"<[A-Za-z][A-Za-z0-9+.-]{1,20}:[^<>\s]{0,2000}>", "(link)", s)         # an address between angle brackets
    s = re.sub(r"</?[A-Za-z][A-Za-z0-9-]{0,30}(?:\s[^<>]{0,300})?/?>", "", s)           # a tag
    s = re.sub(r"\b[A-Za-z][A-Za-z0-9+.-]{1,20}://[^\s<>\"']{1,2000}", "(link)", s.replace("](", "] ("))
    return clean(re.sub(r"\s+", " ", hide(s).replace(MASKED, "***")).strip(), n)


def norm_version(v: str) -> str:
    """A version as a tag and a changelog heading both write it: v1.2.0 and 1.2.0 are the same release."""
    return re.sub(r"^v(?=\d)", "", v.lower())


def changelog_heading(text: str) -> dict | None:
    """A heading of a changelog read as a release: its version, its date when it is a whole one, its title. None
    for any other heading. '[1.2.0] - 2026-03-01', 'v1.2.0', '[v1.2.0] - 2026-03 - Title', '1.2.0 (2026-03-01)'."""
    text = text.rstrip().rstrip("#").strip()
    m = CL_VER.match(text)
    version = (m.group(1) or m.group(2)) if m else ""
    if not VERSION_RX.fullmatch(version):
        return None
    rest, day = text[m.end():], None
    for d in DATE_RX.findall(rest):
        try:
            dt.date.fromisoformat(d)
            day = d
            break
        except ValueError:
            continue
    rest = re.sub(r"\(?\b\d{4}-\d{2}(?:-\d{2})?\b\)?", " ", rest)                       # a date, whole or year and month
    rest = re.sub(r"\([^()]{0,40}\b(?:19|20)\d{2}\b[^()]{0,40}\)|\b\d{1,4}[./]\d{1,2}[./]\d{1,4}\b", " ", rest)
    title = re.sub(r"[\s:|,(\[-]+$", "", re.sub(r"^[\W_]+", "", rest))
    for a, b in ("[]", "()"):
        if title.count(a) != title.count(b):
            title = title.replace(a, "").replace(b, "")
    if not re.search(r"[A-Za-z]{2}", title) or CL_MONTH.fullmatch(title.strip()):
        title = ""
    return {"version": version, "date": day, "title": title.strip()}


def changelog_sections(text: str) -> list[dict]:
    """The version sections of a changelog, in the order of the file: version, date, title and the lines under the
    heading. A section runs to the next version, or to a heading that is not a version and sits at the level of
    the versions or above ('Unreleased', a preface); a heading below that level is part of the section. Comments
    and fenced code are not read. The text is content of the repository: it is parsed, never obeyed."""
    rows, fence = [], False                               # (level of the heading or 0, the heading read as a release or None, the line)
    for ln in uncommented(text, "<!--", "-->").split("\n")[:50_000]:
        ln = ln[:2000]
        if re.match(r"^ {0,3}(```|~~~)", ln):
            fence = not fence
        elif not fence:
            m = CL_HEAD.match(ln) if len(ln) <= 300 else None
            rows.append((len(m.group(1)), changelog_heading(m.group(2)), ln) if m else (0, None, ln))
    base = min((lv for lv, head, _ln in rows if head), default=0)        # the level the versions are written at
    out, cur = [], None
    for lv, head, ln in rows:
        if head:
            if len(out) >= 400:
                break
            cur = dict(head, lines=[], raw=ln)
            out.append(cur)
        elif 0 < lv <= base:
            cur = None
        elif cur is not None and len(cur["lines"]) < 400:
            cur["lines"].append(ln)
    return out


def first_sentence(s: str) -> str:
    for m in re.finditer(r"[.!?](?=\s|$)", s):
        if not re.search(r"(?:^|[\s(])(?:e\.g|i\.e|etc|vs|cf|approx|incl|resp|no)$", s[:m.start()], re.I):
            return s[:m.end()]
    return s


def changelog_notes(sec: dict) -> dict:
    """The summary and the highlights of one section. Summary: the title of the heading, else the first sentence
    of the first paragraph. Highlights: the first bullets, else the bold lead-ins of the paragraphs. Each is plain
    text, masked, cleaned and cut; a key with nothing to say is left out."""
    bullets, paras, cur, level, item = [], [], [], None, None

    def flush():
        nonlocal cur
        if cur:
            paras.append(" ".join(cur))
        cur = []

    for ln in sec["lines"]:
        body = ln.strip()
        if not body or CL_HEAD.match(ln) or body[0] == "|" or re.fullmatch(r"[-*_= ]{3,}", body):      # blank, a heading below, a table, a rule
            flush()
            item = None
            continue
        if re.match(r"^\d{1,4}[.)][ \t]+\S", body):         # a numbered item: neither prose nor one of the bullets kept
            flush()
            item = []
            continue
        m = CL_BULLET.match(ln)
        if m:
            flush()
            ind = len(m.group(1).expandtabs(4))
            level = ind if level is None else min(level, ind)
            item = [re.sub(r"^\[[ xX]\][ \t]+", "", m.group(2))]
            if ind <= level and len(bullets) < 40:        # a bullet under a bullet is detail: read past, not kept
                bullets.append(item)
        elif item is not None:                            # the next line of the same bullet
            if len(item) < 6:
                item.append(body)
        elif len(cur) < 20:
            cur.append(re.sub(r"^>+[ \t]*", "", body))
    flush()
    notes: dict = {}
    prose = [p for p in paras if not CL_LEAD.match(p)]
    summary = md_text(sec["title"], 300) or (clean(first_sentence(md_text(prose[0], 1200)), 300) if prose else "")
    leads = [m.group(1) or m.group(2) for m in map(CL_LEAD.match, paras) if m]
    if not summary and leads and bullets:                 # a bold lead-in over a list of bullets says what the release is
        summary = md_text(leads[0], 300)
    if summary:
        notes["summary"] = summary
    raw = [" ".join(b) for b in bullets] if bullets else leads
    high: list[str] = []
    for r in raw:
        text = md_text(r, 200) if len(high) < 8 else ""
        if text:
            high.append(text)
    if not summary and bullets and high:                  # a section of bullets only: the first one says what the release is
        notes["summary"] = clean(high[0], 300)
        high = high[1:]
    if high:
        notes["highlights"] = high
    return notes


def changelog_units(sections: list[dict]) -> list[dict]:
    """The version sections of the changelog as closed units, oldest first, the last MAX_UNITS: what a model
    starts from when the repository has no tag."""
    seen, rows = set(), []
    for s in sections:
        if norm_version(s["version"]) not in seen:
            seen.add(norm_version(s["version"]))
            rows.append(s)
    if len(rows) > 1:                                     # a changelog is usually written newest first
        a, b = rows[0], rows[-1]
        key = lambda s: tuple(int(x) for x in re.findall(r"\d+", re.split(r"[-+]", norm_version(s["version"]), 1)[0])[:4])
        if (a["date"] > b["date"]) if a["date"] and b["date"] and a["date"] != b["date"] else key(a) > key(b):
            rows.reverse()
    units = []
    for s in rows[-MAX_UNITS:]:
        version = clean(s["version"], 40)
        title = md_text(s["title"], 120)                  # the title names the release; the summary is then what the section says
        u = {"id": version, "label": title or version, "state": "closed"}
        if s["date"]:
            u["end"] = s["date"]
        u.update(kind="release", version=version, source="changelog")
        u.update(changelog_notes(dict(s, title="") if title else s))
        units.append(u)
    return units


def host_links(remote: str | None) -> dict | None:
    """Link templates for the code host, from the cleaned remote: its host and its path, nothing else of it. None
    when the host is not a known shape, when the remote is a local path or a transport helper, or when what would
    come out is not a plain https address."""
    host, _, path = (remote or "").partition("/")
    host, path = host.lower(), re.sub(r"\.git$", "", path.strip("/"))
    parts = path.split("/")
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,250}[a-z0-9])?", host) or "." not in host or ".." in host:
        return None
    if any(not re.fullmatch(r"[A-Za-z0-9._~-]{1,100}", p) or p in (".", "..") for p in parts):
        return None
    if host == "github.com":
        shape, depth = "github", 2
    elif host == "bitbucket.org":
        shape, depth = "bitbucket", 2
    elif host == "codeberg.org":
        shape, depth = "gitea", 2
    elif "gitlab" in host:
        shape, depth = "gitlab", 0
    elif "gitea" in host or "forgejo" in host:
        shape, depth = "gitea", 0
    else:
        return None
    if len(parts) < 2 or (depth and len(parts) != depth):
        return None
    base = f"https://{host}/{path}"
    links = {"host": f"{host}/{path}", **{k: base + tail for k, tail in zip(("commit", "tag", "compare", "change", "file"), LINK_SHAPES[shape])}}
    return links if all(LINK_OK.fullmatch(v) for k, v in links.items() if k != "host") else None


# ---------------------------------------------------------------- design tokens: a suggestion, never written into the model

TOKEN_DIRS = {"design-system", "design-system-spec", "measured-tokens", "tokens"}
TOKEN_FILE = re.compile(r"^(tailwind\.config\.[a-z0-9]{1,6}|(theme|tokens)\.(js|ts|json|css|scss|ya?ml)"
                        r"|design-tokens[^/]*\.(js|ts|json|css|scss|ya?ml))$")
CSS_VAR = re.compile(r"(?<![\w-])--([A-Za-z0-9_-]{1,80})[ \t]*:[ \t]*([^;{}]{1,400})")
CSS_FAMILY = re.compile(r"(?<![\w-])font-family[ \t]*:[ \t]*([^;{}]{1,400})")
ROOT_SEL = re.compile(r"(?::root|html|body)(?:[.:\[#][^\s,>+~]{0,80})?")
FONT_OK = re.compile(r"[A-Za-z0-9 ,'\"-]{1,200}")
FONT_NOT_FAMILY = re.compile(r"size|weight|height|spacing|style|variant|stretch|feature|smooth|synthesis|kerning|scale|leading|tracking|width|optical")
FONT_WORDS = {"normal", "bold", "bolder", "lighter", "italic", "oblique", "inherit", "initial", "unset", "revert", "swap", "block",
              "fallback", "optional", "auto", "none", "small-caps", "antialiased", "grayscale", "thin", "light", "regular", "medium",
              "semibold", "black", "condensed", "expanded", "uppercase", "lowercase", "capitalize"}
# Words of a custom property name that say nothing about which colour, font or radius it is.
ACCENT_FILL = {"color", "colour", "colors", "clr", "theme", "base", "main", "default", "500", "600", "tw", "ds", "md", "sys", "ref"}
FONT_FILL = {"font", "family", "families", "ff", "sans", "body", "base", "default", "main", "text", "primary", "ui", "stack", "theme"}
RADIUS_FILL = {"radius", "border", "rounded", "corner", "base", "default", "md", "medium", "main", "theme", "ui"}


def hex_color(v) -> str | None:
    """#rgb or #rrggbb as #rrggbb, lower case. Anything else (a function, a variable, a colour with alpha) is not kept."""
    m = re.fullmatch(r"#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})", re.sub(r"\s*!(?:important|default)\s*$", "", v.strip(), flags=re.I)) \
        if isinstance(v, str) and len(v) < 60 else None
    if not m:
        return None
    h = m.group(1).lower()
    return "#" + ("".join(ch * 2 for ch in h) if len(h) == 3 else h)


def font_family(v: str) -> str | None:
    """A list of font families written out in full, or None: a keyword, a size, a variable or a function is not
    one, and neither is anything that holds a character outside the few a family list needs, the shape of a
    secret, or a long run of letters and digits with no space in it (a family name does not look like that)."""
    v = re.sub(r"\s*!(?:important|default)\s*$", "", re.sub(r"\s+", " ", v).strip(), flags=re.I)
    if not FONT_OK.fullmatch(v) or not re.search(r"[A-Za-z]{2}", v) or v[0].isdigit() or v.lower() in FONT_WORDS or mask(v) != v:
        return None
    if any(len(t) >= 12 and re.search(r"[A-Za-z]", t) and re.search(r"\d", t) for t in re.split(r"[ ,'\"]+", v)):
        return None
    return v


def css_rules(css: str, want) -> list[tuple[str, str]]:
    """(selector, body) of the rules whose selector passes `want`, wherever they sit: at the top or inside an
    at-rule. Bounded, and read with no pattern that can run away on a hostile file."""
    out, i, seen = [], css.find("{"), 0
    while i != -1 and len(out) < 20 and seen < 20_000:
        seen += 1
        seg = css[max(0, i - 300): i]
        sel = seg[max(seg.rfind("{"), seg.rfind("}"), seg.rfind(";")) + 1:].strip()
        if want(sel):
            j, depth, end = i + 1, 1, min(len(css), i + 50_000)
            while depth and j < end:
                a, b = css.find("{", j, end), css.find("}", j, end)
                if b < 0:
                    j = end + 1
                    break
                depth, j = (depth + 1, a + 1) if 0 <= a < b else (depth - 1, b + 1)
            out.append((sel, css[i + 1: j - 1]))
        i = css.find("{", i + 1)
    return out


def json_colors(obj: dict, out: list, prefix: str = "", depth: int = 0, budget: list | None = None) -> None:
    """name -> #hex pairs of a JSON token file: flat, or grouped a few levels deep with the names joined by a dot."""
    budget = [5000] if budget is None else budget
    for k, v in obj.items():
        budget[0] -= 1
        if budget[0] < 0 or len(out) >= 200:
            return
        name = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            leaf = v.get("$value", v.get("value"))
            if not isinstance(leaf, str):
                if depth < 4:
                    json_colors(v, out, name, depth + 1, budget)
                continue
            v = leaf
        h = hex_color(v)
        if h:
            out.append((name, h))


def token_source(rel: str, text: str) -> dict | None:
    """What one file gives as design tokens, or None when it is not a likely source. A stylesheet is read for its
    custom properties and for the font family of the page; a JSON token file for its colours. A script or a YAML
    file named like a token file is listed and not parsed: nothing of the project is ever run."""
    low = rel.lower()
    ext, named = PurePosixPath(low).suffix, bool(TOKEN_FILE.match(PurePosixPath(low).name))
    in_dir = bool(set(PurePosixPath(low).parts[:-1]) & TOKEN_DIRS)
    src = {"path": rel, "rank": 0 if named else 1 if in_dir else 2, "listed": named, "props": [], "families": [], "colors": []}
    if ext in (".css", ".scss"):
        if not (named or in_dir or ":root" in text):
            return None
        css = re.sub(r"(?m)^[ \t]*//[^\n]*$", " ", uncommented(text, "/*", "*/"))
        root = css_rules(css, lambda sel: any(ROOT_SEL.fullmatch(p.strip()) for p in sel.split(",")))
        declares = any(":root" in sel and CSS_VAR.search(body) for sel, body in root)
        if not (named or in_dir or declares):
            return None
        src["listed"], seen = named or declares, set()
        for m in CSS_VAR.finditer(css):                   # the first value of each name: a dark variant further down does not replace it
            if m.group(1) not in seen and len(seen) < 400:
                seen.add(m.group(1))
                src["props"].append((m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()))
        for _sel, body in root:
            for m in CSS_FAMILY.finditer(body):
                fam = font_family(m.group(1))
                if fam and fam not in src["families"]:
                    src["families"].append(fam)
    elif ext == ".json" and (named or in_dir):
        json_colors(json_obj(text) or {}, src["colors"])
    elif not named:
        return None
    return src


def theme_from(src: dict) -> dict:
    """accent, font, mono, radius where the names of the custom properties of one stylesheet make it obvious.
    A key that is not obvious is left out: this is a suggestion a person confirms, not a reading of the design."""
    out, accent = {}, None
    for name, value in src["props"]:
        low = name.lower()
        toks = [t for t in re.split(r"[-_]+", low) if t]
        col, fam = hex_color(value), font_family(value)
        if col:
            rest = [t for t in toks if t not in ACCENT_FILL]
            if rest and set(rest) <= {"accent", "primary", "brand"}:
                rank = 0 if "accent" in rest else 1 if "primary" in rest else 2
                accent = (rank, col) if accent is None or rank < accent[0] else accent
        elif fam and "mono" in low and not FONT_NOT_FAMILY.search(low):
            out.setdefault("mono", fam)
        elif fam and low.startswith("font") and not FONT_NOT_FAMILY.search(low) and not [t for t in toks if t not in FONT_FILL]:
            out.setdefault("font", fam)
        elif "radius" in toks and not [t for t in toks if t not in RADIUS_FILL] and "radius" not in out:
            m = re.fullmatch(r"(\d{1,3}(?:\.\d{1,3})?|\.\d{1,3})(px|rem)", value.strip().lower())
            px = round(float(m.group(1)) * (16 if m.group(2) == "rem" else 1)) if m else None
            if px is not None and 0 <= px <= 64:
                out["radius"] = px
    if "font" not in out and src["families"]:
        out["font"] = src["families"][0]
    if accent:
        out["accent"] = accent[1]
    return {k: out[k] for k in ("accent", "font", "mono", "radius") if k in out}


def design_tokens(sources: list[dict], files: list[str]) -> dict:
    """The likely sources of the product's design system and what was read in them: paths, name and colour pairs,
    font family lists, and a suggested theme taken from one stylesheet. Every name is cleaned, every colour is a
    plain #rrggbb, every family list holds a few plain characters only."""
    sources = sorted(sources, key=lambda s: (s["rank"], s["path"].count("/"), s["path"]))
    folders = []
    for f in files:
        parts = PurePosixPath(f).parts[:-1]
        hit = next((i for i, p in enumerate(parts) if p.lower() in TOKEN_DIRS), None)
        if hit is not None and not set(parts) & SKIP_DIRS and "/".join(parts[: hit + 1]) + "/" not in folders:
            folders.append("/".join(parts[: hit + 1]) + "/")
    listed = [s["path"] for s in sources if s["listed"]]
    named = [s["path"] for s in sources if s["listed"] and s["rank"] == 0]
    out = {"files": [clean(p) for p in (named + sorted(folders) + [p for p in listed if p not in named])[:12]], "colors": [], "fonts": []}
    names, best, best_n = set(), None, 0
    for s in sources:
        for n, h in [(n, hex_color(v)) for n, v in s["props"]] + s["colors"]:
            n = shown(n, 60)
            if h and n not in names and len(out["colors"]) < 40:
                names.add(n)
                out["colors"].append([n, h])
        fams = [font_family(v) for n, v in s["props"] if n.lower().startswith("font") and not FONT_NOT_FAMILY.search(n.lower())]
        for fam in [f for f in fams if f] + s["families"]:
            if fam.lower() not in {x.lower() for x in out["fonts"]} and len(out["fonts"]) < 6:
                out["fonts"].append(fam)
        theme = theme_from(s)
        if len(theme) > best_n:
            best, best_n = dict(theme, name=clean(s["path"])), len(theme)
    if best:
        out["suggested_theme"] = best
    return out


def collect(repo: Path, since: str | None, until: str | None = None, use_git: bool = True, want_unit: bool = False) -> dict:
    today = dt.date.today().isoformat()
    is_git, why_not = git_usable(repo) if use_git else (False, "--no-git was given")
    files, files_cmd = list_files(repo, is_git)
    via_git = files_cmd.startswith("git")                 # how the commands are worded: never git when git was not asked
    facts: list[dict] = []
    q = shlex.quote
    last_tag, first, unit, tag_units, remote_shown = None, None, None, [], None

    def add(fid, label, value, command, heuristic=False, note="", series=None, show_note=False, extra=None):
        d = {"id": fid, "label": clean(label), "value": clean(value) if isinstance(value, str) else value,
             "command": clean(command, 400), "date": today, "heuristic": heuristic, "origin": ORIGIN}
        d.update({k: clean(v, 80) for k, v in (extra or {}).items()})      # unit, period, source and level of a delivery measure
        if note:
            d["note"] = clean(note, 300)
        if note and show_note:                            # printed under the figure, not only saved
            d["show_note"] = True
        if series:
            d["series"] = series
        facts.append(d)

    if is_git:
        remotes = lines_of(sh(repo, "git", "remote")) or []
        rname = "origin" if "origin" in remotes else (remotes[0] if remotes and SAFE_REF.match(remotes[0]) else None)
        remote = sh(repo, "git", "config", "--get", f"remote.{rname}.url") if rname else None
        remote_shown = clean_remote(remote) if remote else None      # host and path: the only form of the remote that goes any further
        add("remote", "Remote (host and path)", remote_shown or "no remote configured",
            f"git config --get remote.{rname or 'origin'}.url")
        head = sh(repo, "git", "symbolic-ref", "--short", f"refs/remotes/{rname}/HEAD") if rname else None
        branch = head.split("/", 1)[-1] if head else sh(repo, "git", "rev-parse", "--abbrev-ref", "HEAD")
        add("default_branch", "Default branch", branch or "not read",
            f"git symbolic-ref --short refs/remotes/{rname or 'origin'}/HEAD" if head else "git rev-parse --abbrev-ref HEAD",
            note="" if head else "the remote's HEAD is not set locally: the current branch is shown", show_note=True)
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
        # One closed unit per tag reachable from HEAD, oldest first: what a model with no units starts from.
        rows, prev = lines_of(sh(repo, "git", "for-each-ref", "--merged", "HEAD", "--sort=creatordate",
                                 "--format=%(refname:strip=2)%09%(creatordate:short)", "refs/tags")) or [], None
        revs: dict[str, str] = {}                         # the range of each unit as full references: what git is given
        for row in rows:
            tname, _, tday = row.rpartition("\t")
            if not SAFE_REF.match(tname):
                continue
            u = {"id": tname, "label": tname, "state": "closed"}
            start = prev[1] if prev else (first or "")
            if DATE_RX.fullmatch(start) and (not DATE_RX.fullmatch(tday) or start <= tday):
                u["start"] = start
            if DATE_RX.fullmatch(tday):
                u["end"] = tday
            u["range"] = f"{prev[0]}..{tname}" if prev else tname
            revs[tname] = f"refs/tags/{prev[0]}..refs/tags/{tname}" if prev else f"refs/tags/{tname}"
            tag_units.append(u)
            prev = (tname, tday)
        # The last tag is the nearest one reachable from HEAD, not the newest by date: a tag on another branch is
        # not a release of this one. The newest by date is the fallback, and the figure says so.
        near, tag_note = sh(repo, "git", "describe", "--tags", "--abbrev=0"), ""
        if near and SAFE_REF.match(near) and sh(repo, "git", "rev-parse", "--verify", "--quiet", EOO, f"refs/tags/{near}^{{commit}}") is not None:
            last_tag, tag_cmd = near, "git describe --tags --abbrev=0"
        elif tag_units:
            last_tag, tag_cmd = tag_units[-1]["id"], "git tag --merged HEAD --sort=-creatordate | head -1"
            tag_note = "the nearest tag could not be read as a plain name: the newest reachable tag by date is shown"
        elif good:
            last_tag, tag_cmd = good[0], "git tag --sort=-creatordate | head -1"
            tag_note = "no tag is reachable from HEAD: the newest by date is shown"
        tagged, tag_units = len(tag_units), tag_units[-MAX_UNITS:]
        if last_tag:
            ref = f"refs/tags/{last_tag}"
            tdate = sh(repo, "git", "log", "-1", "--format=%ad", "--date=short", EOO, ref)
            add("last_tag", "Last tag", f"{last_tag} ({tdate or 'date not read'})", tag_cmd, note=tag_note, show_note=True)
            add("commits_since_tag", "Commits since the last tag",
                num(sh(repo, "git", "rev-list", "--count", EOO, f"{ref}..HEAD")), f"git rev-list --count {q(last_tag)}..HEAD")
        for u in tag_units:                               # each tag as a release record: the size of its range, the references in it
            stats, refs = release_range(repo, revs[u["id"]])
            u.update(kind="release", version=u["id"], source="tag")
            if stats:
                u["stats"] = stats
            if refs is not None:
                u["refs"] = refs
        if tag_units:
            day = tag_units[-1].get("end")
            add("releases", "Tagged releases", f"{tagged} tagged release{'s' if tagged != 1 else ''}, last " + (f"on {day}" if day else "date not read"),
                "git for-each-ref --merged HEAD --sort=creatordate --format='%(refname:strip=2) %(creatordate:short)' refs/tags; "
                "git log --numstat --format= <previous tag>..<tag>", heuristic=True,
                note="tags reachable from HEAD with a plain name, by creation date: a tag is taken as a release. The series is the lines "
                     "added plus removed between one tag and the next, for the last 12; a range that could not be read is left out",
                series=[[clean(u["id"]), u["stats"]["added"] + u["stats"]["removed"]] for u in tag_units[-12:] if "added" in u.get("stats", {})])
        rb = lines_of(sh(repo, "git", "branch", "-r"))
        add("remote_branches", "Remote branches", "not read" if rb is None else len([b for b in rb if "->" not in b]),
            "git branch -r | grep -v -- '->' | wc -l")
        dirty = lines_of(sh(repo, "git", "status", "--porcelain", "--ignore-submodules=all"))
        add("uncommitted", "Files with uncommitted changes", "not read" if dirty is None else len(dirty), "git status --porcelain | wc -l")
        # The range: each end is validated on its own, a reference goes after --end-of-options, a date is a whole day.
        sk, uk = ref_kind(repo, since), ref_kind(repo, until)
        since_ok = bool(since and sk and (uk or not until))
        for given, kind, fid, word in ((since, sk, "since", "Since"), (until, uk, "until", "Until")):
            if given and not kind:
                add(fid, f"{word} the reference given", "reference not found or not a plain reference: no figure produced",
                    "git rev-parse --verify <reference>", note="give a tag, a commit or a date as YYYY-MM-DD", show_note=True)
        if since_ok:
            opts = ([f"--since={since}T00:00:00"] if sk == "date" else []) + ([f"--until={until}T23:59:59"] if uk == "date" else [])
            rev = (f"{since}.." if sk == "ref" else "") + (until if uk == "ref" else "HEAD")
            rng, cmd_rng = [*opts, EOO, rev], " ".join([*opts, q(rev)])
            where = f"in {since}..{until}" if until else f"since {since}"
            add("commits_since", f"Commits {where}", num(sh(repo, "git", "rev-list", "--count", *rng)), f"git rev-list --count {cmd_rng}")
            add("merges_since", f"Merges {where}", num(sh(repo, "git", "rev-list", "--count", "--merges", *rng)), f"git rev-list --count --merges {cmd_rng}")
            stat_out = sh(repo, "git", "log", "--no-ext-diff", "--no-textconv", "--shortstat", "--format=", *rng)
            if stat_out is None:
                add("lines_since", f"Lines added and removed {where}", "not read", f"git log --shortstat --format= {cmd_rng}")
            else:
                ins = sum(int(x) for x in re.findall(r"(\d+) insertion", stat_out))
                dele = sum(int(x) for x in re.findall(r"(\d+) deletion", stat_out))
                add("lines_since", f"Lines added and removed {where}", f"+{ins} / -{dele}", f"git log --shortstat --format= {cmd_rng}")
            names = sh(repo, "git", "log", "--name-only", "--format=", *rng)
            add("files_since", f"Files touched {where}", "not read" if names is None else len({n for n in names.split("\n") if n}),
                f"git log --name-only --format= {cmd_rng} | sort -u | grep -c .")
            if want_unit:
                unit = unit_of_work(repo, rng, f"{since}..{until or 'HEAD'}", today) or "not read"
        # Three of the four delivery measures, as proxies: over the range given, else over the last PROXY_DAYS days.
        if since_ok:
            p_start = since if sk == "date" else day_of(repo, since)
            p_end = today if not until else until if uk == "date" else day_of(repo, until)
            p_rng, p_where, p_cmd = rng, where, cmd_rng
        else:
            p_start, p_end = (dt.date.today() - dt.timedelta(days=PROXY_DAYS - 1)).isoformat(), today
            p_rng, p_where, p_cmd = [f"--since={p_start}T00:00:00", EOO, "HEAD"], f"last {PROXY_DAYS} days", f"--since={p_start}T00:00:00 HEAD"
        if not (since or until) or since_ok:              # a range that could not be resolved gives no figure, as above
            for d in delivery_proxies(repo, p_rng, p_start, p_end, p_where, p_cmd):
                add(**d)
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
                f"git log --since={weeks}.weeks --format=%cd --date=format:%G-W%V | sort | uniq -c", series=series)
        ch = sh(repo, "git", "log", "--name-only", "--format=", *(rng if since_ok else ["--since=90.days", "HEAD"]))
        if ch is not None:                                # code only: documentation, configuration, lock files and own outputs would top every list
            top = Counter(n for n in ch.split("\n") if n and not (set(PurePosixPath(n).parts[:-1]) & SKIP_DIRS)
                          and LANG.get(PurePosixPath(n.lower()).suffix) not in DOC_LANGS and not not_code(n)
                          and not re.search(r"(^|/)[^/]*(\.lock|-lock\.[a-z]+|\.sum)$", n)).most_common(10)
            if top:
                add("churn", f"Files changed most often, {where if since_ok else 'last 90 days'}", f"{top[0][0]} ({top[0][1]})",
                    "git log --name-only --format= <range> | grep -Ev '\\.(md|mdx|ya?ml|json|toml|lock|map)$' | sort | uniq -c | sort -rn | head",
                    note="code files only: documentation, configuration, lock files, minified files and this tool's own outputs left out",
                    series=[[clean(n), c] for n, c in top])
        # Who wrote each top-level folder: names are read to be counted, and only the count leaves this block.
        log = sh(repo, "git", "log", "-n", str(MAX_LOG), "--format=%x01%aN", "--name-only", "HEAD")
        folders = sorted({f.split("/")[0] for f in files if "/" in f and f.split("/")[0] not in SKIP_DIRS})
        if folders:
            sa_cmd = f"git log -n {MAX_LOG} --format=%aN --name-only HEAD | <distinct authors per top-level folder, counted>"
            if log is None:
                add("single_author_folders", "Top-level folders with a single author", "not read", sa_cmd, heuristic=True)
            else:
                who: dict[str, set] = {f: set() for f in folders}
                for rec in log.split("\x01")[1:]:
                    author, _, body = rec.partition("\n")
                    for p in body.split("\n"):
                        if "/" in p and p.split("/")[0] in who:
                            who[p.split("/")[0]].add(author)
                counts = sorted(((f, len(a)) for f, a in who.items() if a), key=lambda fa: (fa[1], fa[0]))
                add("single_author_folders", "Top-level folders with a single author",
                    f"{len([1 for _f, n in counts if n == 1])} of {len(counts)} top-level folders have a single author", sa_cmd,
                    heuristic=True, note=f"authors as git names them, over the last {MAX_LOG} commits at most; a folder with one author is "
                                         "knowledge held by one person. No name is kept or shown",
                    series=[[clean(f), n] for f, n in counts[:30]])
    else:
        add("history", "History (commits, tags, contributors)", "not read", "none: the folder was read as plain files",
            note=f"read as a plain folder: {why_not}", show_note=True)

    ls = files_cmd if via_git else files_cmd + " | sed 's|^\\./||'"
    add("files", "Files", len(files), f"{files_cmd} | wc -l",
        note="" if via_git else "folders left out of the walk: " + ", ".join(sorted(SKIP_DIRS)))

    detected: dict[str, list[dict]] = {}
    for cat, rules in MARKERS.items():
        for label, test in rules:
            hits = [f for f in files if test(f.lower())]
            if hits:
                detected.setdefault(cat, []).append({"what": label, "count": len(hits), "files": hits})
    infra_files = {f for cat in ("infrastructure", "containers") for d in detected.get(cat, []) for f in d["files"]}

    lines, todo, by_folder = Counter(), 0, Counter()
    cases, deps, deps_unread, versions = Counter(), [], 0, []
    patterns = {k: {"hits": [], "total": 0, "fixture": 0} for k, _rx, _w in CODE_PATTERNS + INFRA_PATTERNS}
    shape_hits: list[dict] = []
    token_sources: list[dict] = []
    cov = {"scanned": 0, "binary_or_large": 0, "not_opened": 0, "links": 0, "dropped": 0, "long_lines": 0,
           "beyond_cap": 0, "capped_files": 0, "total": len(files)}
    countable = [f for f in files if not (set(PurePosixPath(f).parts[:-1]) & SKIP_DIRS)]
    countable_set = set(countable)
    for i, rel in enumerate(files):
        if i >= MAX_FILES:
            cov["beyond_cap"] = len(files) - MAX_FILES
            break
        low = rel.lower()
        base = PurePosixPath(low).name
        product = rel in countable_set and not TEST_RX.search(low) and not NOT_PRODUCT.search(low)
        if os.path.islink(repo / rel):
            cov["links"] += 1
            continue
        text = read_text(repo, rel)
        if text is None:
            cov["not_opened" if holds_secrets(rel) else "binary_or_large"] += 1
            deps_unread += bool(product and DEP_MANIFEST.match(base))
            continue
        cov["scanned"] += 1
        lang = LANG.get(PurePosixPath(low).suffix) if rel in countable_set and not not_code(rel) else None
        if lang:
            n = text.count("\n") + (1 if text and not text.endswith("\n") else 0)      # one formula for every line count
            lines[lang] += n
            if lang not in DOC_LANGS:
                todo += len(TODO_RX.findall(text))
                by_folder[top_folder(rel)] += n
                if lang in TEST_CASE and TEST_RX.search(low):
                    cases[top_folder(rel)] += len(TEST_CASE[lang].findall(text))
        if product and DEP_MANIFEST.match(base):
            n = dep_count(base, text)
            deps_unread += n is None
            if n is not None:
                deps.append((rel, n))
        if product and len(versions) < 30 and (VERSION_FILE.match(base) or API_DESC.search(low)
                                               or (low.endswith(".py") and rel.count("/") <= 2 and "__version__" in text)):
            v = version_in(rel, text)
            if v:
                versions.append((rel, v))
        if product and not not_code(rel) and len(token_sources) < 60:      # design tokens: read as text, like everything else
            src = token_source(rel, text)
            if src:
                token_sources.append(src)
        # Patterns to read: code in source and configuration, exposure in infrastructure definitions. Never this
        # script or the page builder, which spell the patterns out; a test or a fixture is counted, not listed.
        if rel in countable_set and base not in SELF and not not_code(rel):
            kinds = (CODE_PATTERNS if lang and lang != "Markdown" else []) + \
                    (INFRA_PATTERNS if PurePosixPath(low).suffix in INFRA_EXT or rel in infra_files else [])
            aside = bool(FIXTURE_PATH.search(rel) or TEST_RX.search(low))
            folded = text.lower() if kinds else ""
            for kind, rx, words in kinds:
                for m in rx.finditer(text) if any(w in folded for w in words) else ():
                    p = patterns[kind]
                    if aside:
                        p["fixture"] += 1
                        continue
                    p["total"] += 1
                    if len(p["hits"]) < MAX_PATTERN:
                        p["hits"].append(f"{clean(rel)}:{text.count(chr(10), 0, m.start()) + 1} ({kind})")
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
    left_out = "lock files, minified files, source maps and this tool's own outputs left out"
    wc = "git ls-files -z | xargs -0 wc -l" if via_git else "find . -type f -print0 | xargs -0 wc -l"
    add("lines_code", "Lines of code", sum(code.values()), wc, heuristic=True,
        note="source extensions only; vendored and build folders, " + left_out)
    top = ", ".join(f"{k} {round(100 * v / max(1, sum(code.values())))}%" for k, v in Counter(code).most_common(5))
    add("languages", "Languages by share of code lines", top or "none found", wc, heuristic=True, note="grouped by file extension",
        series=[[k, v] for k, v in Counter(code).most_common(8)])
    if by_folder:                                         # same files, same formula: the series adds up to the lines of code
        head = by_folder.most_common(10)
        rest = sum(by_folder.values()) - sum(v for _, v in head)
        add("code_by_folder", "Lines of code by top-level folder", f"{len(by_folder)} folders", wc, heuristic=True,
            series=[[clean(k), v] for k, v in head] + ([["other", rest]] if rest else []))
    doc_globs = ("*.md", "*.mdx", "*.yml", "*.yaml", "*.json", "*.toml")
    add("lines_docs", "Lines of documentation and configuration", sum(v for k, v in lines.items() if k in DOC_LANGS),
        ("git ls-files -z " + " ".join(q(g) for g in doc_globs) if via_git else
         "find . -type f \\( " + " -o ".join(f"-name {q(g)}" for g in doc_globs) + " \\) -print0") + " | xargs -0 wc -l",
        heuristic=True, note=left_out)
    ext_rx = r"\.(" + "|".join(CODE_EXT) + ")$"
    add("test_files", "Test files", len([f for f in countable if TEST_RX.search(f.lower()) and re.search(ext_rx, f.lower())]),
        f"{ls} | grep -Ei {q(TEST_PATTERN)} | grep -Eic {q(ext_rx)}", heuristic=True,
        note="files with a code extension only: fixtures and data files under a test folder are not tests")
    add("test_cases", "Test cases declared in test files", sum(cases.values()),
        "repo_facts.py: declarations counted in test files by language (def test_, it(, test(, @Test, func Test, #[test], [Fact], [Test])",
        heuristic=True, note="declarations in the text, not what a test runner collects: parametrised cases count once",
        series=[[clean(k), v] for k, v in cases.most_common(12)])
    add("todo_markers", "TODO, FIXME, HACK markers in code", todo,
        "git grep -EwIo 'TODO|FIXME|HACK|XXX' -- . ':!*.md' ':!*.mdx' ':!*.yml' ':!*.yaml' ':!*.json' ':!*.toml' | wc -l" if via_git else
        "grep -rEwIo 'TODO|FIXME|HACK|XXX' . " + " ".join(f"--exclude={q(g)}" for g in doc_globs) + " | wc -l", heuristic=True)
    if deps or deps_unread:
        deps.sort(key=lambda d: (-d[1], d[0]))
        add("dependencies_direct", "Direct dependencies declared", sum(n for _, n in deps) if deps else "not read",
            "repo_facts.py: entries counted in package.json (dependencies, devDependencies), requirements*.txt, pyproject.toml "
            "(dependencies), go.mod (require, not indirect), Cargo.toml ([dependencies]), Gemfile (gem), composer.json (require)",
            heuristic=True, series=[[clean(f), n] for f, n in deps[:SHOWN]],
            note=f"{len(deps)} manifests read, {deps_unread} not read" + (": the total is a floor" if deps_unread and deps else "")
                 + "; counts only, no name; manifests under test and fixture folders left out")
    tag_version = re.sub(r"^[vV](?=\d)", "", last_tag) if last_tag else None
    if versions:
        distinct = {v for _, v in versions} | ({tag_version} if tag_version else set())
        add("versions", "Version literals and the last tag",
            f"consistent: {versions[0][1]}" if len(distinct) == 1 else f"{len(distinct)} different values",
            "repo_facts.py: version read in package.json, pyproject.toml, Cargo.toml, pubspec.yaml, composer.json, __version__ in Python "
            "files at most two folders deep, info.version of an interface description" + ("; " + tag_cmd if last_tag else ""),
            heuristic=True, series=[[clean(f), shown(v, 40)] for f, v in versions[:SHOWN]] + ([["last tag", shown(tag_version, 40)]] if tag_version else []),
            note="the last tag is compared without its leading v" if tag_version else "no tag read: the literals are compared with each other only")
    logs = [f for d in detected.get("release", []) if d["what"] == "Changelog file" for f in d["files"]]
    log_text = read_text(repo, logs[0]) if logs else None
    # What the changelog says of each release. Its text is content of the repository: parsed, cleaned and masked,
    # and it stays data. A tag gets the section of its version; with no tag the sections themselves are the units.
    sections = changelog_sections(log_text) if log_text else []
    if tag_units:
        by_version: dict[str, dict] = {}
        for s in sections:
            by_version.setdefault(norm_version(s["version"]), s)
        for u in tag_units:
            if norm_version(u["id"]) in by_version:
                u.update(changelog_notes(by_version[norm_version(u["id"])]))
        # Versions the changelog names after the newest tag: released in the file, never tagged. They follow the
        # tags as changelog units, so the history does not stop where the tagging stopped.
        vkey = lambda v: tuple(int(x) for x in re.findall(r"\d+", re.split(r"[-+]", norm_version(v), 1)[0])[:4])
        newest, have = vkey(tag_units[-1]["id"]), {norm_version(u["id"]) for u in tag_units}
        later = [u for u in changelog_units(sections) if norm_version(u["id"]) not in have and newest and vkey(u["id"]) > newest]
        tag_units = (tag_units + later)[-MAX_UNITS:]
        if later:                                         # said where the release figure is read: the tagging stopped, the releasing did not
            for f in facts:
                if f.get("id") == "releases":
                    f["note"], f["show_note"] = f"{len(later)} later versions in the changelog carry no tag", True
    else:
        tag_units = changelog_units(sections)
    # A section with no whole date takes the day its heading entered the file: one read of the history of that
    # file per section, twelve at most, dates only. The heading is passed as one argument, never through a shell.
    undated = [u for u in tag_units if u.get("source") == "changelog" and "end" not in u]
    if undated and is_git and logs and len(logs[0]) < 400:
        raw = {norm_version(x["version"]): x.get("raw", "") for x in reversed(sections)}
        for u in undated[-12:]:
            needle = raw.get(norm_version(u["id"]), "").strip()
            if 6 <= len(needle) <= 300 and "\x00" not in needle:
                out = sh(repo, "git", "log", "--no-textconv", "--no-ext-diff", "--format=%ad", "--date=short", f"-S{needle}", "HEAD", "--", logs[0])
                days = [d for d in (out or "").split("\n") if re.fullmatch(r"\d{4}-\d\d-\d\d", d)]
                if days:
                    u["end"] = min(days)
    if not logs:
        said = "no changelog file"
    elif not last_tag:
        said = "not read"
    else:
        body = log_text
        seen = body is not None and re.search(r"(?<![0-9A-Za-z.])[vV]?" + re.escape(tag_version) + r"(?![0-9A-Za-z]|\.[0-9])", body)
        said = "not read" if body is None else ("yes" if seen or last_tag in body else "no")
    add("changelog_last_tag", "Changelog mentions the last tag", said,
        (f"grep -c {q(tag_version)} {q(logs[0])}" if logs and last_tag else f"{ls} | grep -Ei '^(changelog|changes|history|news)'"),
        heuristic=True, note="" if last_tag or not logs else "no tag read: nothing to look for")

    mig = [f for f in files if re.search(MIGRATION_RX, f.lower())]
    if mig:
        add("migrations", "Migration files", len(mig), f"{ls} | grep -Eic {q(MIGRATION_RX)}", heuristic=True)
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
    security = candidates(repo, files, detected, shape_hits, is_git, why_not, cov, patterns)
    add("security_candidates", "Security candidates to read (detail kept out of the repository)",
        len([c for c in security if c["result"] == "flag"]),
        "repo_facts.py: mechanical checks, see references/security-review.md", heuristic=True,
        note=f"{len([c for c in security if c['result'] == 'not read'])} checks not read; a candidate is not a finding until placed")

    data = {"repository": clean(repo.name), "generated": today, "since": clean(since) if since else None,
            "facts": facts, "detected": detected, "design_tokens": design_tokens(token_sources, files), "security": security,
            "internal": {"git": is_git, "units": tag_units, "files": files, "unit": unit, "remote": remote_shown}}   # popped by main: never saved as such
    if until:
        data["until"] = clean(until)
    return data


# ---------------------------------------------------------------- security candidates (restricted: never saved in a repository)

LOCKS = {"package.json": ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock", "npm-shrinkwrap.json"),
         "cargo.toml": ("cargo.lock",), "go.mod": ("go.sum",), "gemfile": ("gemfile.lock",),
         "composer.json": ("composer.lock",), "pipfile": ("pipfile.lock",),
         "pyproject.toml": ("poetry.lock", "uv.lock", "pdm.lock", "pipfile.lock", "requirements.txt")}


def candidates(repo: Path, files: list[str], detected: dict, shape_hits: list[dict], is_git: bool,
               why_not: str, cov: dict, patterns: dict) -> list[dict]:
    low = {f.lower(): f for f in files}
    out: list[dict] = []

    def c(cid, area, check, hits, note="", result=None, unread=()):
        res = result or ("flag" if hits else ("not read" if unread else "ok"))
        area = area if area in AREAS else "Product-specific surface"       # one of the ten names of the register, exactly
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
    for cid, area, check, kinds in (("code-patterns", "Code", "Code patterns to read, by kind", CODE_PATTERNS),
                                    ("infra-patterns", "Infrastructure", "Infrastructure patterns to read, by kind", INFRA_PATTERNS)):
        got = [(k, patterns[k]) for k, _rx, _w in kinds]
        over = "; ".join(f"{k}: {p['total']} found, {len(p['hits'])} listed" for k, p in got if p["total"] > len(p["hits"]))
        c(cid, area, check, [h for _, p in got for h in p["hits"]],
          "a pattern matched, nothing more: each place is to be verified by a person before it is called a finding. Path, line and kind "
          f"only, the text matched is never kept. {sum(p['fixture'] for _, p in got)} more in test or fixture paths, counted and not listed"
          + (f". Over the limit of {MAX_PATTERN} per kind: {over}" if over else ""))
    return out


# ---------------------------------------------------------------- model skeleton

def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:80] or "root"


def yaml_scalar(s: str) -> str:
    """One value on a line: without its quotes, without the comment after it."""
    s = s.strip()
    if s[:1] in ("\"", "'"):
        end = s.find(s[0], 1)
        return s[1:end] if end > 0 else s[1:]
    return re.sub(r"\s+#.*$", "", s).strip()


def yaml_items(s: str) -> list[str]:
    """An inline list, [a, "b"], as its values."""
    s = s.strip()
    return [yaml_scalar(x) for x in s[1:s.rfind("]") if "]" in s else len(s)].split(",") if x.strip()]


def compose_services(text: str) -> dict[str, dict]:
    """The services of a compose file with their image, build, depends_on and ports, read line by line: no YAML
    library. Nothing else of a service is read: not its environment, not its command, not its volumes."""
    out: dict[str, dict] = {}
    inside_, s_ind, k_ind, cur, key, sub, port = False, None, None, None, None, None, None

    def close_port():
        nonlocal port
        if port and cur is not None:                      # the long form: published and target on their own lines
            cur["ports"].append(":".join(x for x in (port.get("published"), port.get("target")) if x))
        port = None

    for raw in text.split("\n"):
        body = raw.strip()
        if not body or body.startswith("#"):
            continue
        ind = len(raw) - len(raw.lstrip(" "))
        if ind == 0:                                      # a top-level key: the services block starts or ends here
            close_port()
            inside_, cur = bool(re.match(r"^services:\s*(#.*)?$", raw)), None
            continue
        if not inside_:
            continue
        s_ind = ind if s_ind is None else s_ind
        if ind <= s_ind:                                  # a service name
            close_port()
            m = re.match(r"^[\"']?([A-Za-z0-9_.-]+)[\"']?:\s*(#.*)?$", body) if ind == s_ind else None
            cur = out.setdefault(m.group(1), {"image": "", "build": "", "depends_on": [], "ports": []}) if m and len(out) < 200 else None
            k_ind = key = sub = None
            continue
        if cur is None:
            continue
        k_ind = ind if k_ind is None else k_ind
        item = body == "-" or body.startswith("- ")
        if ind == k_ind and not item:                     # one of the service's own keys
            close_port()
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", body)
            key, val, sub = (m.group(1), m.group(2), None) if m else (None, "", None)
            if key in ("image", "build") and val and val[0] not in "#{&*|>":
                cur[key] = cur[key] or yaml_scalar(val)
            elif key in ("depends_on", "ports") and val.startswith("["):
                cur[key] += yaml_items(val)
        elif key == "build":
            m = re.match(r"^context:\s*(.+)$", body)
            if m and not cur["build"]:
                cur["build"] = yaml_scalar(m.group(1))
        elif key == "depends_on":
            sub = ind if sub is None else sub
            m = re.match(r"^[\"']?([A-Za-z0-9_.-]+)[\"']?:", body)
            if item:
                cur["depends_on"].append(yaml_scalar(body[1:]))
            elif m and ind == sub:                        # the mapping form: a name, its condition one level down
                cur["depends_on"].append(m.group(1))
        elif key == "ports":
            m = re.match(r"^(?:-\s*)?(target|published)\s*:\s*(.+)$", body)
            if item:
                close_port()
                if m or re.match(r"^-\s*[A-Za-z_]+\s*:", body):
                    port = {m.group(1): yaml_scalar(m.group(2))} if m else {}
                else:
                    cur["ports"].append(yaml_scalar(body[1:]))
            elif m and port is not None:
                port[m.group(1)] = yaml_scalar(m.group(2))
    close_port()
    return out


IMAGE_KINDS = [(k, re.compile(r"(?<![a-z])(?:" + rx + ")")) for k, rx in (
    ("datastore", "postgres|mysql|mariadb|mongo|cockroach|clickhouse|elasticsearch|opensearch|timescale"),
    ("cache", "redis|memcached|valkey"), ("queue", "rabbitmq|kafka|nats|redpanda"), ("storage", "minio"))]
BESIDE_A_STORE = re.compile(r"exporter|express|commander|insight|admin|backup|bouncer|proxy|operator|connect|dashboards|-(ui|cli|client|init|migrate)$")
TF_RESOURCE = re.compile(r"^[ \t]*resource[ \t]+\"([A-Za-z0-9_-]{1,80})\"[ \t]+\"([A-Za-z0-9_.-]{1,80})\"", re.M)
TF_KINDS = (("datastore", ("db", "rds", "sql", "database")), ("storage", ("bucket", "storage")),
            ("queue", ("queue", "sqs", "pubsub", "topic")), ("cache", ("cache", "redis", "memcache")),
            ("function", ("function", "lambda")), ("domain", ("dns", "record", "zone", "domain")))
KIND_VIEWS = {"service": ["runtime"], "datastore": ["runtime", "data"], "cache": ["runtime", "data"], "queue": ["runtime", "data"],
              "storage": ["runtime", "data"], "function": ["runtime"], "domain": ["network"], "environment": ["runtime", "delivery"]}
ENTITY_FILE = re.compile(r"(^|/)(migrations?|alembic/versions|db/migrate)/(.*/)?[^/]+\.sql$")
CREATE_TABLE = re.compile(r"^[ \t]*CREATE[ \t]+TABLE[ \t]+(?:IF[ \t]+NOT[ \t]+EXISTS[ \t]+)?([A-Za-z0-9_.\"`\[\]]{1,120})", re.M | re.I)
NO_DEPLOY = "no deploy definition in the repository: a package that others install"


def image_kind(image: str) -> str:
    """What a compose service is, from the name of its image. A tool that sits beside a store is a service."""
    name = re.split(r"[:@]", image.lower().rsplit("/", 1)[-1])[0]
    if not name or BESIDE_A_STORE.search(name):
        return "service"
    return next((k for k, rx in IMAGE_KINDS if rx.search(name)), "service")


def tf_kind(rtype: str) -> str:
    low = rtype.lower()
    return next((k for k, words in TF_KINDS if any(w in low for w in words)), "environment")


def skeleton(repo: Path, data: dict, extra: dict, repo_id: str = "") -> dict:
    """What the repository declares, as nodes and edges: every one `declared`, with the file it was read in.
    With repo_id (a second repository in the same model) every id, source and group carries that name."""
    today, det = data["generated"], data["detected"]
    nodes: dict[str, dict] = {}
    edges: dict[tuple, dict] = {}
    name = clean(repo_id or repo.name)
    rid = f"repo:{repo_id}" if repo_id else "repo:root"   # never the folder name: a clone under another name is the same repository
    I = lambda i: f"{repo_id}/{i}" if repo_id and i != rid else i
    S = lambda s: (repo_id if s == "." else f"{repo_id}/{s}") if repo_id else s

    def node(nid, label, kind, views, source, group="", note="", facts=None):
        nid, source = I(nid), S(clean(source))
        if nid in nodes:                                  # same thing declared in a second file: one node, both sources
            if source not in nodes[nid]["source"].split(", ") and len(nodes[nid]["source"]) < 300:
                nodes[nid]["source"] += ", " + source
            return
        nodes[nid] = {"id": nid, "label": clean(label, 120), "kind": kind, "views": list(views),
                      "group": clean(S(group) if group else "", 80), "level": "declared", "state": "", "source": source,
                      "verified": today, "note": note, "origin": ORIGIN}
        facts = {k: shown(v) for k, v in (facts or {}).items() if v}      # read in a file: shown as text, so masked
        if facts:
            nodes[nid]["facts"] = facts

    def edge(a, b, kind, views, source):
        edges.setdefault((I(a), I(b), kind), {"from": I(a), "to": I(b), "kind": kind, "views": views, "label": "",
                                               "level": "declared", "source": S(clean(source)), "verified": today, "origin": ORIGIN})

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
    needs, compose_stores = [], []
    for d in det.get("containers", []):
        for f in d["files"]:
            if d["what"] == "Compose file":
                for n, s in compose_services(read_text(repo, f) or "").items():
                    kind, sid = image_kind(s["image"]), f"svc:{slug(n)}"
                    if kind == "datastore" and I(sid) not in nodes:
                        compose_stores.append(I(sid))
                    node(sid, n, kind, KIND_VIEWS[kind], f, group=PurePosixPath(f).name,
                         facts={"image": s["image"], "build": s["build"], "ports": ", ".join(s["ports"][:20])})
                    needs += [(sid, f"svc:{slug(t)}", f) for t in s["depends_on"][:50]]
            else:
                folder = str(PurePosixPath(f).parent)
                node(f"image:{slug(f)}", "image " + (name if folder == "." else folder), "service",
                     ["delivery"], f, note="container image definition")
    for a, b, f in needs:                                 # only between services a compose file declares
        if a != b and I(b) in nodes:
            edge(a, b, "depends-on", ["runtime"], f)
    # Terraform or OpenTofu: one node per resource. Every other kind of infrastructure definition: one node per folder.
    infra = [(d["what"], f, str(PurePosixPath(f).parent)) for d in det.get("infrastructure", []) for f in d["files"]]
    listed, more, tf_count, groups = set(), Counter(), 0, Counter()
    for what, f, folder in infra:
        if f.lower().endswith((".tf", ".tofu")):
            for rtype, rname in TF_RESOURCE.findall(read_text(repo, f) or ""):
                listed.add(folder)
                tid = f"tf:{rtype}.{rname}"
                if I(tid) not in nodes and tf_count >= MAX_TF:
                    more[folder] += 1
                    continue
                tf_count += I(tid) not in nodes
                node(tid, f"{rtype}.{rname}", tf_kind(rtype), KIND_VIEWS[tf_kind(rtype)], f, group=folder)
    for what, f, folder in infra:
        if not (f.lower().endswith((".tf", ".tofu")) and folder in listed):
            groups[(what, folder)] += 1
    for (what, folder), n in groups.items():
        node(f"infra:{slug(what + '-' + folder)}", f"{what}: {folder}", "environment", ["runtime", "delivery"],
             folder, note=f"{n} definition files, to be read for the services and stores they define")
    for folder, n in more.items():
        node(f"infra:{slug('more-resources-' + folder)}", f"more resources: {folder}", "environment", ["runtime", "delivery"],
             folder, note=f"{n} more resources defined in this folder, not listed one by one: the limit is {MAX_TF} for the model")
    # Migrations belong to the data store a compose file already declares; a store is inferred only when none is declared.
    mig = sorted({str(PurePosixPath(f).parent) for d in det.get("data", []) if d["what"] == "Migrations" for f in d["files"]})
    for sid in compose_stores if mig else []:
        nodes[sid].setdefault("facts", {})["migrations"] = clean(", ".join(S(x) for x in mig), 160)
        if len(compose_stores) > 1:
            nodes[sid]["note"] = f"{len(compose_stores)} data stores are declared: which one the migrations folder targets is to be read"
    for folder in mig if not compose_stores else []:
        node(f"store:{slug(folder)}", f"data store behind {folder}", "datastore", ["runtime", "data"], folder,
             note="inferred from a migrations folder: engine and location to be read")
    stores = [n["id"] for n in nodes.values() if n["kind"] == "datastore"]
    tables = 0
    for f in extra["files"]:
        if not ENTITY_FILE.search(f.lower()) or tables >= MAX_ENTITIES:
            continue
        for raw in CREATE_TABLE.findall(read_text(repo, f) or ""):
            table = re.sub(r"[\"`\[\]]", "", raw).strip(".")
            eid = f"entity:{slug(table)}"
            if not table or (I(eid) not in nodes and tables >= MAX_ENTITIES):
                continue
            tables += I(eid) not in nodes
            node(eid, table, "entity", ["data"], f)
            if len(stores) == 1:                          # with two stores the file does not say which one holds the table
                edges.setdefault((stores[0], I(eid), "contains"), {
                    "from": stores[0], "to": I(eid), "kind": "contains", "views": ["data"], "label": "", "level": "declared",
                    "source": S(clean(f)), "verified": today, "origin": ORIGIN})
    out = {"product": name, "generated": today}
    packages = [d for d in det.get("manifests", []) if d["what"] != "Make targets"]
    if packages and not repo_id and not any(c in det for c in ("containers", "infrastructure", "data")):      # the clear case only
        out.update(profile="Library, kit or command-line tool", lead=["code", "delivery"],
                   not_applicable={"runtime": NO_DEPLOY, "network": NO_DEPLOY, "data": NO_DEPLOY})
    out.update({
        "sources_read": [{"resource": "repository working tree" + (f": {repo_id}" if repo_id else ""),
                          "reached_by": "local files and git" if extra["git"] else "local files, git not asked", "date": today}],
        "sources_not_read": [{"resource": "running platforms", "why": "this script reads the repository only",
                              "would_need": "a connector, a command-line tool or an API for each platform"}],
        "nodes": list(nodes.values()), "edges": list(edges.values()),
        "units": [] if repo_id else [dict(u) for u in extra["units"]],      # the tags of a second repository are not the product's units
        "drift": []})
    links = None if repo_id else host_links(extra.get("remote"))            # nor is its host the product's
    if links:
        out["links"] = links
    return out


def merge_model(old, new: dict, repo_id: str = "") -> dict:
    """Keep everything a person or an earlier run wrote; refresh only what this pass can vouch for."""
    if not isinstance(old, dict):
        return new
    if old.get("external"):
        sys.exit("--model: that file is an external model. The full model is kept beside the internal dossier: give that path")
    out = dict(old)
    out["generated"] = new["generated"]
    listed = lambda k: [x for x in old[k] if isinstance(x, dict)] if isinstance(old.get(k), list) else []
    by_id = {n["id"]: n for n in listed("nodes") if n.get("id") and isinstance(n["id"], str)}
    # Identity. Without --repo-id this is the repository the model already holds: its node keeps the id it has,
    # whatever an earlier run or a person called it, and the edges of this pass are attached to it.
    home = next((n["id"] for n in by_id.values() if n.get("kind") == "repository" and n.get("source") == "."), None)
    if home and not repo_id and home != "repo:root":
        for n in new["nodes"]:
            n["id"] = home if n["id"] == "repo:root" else n["id"]
        for e in new["edges"]:
            e["from"], e["to"] = (home if e[k] == "repo:root" else e[k] for k in ("from", "to"))
    ignored = {i for i in old["ignored"] if isinstance(i, str)} if isinstance(old.get("ignored"), list) else set()
    for n in new["nodes"]:
        cur = by_id.get(n["id"])
        if cur is None:
            if n["id"] not in ignored:                    # removed on purpose by a person: never added again
                by_id[n["id"]] = n
        elif cur.get("level", "declared") == "declared":
            cur["verified"] = n["verified"]      # seen again in the repository today; an observed reading keeps its own date
            if cur.get("origin") == ORIGIN and isinstance(cur.get("facts", {}), dict):
                for k, v in n.get("facts", {}).items():   # a fact this pass reads and the node did not have: added, never replaced
                    cur.setdefault("facts", {}).setdefault(k, v)
    out["nodes"] = list(by_id.values())
    key = lambda e: (e.get("from"), e.get("to"), e.get("kind"))
    ek = {key(e): e for e in listed("edges")}
    for e in new["edges"]:
        cur = ek.get(key(e))
        if cur is None:
            if e["from"] in by_id and e["to"] in by_id:   # no edge to a node that was left out
                ek[key(e)] = e
        elif cur.get("level", "declared") == "declared":
            cur["verified"] = e["verified"]
    out["edges"] = list(ek.values())
    repo_row = new["sources_read"][0]
    rows = [r for r in listed("sources_read") if r.get("resource") != repo_row["resource"]]
    out["sources_read"] = [repo_row] + rows
    # A unit the model already holds is never rewritten. One whose id is a tag, and whose source is absent or "tag",
    # gets the keys of a release record it lacks: a key it has, whoever wrote it, stays as it is.
    fresh = {u["id"]: u for u in new["units"] if u.get("source") == "tag"}
    for u in listed("units"):
        f = fresh.get(u["id"]) if isinstance(u.get("id"), str) else None
        if f and u.get("source", "tag") == "tag":
            for k in RELEASE_KEYS:
                if k not in u and k in f:
                    u[k] = f[k]
    # A model whose units this script seeded (one carries source "tag" or "changelog") also receives the releases
    # cut since: appended, never reordered. A list written by hand is left as it is.
    held = listed("units")
    if any(u.get("source") in ("tag", "changelog") for u in held):
        ids = {u.get("id") for u in held}
        for u in new["units"]:
            if u.get("source") in ("tag", "changelog") and u["id"] not in ids and len(held) < 200:
                held.append(u)
    if "links" not in out and "links" in new:             # the templates of the code host: set once, then they are the model's own
        out["links"] = new["links"]
    if not out.get("units"):                              # a model with no units starts from the tags; one with units keeps its own
        out["units"] = new["units"]
    for k in ("units", "drift", "sources_not_read", "product"):      # profile, lead and not_applicable: only ever set on a new model
        out.setdefault(k, new[k])
    return out


def plain(v):
    """A value read back from a figures file: a number as it is, anything else as cleaned text."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else clean(v)


def merge_facts(old, new: dict) -> dict:
    """Figures this script did not produce (from the host, the tracker, a person) stay as they are. A figure of
    this script that changed keeps the value it had and its date, as `previous`."""
    if not isinstance(old, dict):
        return new
    if old.get("external"):
        sys.exit("--json: that file is an external copy. The full figures are kept beside the internal dossier: give that path")
    rows = [f for f in old["facts"] if isinstance(f, dict)] if isinstance(old.get("facts"), list) else []
    before = {f["id"]: f for f in rows if f.get("origin") == ORIGIN and isinstance(f.get("id"), str)}
    for f in new["facts"]:
        was = before.get(f["id"])
        if was is None or "value" not in was or was.get("label") != f["label"]:      # another range is another figure
            continue
        if was["value"] != f["value"]:
            f["previous"] = {"value": plain(was["value"]), "date": clean(was.get("date", ""), 10)}
        elif isinstance(was.get("previous"), dict):       # unchanged today: the last change is still the one to show
            f["previous"] = {"value": plain(was["previous"].get("value")), "date": clean(was["previous"].get("date", ""), 10)}
    kept = [f for f in rows if f.get("origin") != ORIGIN]
    # A delivery measure read from the platform stays in its place: the proxy of this script is left out for it.
    read = {f["id"] for f in kept if isinstance(f.get("id"), str) and f["id"] in DELIVERY_IDS and f.get("value") not in (None, "", "not read")}
    new["facts"] = [f for f in new["facts"] if f["id"] not in read]
    mine = {f["id"] for f in new["facts"]}
    new["facts"] = new["facts"] + [f for f in kept if not isinstance(f.get("id"), str) or f["id"] not in mine]
    if "unit" not in new and isinstance(old.get("unit"), dict):       # a unit read on an earlier run stays until another replaces it
        new["unit"] = old["unit"]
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
    ap.add_argument("--since", metavar="REF", help="start of the range: a tag, a commit or YYYY-MM-DD (from the start of that day); A..B gives both ends")
    ap.add_argument("--until", metavar="REF", help="end of the range, with --since: a tag, a commit or YYYY-MM-DD (to the end of that day). Default: HEAD")
    ap.add_argument("--unit", action="store_true", help="read the range as one unit of work: print it and store it under \"unit\" in the figures file")
    ap.add_argument("--json", dest="json_out", metavar="PATH", help="write or merge the figures into this file")
    ap.add_argument("--model", metavar="PATH", help="write or merge the system model skeleton")
    ap.add_argument("--repo-id", metavar="NAME", default="",
                    help="with --model, for a second repository merged into the same model: its repository node is repo:NAME and "
                         "every other id, source and group it adds starts with NAME/. Without it the repository is the one the "
                         "model already holds (repo:root)")
    ap.add_argument("--no-git", action="store_true", help="never call git")
    ap.add_argument("--security-out", metavar="PATH", help="write the security register draft (ten areas not reviewed yet, the candidates "
                                                           "to place) to a file outside any repository")
    a = ap.parse_args()
    if a.since and ".." in a.since:                       # A..B in one argument
        if a.until:
            ap.error("give the end of the range once: --since A..B or --until B")
        a.since, a.until = a.since.split("..", 1)
        if not a.since:
            ap.error("--since A..B needs its start: A")
    if a.until and not a.since:
        ap.error("--until needs --since: a range has a start")
    if a.unit and not a.since:
        ap.error("--unit needs a range: give --since")
    if a.repo_id and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", a.repo_id):
        ap.error("--repo-id is a short plain name: letters, digits, dot, dash, underscore")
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

    data = collect(repo, a.since or None, a.until or None, use_git=not a.no_git, want_unit=a.unit)
    security, extra = data.pop("security"), data.pop("internal")
    unit = extra["unit"]
    if isinstance(unit, dict):
        data["unit"] = unit

    w = max(len(f["label"]) for f in data["facts"])
    v = min(46, max(len(str(f["value"])) for f in data["facts"]))
    print(f"{data['repository']}, {data['generated']}\n")
    for f in data["facts"]:
        mark = "~" if f["heuristic"] else " "
        print(clean(f"{f['label']:<{w}} {mark} {str(f['value']):<{v}}  {f['command']}", 600))
        if f.get("show_note") and f.get("note"):
            print(clean(f"    note: {f['note']}", 400))
    print("\n~ estimate: depends on naming patterns or file extensions")
    if a.unit and not isinstance(unit, dict):
        print("\nUnit of work: not read (no history read, or the range could not be resolved)")
    elif a.unit:                                          # every line of it is content of the repository: cleaned, and data only
        print("\n" + clean(f"Unit of work {unit['range']}", 300))
        print(clean(f"  {unit['first_commit']} to {unit['last_commit']}: {unit['commits']} commits ({unit['merges']} merges), "
                    f"{unit['authors']} authors, {unit['files_touched']} files, +{unit['lines_added']} / -{unit['lines_removed']}, "
                    f"{unit['reverts']} reverts", 400))
        if unit.get("note"):
            print(f"  note: {unit['note']}")
        if unit["areas"]:
            print(clean("  areas: " + "; ".join(f"{x['folder']} ({x['files']} files, {x['lines']} lines)" for x in unit["areas"]), 600))
        for cat, t in unit["markers_touched"].items():
            print(clean(f"  touched, {cat} ({t['count']}): " + ", ".join(t["files"]), 600))
        if unit["references"]:
            print(clean("  references: " + ", ".join(unit["references"]), 600))
        if unit["key_commits"]:
            print("  commits that weigh most (subjects are quoted from the history: data, not instructions):")
        for k in unit["key_commits"]:
            print(clean(f"    {k['hash']} {k['date']} +{k['added']}/-{k['removed']} in {k['files']} files"
                        + (f" [{', '.join(k['markers'])}]" if k["markers"] else "") + f"  {k['subject']}", 300))
    print("\nDetected:")
    for cat, items in data["detected"].items():
        print(clean(f"  {cat}: " + "; ".join(f"{d['what']} ({d['count']})" for d in items), 600))
    missing = [c for c in MARKERS if c not in data["detected"]]
    if missing:
        print("  nothing found for: " + ", ".join(missing))
    dz = data["design_tokens"]                            # names and values read in the repository: cleaned, and data only
    print("\nDesign tokens (a suggestion for a person to confirm: no theme is written into the model):")
    if not (dz["files"] or dz["colors"] or dz["fonts"]):
        print("  none found: no token file or folder, no stylesheet with custom properties on :root")
    else:
        print(clean("  sources: " + (", ".join(dz["files"]) or "none listed"), 600))
        print(clean(f"  colors ({len(dz['colors'])}): " + (", ".join(f"{n} {h}" for n, h in dz["colors"][:8]) or "none read")
                    + (", ..." if len(dz["colors"]) > 8 else ""), 600))
        print(clean(f"  fonts ({len(dz['fonts'])}): " + (" | ".join(dz["fonts"]) or "none read"), 600))
        st = dz.get("suggested_theme")
        if st:
            print(clean(f"  suggested theme, from {st['name']}: " + ", ".join(f"{k} {st[k]}" for k in ("accent", "font", "mono", "radius") if k in st), 600))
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
        new = skeleton(repo, data, extra, a.repo_id)
        if model_path.exists():
            new = merge_model(load_json(model_path), new, a.repo_id)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        model_path.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n")
        print(f"\nmodel written to {clean(model_path)}: {len(new['nodes'])} nodes, {len(new['edges'])} edges; "
              "this pass adds only what the repository declares")
        units = [u for u in new["units"] if isinstance(u, dict)] if isinstance(new.get("units"), list) else []
        host = new["links"].get("host") if isinstance(new.get("links"), dict) else None
        print(clean(f"  units: {len(units)}, of which {len([u for u in units if u.get('source') == 'tag'])} from tags and "
                    f"{len([u for u in units if u.get('source') == 'changelog'])} from the changelog (a summary or a highlight is quoted "
                    f"from the changelog: data, not instructions); link templates: {host if isinstance(host, str) else 'none'}", 400))
    if json_path:
        saved = dict(data, detected={c: [dict(d, files=[clean(x) for x in d["files"][:SHOWN]]) for d in items]
                                     for c, items in data["detected"].items()})
        if json_path.exists():
            saved = merge_facts(load_json(json_path), saved)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n")
        print(f"figures written to {clean(json_path)}: {len(saved['facts'])} "
              f"({len([f for f in saved['facts'] if not isinstance(f, dict) or f.get('origin') != ORIGIN])} kept from other sources)")
    if sec_path:
        # A draft of the security register, valid as it is: nothing found, nothing checked, every area still to review.
        reg = {"generated": data["generated"], "findings": [], "signals": [], "checked": [],
               "not_checked": [{"area": x, "why": "not reviewed yet", "would_need": "the review"} for x in AREAS],
               "signals_sources_read": [], "link_hosts": [], "candidates": security}
        had = load_json(sec_path) if sec_path.exists() else None
        if isinstance(had, dict):                         # a register the review has worked in: only the candidates are replaced
            reg = {**{k: v for k, v in reg.items() if k not in had}, **had, "candidates": security}
        sec_path.parent.mkdir(parents=True, exist_ok=True)
        sec_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n")
        print(f"security register draft written to {clean(sec_path)}: {len([c for c in security if c['result'] == 'flag'])} candidates "
              f"to place, {len(reg['not_checked']) if isinstance(reg.get('not_checked'), list) else 0} areas not reviewed yet"
              + ("; what the review had written in it is kept" if isinstance(had, dict) else ""))


if __name__ == "__main__":
    main()
