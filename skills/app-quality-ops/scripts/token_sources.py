"""Two sources of design tokens, put in one common form (name, value) and compared. Standard library only.
Prints four lists: only in the first source, only in the second, same name with a different value, different name
with the same value. It is a list to decide by hand: nothing is corrected, and which source wins is the project's
rule, read from the config and printed with the list.
Config, block "token_sources": a and b (each {"name", "files": [globs], "format", "strip_prefix"}; format is "css"
for custom properties (--name: value), "json" for a token tree (a leaf, or an object with "value" or "$value"),
"regex" with "regex" (group 1 the name, group 2 the value); by default from the file extension), wins (the name of
the source the project says is right), ignore (regular expressions of names left out).
Values are compared after writing them one way: lower case, colours as #rrggbb, references to another token of the
same source resolved. Units are not converted: 16px and 1rem are two values.
  KIT_CONFIG=kit.config.json python3 token_sources.py"""
import glob, json, os, re, sys

C = json.load(open(os.environ.get("KIT_CONFIG", "kit.config.json")))
T = C.get("token_sources") or {}

def norm_name(n, strip=""):
    n = re.sub(r"[._/\s]+", "-", n.strip().lower()).strip("-")
    return n[len(strip):].lstrip("-") if strip and n.startswith(strip.lower()) else n

def norm_value(v):
    v = re.sub(r"\s+", " ", str(v).strip().lower()).rstrip(";").strip()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1); h = "".join(c * 2 for c in h) if len(h) in (3, 4) else h
        return "#" + (h[:6] if h[6:] in ("", "ff") else h)
    m = re.fullmatch(r"rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)\s*(?:[,/]\s*([\d.]+%?))?\s*\)", v)
    if m:
        a = m.group(4); alpha = 1.0 if a is None else float(a[:-1]) / 100 if a.endswith("%") else float(a)
        return "#" + "".join(f"{int(x):02x}" for x in m.group(1, 2, 3)) + ("" if alpha >= 0.999 else f"{round(alpha * 255):02x}")
    return re.sub(r"(?<![\d.])0+(\d)", r"\1", re.sub(r"(\.\d*?)0+(?=\D|$)", r"\1", v)).replace(". ", " ").rstrip(".") if re.match(r"^-?[\d.]", v) else v

def read(src):
    out = {}
    for f in sorted({f for g in src.get("files", []) for f in glob.glob(g, recursive=True)}):
        text = open(f, encoding="utf-8", errors="replace").read(); kind = src.get("format") or ("json" if f.endswith(".json") else "css")
        if kind == "json":
            def walk(node, path):
                if isinstance(node, dict):
                    leaf = node.get("$value", node.get("value"))
                    if leaf is not None and not isinstance(leaf, (dict, list)): out["-".join(path)] = leaf; return
                    for k, x in node.items():
                        if not k.startswith("$"): walk(x, path + [k])
                elif not isinstance(node, list): out["-".join(path)] = node
            walk(json.loads(text), [])
        else:
            rx = src["regex"] if kind == "regex" else r"--([\w-]+)\s*:\s*([^;}]+)"
            for name, value in re.findall(rx, re.sub(r"/\*.*?\*/", "", text, flags=re.S)): out[name] = value
    names = {norm_name(k, src.get("strip_prefix", "")): str(v) for k, v in out.items()}
    def resolve(v, depth=0):   # var(--x) and {group.x} point at another token of the same source
        m = re.fullmatch(r"\s*(?:var\(\s*--([\w-]+)\s*\)|\{([\w.-]+)\})\s*", v)
        key = norm_name(m.group(1) or m.group(2), src.get("strip_prefix", "")) if m else None
        return resolve(names[key], depth + 1) if key in names and depth < 10 else v
    return {k: norm_value(resolve(v)) for k, v in names.items() if not any(re.search(x, k) for x in T.get("ignore", []))}

def main():
    if not T.get("a") or not T.get("b"): print("FAIL not checked: the config has no token_sources.a and token_sources.b"); return False
    na, nb = T["a"].get("name", "a"), T["b"].get("name", "b"); a, b = read(T["a"]), read(T["b"])
    only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a)); diff = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    wins = T.get("wins"); rule = f"the project's rule: {wins} wins" if wins else "the config names no winning source (token_sources.wins): the owner decides each line"
    for k in diff: print(f"different value: {k}: {na} {a[k]} · {nb} {b[k]}")
    twin = 0; left_a, left_b = set(only_a), set(only_b)
    for v in sorted({a[k] for k in only_a} & {b[k] for k in only_b}):
        xa, xb = [k for k in only_a if a[k] == v], [k for k in only_b if b[k] == v]; twin += 1; left_a -= set(xa); left_b -= set(xb)
        print(f"different name, same value {v}: {na} {', '.join(xa)} · {nb} {', '.join(xb)}")
    for k in sorted(left_a): print(f"only in {na}: {k} = {a[k]}")
    for k in sorted(left_b): print(f"only in {nb}: {k} = {b[k]}")
    print(f"token sources: {na} {len(a)} · {nb} {len(b)} · same {len(set(a) & set(b)) - len(diff)} · different value {len(diff)} · different name same value {twin} · only in {na} {len(left_a)} · only in {nb} {len(left_b)}")
    if diff or only_a or only_b: print(f"to decide, nothing corrected; {rule}")
    return not (diff or only_a or only_b)

sys.exit(0 if main() else 1)
