"""Message files in every language, read as files: no browser. Standard library only.
  missing        a key of the base language that a language does not have (an extra key is a "look" line)
  empty          a key with an empty text, in any language
  untranslated   a text equal to the base language (keys matching same_ok are meant to be equal)
  placeholders   the placeholders of a text differ from the base: {name} and ICU arguments such as
                 {count, plural, ...}, {{name}}, %s and %(name)s
  glossary       a project term written in a way the glossary forbids, in the message files and in any other
                 file the config lists
The visual run in every language (overlap, overflow, contrast) is overlap.py, layout.py reflow and
contrast_on_image.py, with "languages" in the config.
Config, block "i18n": files ("messages/{lang}.json", a JSON file per language, nested or flat), base (the first
language), languages (codes; the codes of the top-level "languages" when absent), same_ok (regular expressions on
keys), glossary (each {"term", "never": ["wrong form", ...], "langs": [codes]}; forms are matched as whole words,
case sensitive), glossary_globs (other files to check, e.g. "docs/**/*.md").
  KIT_CONFIG=kit.config.json python3 i18n_keys.py"""
import glob, json, os, re, sys

C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
I = C.get("i18n") or {}

def flat(node, pre=""):
    if isinstance(node, dict): return {k2: v for k, x in node.items() for k2, v in flat(x, f"{pre}{k}.").items()}
    if isinstance(node, list): return {k2: v for i, x in enumerate(node) for k2, v in flat(x, f"{pre}{i}.").items()}
    return {pre[:-1]: node}

def holes(text):
    """The placeholders of a message, sorted: mustache, printf and ICU arguments (also inside plural and select branches)."""
    out = re.findall(r"\{\{\s*[\w.]+\s*\}\}", text); text = re.sub(r"\{\{\s*[\w.]+\s*\}\}", "", text)
    out += re.findall(r"%(?:\d+\$)?(?:\([\w.]+\))?[sdif]", text)
    def icu(msg):
        depth = start = 0
        for i, ch in enumerate(msg):
            if ch == "{":
                if depth == 0: start = i
                depth += 1
            elif ch == "}" and depth:
                depth -= 1
                if depth == 0:
                    inner = msg[start + 1:i]; name, _, rest = inner.partition(",")
                    if name.strip(): out.append("{" + name.strip() + "}")
                    branch = bstart = 0
                    for j, c in enumerate(rest):   # the branch messages of a plural or a select
                        if c == "{":
                            if branch == 0: bstart = j
                            branch += 1
                        elif c == "}" and branch:
                            branch -= 1
                            if branch == 0: icu(rest[bstart + 1:j])
    icu(text); return sorted(out)

def main():
    langs = I.get("languages") or [l["code"] for l in C.get("languages") or []]
    if not I.get("files") or not langs: print("FAIL not checked: the config has no i18n.files or no languages"); return False
    base = I.get("base", langs[0]); same_ok = [re.compile(x) for x in I.get("same_ok", [])]; n = {k: 0 for k in ("missing", "empty", "untranslated", "placeholders", "glossary")}; look = 0
    msgs = {}
    for lang in langs:
        path = I["files"].replace("{lang}", lang)
        if not os.path.isfile(path): print(f"FAIL {lang}: no message file at {path}"); n["missing"] += 1; continue
        msgs[lang] = {k: v for k, v in flat(json.load(open(path, encoding="utf-8"))).items() if isinstance(v, str)}
    if base not in msgs: return False
    for lang, m in msgs.items():
        for k, v in sorted(m.items()):
            if not v.strip(): n["empty"] += 1; print(f"FAIL {lang}: empty text at {k}")
        if lang == base: continue
        for k, v in sorted(msgs[base].items()):
            if k not in m: n["missing"] += 1; print(f"FAIL {lang}: missing key {k}"); continue
            if m[k] == v and re.search(r"[^\W\d_]{2}", v) and not any(r.search(k) for r in same_ok): n["untranslated"] += 1; print(f"FAIL {lang}: {k} is equal to {base}: {v[:50]!r}")
            if holes(m[k]) != holes(v): n["placeholders"] += 1; print(f"FAIL {lang}: placeholders of {k} differ: {base} has {holes(v)}, {lang} has {holes(m[k])}")
        for k in sorted(set(m) - set(msgs[base])): look += 1; print(f"look {lang}: key {k} is not in {base}")
    def terms(text, lang, where):
        for g in I.get("glossary", []):
            if lang and g.get("langs") and lang not in g["langs"]: continue
            for wrong in g.get("never", []):
                if re.search(r"(?<!\w)" + re.escape(wrong) + r"(?!\w)", text): n["glossary"] += 1; print(f"FAIL glossary: {where} writes {wrong!r}, the term is {g['term']!r}")
    for lang, m in msgs.items():
        for k, v in sorted(m.items()): terms(v, lang, f"{lang}: {k}")
    for path in [f for g in I.get("glossary_globs", []) for f in sorted(glob.glob(g, recursive=True))]:
        for no, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1): terms(line, "", f"{path}:{no}")
    print(f"i18n: languages {len(msgs)} · keys in {base} {len(msgs[base])} · " + " · ".join(f"{k} {v}" for k, v in n.items()) + f" · to look at {look}")
    return not any(n.values())

sys.exit(0 if main() else 1)
