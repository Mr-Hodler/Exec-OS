#!/usr/bin/env python3
"""Builds the cover image of this repository from the skills on disk.

    python3 scripts/build_hero.py            write assets/<name>-hero.svg and assets/<name>-social.svg
    python3 scripts/build_hero.py --check    exit 1 if the file on disk is not what this would write,
                                             or if a skill on disk is missing from the columns below

The cover lists every skill by name, so it is generated, never drawn by hand: a cover that shows
sixteen skills when the repository holds twenty-four is worse than no cover. Standard library only,
same input gives the same bytes. Text uses the system fonts, because an SVG shown by a code host
cannot load a web font.
"""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --- what this cover says (the only part that differs between repositories) -------------------
NAME = "Exec OS"
OUT = "assets/exec-os-hero.svg"
TAGLINE = "{count} Claude skills: the executive team that presents, runs and protects what Founder OS decides."
FOOT_LEFT = "Presents, operates and delivers. Nothing is sent, shared or signed without your yes."
FOOT_RIGHT = "Founder OS decides and designs"
THEME = {"bg": "#17181A", "ink": "#ECEAE4", "soft": "#B3AFA6", "muted": "#827E75", "line": "#2E2F33", "accent": "#E2743E"}
COLUMNS = [  # (heading, what the desk does, the skills in it)
    ("Capital", "raise it and report on it", ["investor-pitch-ops", "investor-relations-ops", "data-room-ops"]),
    ("Market", "what customers and partners see", ["collateral-pitch-ops", "product-demo", "partnership-ops"]),
    ("Legal", "prepared for counsel", ["corporate-legal", "funding-round-ops", "contract-ops", "ip-legal",
                                       "ma-ops", "compliance-ops"]),
    ("Design and engineering", "how it is used, what is built", ["ux-ui-design-ops", "engineering-stack-report"]),
    ("Security and quality", "audit it, attack it, use it", ["security-audit-ops", "pentest-ops",
                                                            "app-quality-ops", "test-quality-ops"]),
    ("Company", "files, team, access, money, inbox", ["workspace-ops", "functional-hr-ops", "onboarding-ops",
                                                        "finance-ops", "email-calendar-ops"]),
]
# -----------------------------------------------------------------------------------------------

W, H, PAD = 1280, 480, 56
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
         "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
         "twenty-one", "twenty-two", "twenty-three", "twenty-four", "twenty-five", "twenty-six", "twenty-seven",
         "twenty-eight", "twenty-nine", "thirty"]


def skills_on_disk() -> list[str]:
    return sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


def problems() -> list[str]:
    disk, shown = skills_on_disk(), [s for _, _, names in COLUMNS for s in names]
    out = [f"on disk, not on the cover: {s}" for s in disk if s not in shown]
    out += [f"on the cover, not on disk: {s}" for s in shown if s not in disk]
    out += [f"on the cover twice: {s}" for s in sorted(set(shown)) if shown.count(s) > 1]
    return out


def svg(social: bool = False) -> str:
    """The cover (1280 by 480, a rounded card) or the social preview (1280 by 640, full bleed)."""
    c, n = THEME, len(skills_on_disk())
    count_word = WORDS[n].capitalize() if n < len(WORDS) else str(n)
    h, dy = (640, 80) if social else (H, 0)
    # A column is as wide as its longest line needs, so no name reaches the next column on any font.
    need = [max(max(len(s) for s in names), int(len(about) * 0.72), int(len(head) * 1.1)) + 4
            for head, about, names in COLUMNS]
    unit = (W - 2 * PAD) / sum(need)
    xs = [PAD + unit * sum(need[:i]) for i in range(len(COLUMNS))]
    t = lambda x, y, s, size, fill, weight=400, family=SANS, anchor="start": (
        f'<text x="{x:.1f}" y="{y + dy}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')
    line = lambda y: f'<line x1="{PAD}" y1="{y + dy}" x2="{W - PAD}" y2="{y + dy}" stroke="{c["line"]}" stroke-width="1"/>'
    card = (f'<rect width="{W}" height="{h}" fill="{c["bg"]}"/>' if social else
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="16" fill="{c["bg"]}" stroke="{c["line"]}"/>')
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
         f'aria-labelledby="t d">',
         f'<title id="t">{escape(NAME)}: {n} skills</title>',
         f'<desc id="d">{escape(TAGLINE.format(count=count_word))} '
         + escape(" ".join(f"{h}: {', '.join(names)}." for h, _, names in COLUMNS)) + '</desc>',
         card,
         t(PAD, 94, NAME, 42, c["ink"], 600),
         t(PAD, 128, TAGLINE.format(count=count_word), 17, c["soft"]),
         t(W - PAD, 100, str(n), 68, c["accent"], 600, SANS, "end"),
         t(W - PAD, 128, "skills", 15, c["muted"], 400, SANS, "end"),
         line(176)]
    for x, (head, about, names) in zip(xs, COLUMNS):
        o.append(f'<circle cx="{x + 4:.1f}" cy="{176 + dy}" r="4" fill="{c["accent"]}"/>')
        o.append(t(x, 210, head, 15, c["ink"], 600))
        o.append(t(x, 230, about, 12, c["muted"]))
        for k, s in enumerate(names):
            o.append(t(x, 262 + k * 24, s, 13, c["ink"], 400, MONO))
    o += [line(424),
          t(PAD, 452, FOOT_LEFT, 13, c["soft"]),
          t(W - PAD, 452, FOOT_RIGHT, 13, c["muted"], 400, SANS, "end"),
          '</svg>']
    return "\n".join(o) + "\n"


def main(argv: list[str]) -> int:
    bad = problems()
    for b in bad:
        print("FAIL", b)
    if bad:
        return 1
    files = {OUT: svg(), OUT.replace("-hero.svg", "-social.svg"): svg(social=True)}
    if "--check" in argv:
        stale = [f for f, new in files.items()
                 if not (ROOT / f).exists() or (ROOT / f).read_text(encoding="utf-8") != new]
        for f in stale:
            print(f"FAIL {f} is not what scripts/build_hero.py writes: run it and commit the result")
        if not stale:
            print(f"ok   {OUT}: {len(skills_on_disk())} skills, as on disk")
        return 1 if stale else 0
    (ROOT / OUT).parent.mkdir(exist_ok=True)
    for f, new in files.items():
        (ROOT / f).write_text(new, encoding="utf-8")
        print(f"wrote {f}: {len(skills_on_disk())} skills")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
