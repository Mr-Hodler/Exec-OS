#!/usr/bin/env python3
"""Scan a contract for unfilled placeholders and for signs that it is not in final form.

    python3 scan_placeholders.py contract.docx
    python3 scan_placeholders.py signed.pdf --names "Company Name" --names "Name Surname"
    python3 scan_placeholders.py draft.md other.txt --context 60 --csv defects.csv
    python3 scan_placeholders.py --selftest

Reads .docx, .txt and .md, and .pdf when `pdftotext` is on the path. Reports, each with its
paragraph number, its clause where one can be worked out, and the words around it:

  bracket                  [...]                         blank          ___ or a dot leader
  XX                       XX, XXX'XXX, 202x             TBD            TBD, TBC, "to be determined"
  angle                    <...>                         instruction    "(insert the date)"
  currency with no amount  "CHF ___", "a fee of EUR per month"
  date left as a format    DD.MM.YYYY, 00/00/2020        template name  a name given with --names
  in a .docx also: tracked change, comment, hidden text

A blank that sits alone beside a signature label (Signature, Name, Title, Date, Place) is a
signature block: counted apart and ignored, unless --strict.

Exit 0: nothing found. Exit 1: at least one finding. Exit 2: a file could not be read.
Standard library only. The file is read and never changed; nothing in it is opened or followed.
A Word part that is not UTF-8, or that declares a document type or an entity, is refused.
The same file and arguments give the same output. --csv refuses to overwrite unless --force.
A clause number computed from Word's automatic numbering is a best effort: the paragraph number
is the exact place.
"""

import argparse
import contextlib
import csv
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
MAX_PART = 50 * 1024 * 1024
DOT = " \u00b7 "

CODES = ("CHF|EUR|USD|GBP|JPY|CNY|SEK|NOK|DKK|PLN|CZK|HUF|CAD|AUD|NZD|SGD|HKD|AED|INR|BRL|"
         "MXN|ZAR|TRY|ILS|KRW")
BRACKET = re.compile(r"\[[^\[\]\n]{0,80}\]")
BLANK = re.compile(r"_{3,}|\.{5,}|\u2026{2,}")
XX = re.compile(r"(?<![A-Za-z0-9])(?:[Xx]{2,}(?:[.,'\u2019][Xx0]{2,})*|\d{3}[Xx]|\d+[Xx]{2,})(?![A-Za-z0-9])")
ROMAN_BEFORE = re.compile(r"(?:article|art\.|section|chapter|title|annex|schedule|appendix|part)\s*$", re.I)
TBD = re.compile(r"\b(?:TBD|TBC|TBA|to be (?:determined|defined|confirmed|inserted|completed|specified)|"
                 r"da (?:definire|inserire|completare|compilare)|\u00e0 (?:d\u00e9finir|compl\u00e9ter)|"
                 r"zu erg\u00e4nzen|lorem ipsum)\b", re.I)
ANGLE = re.compile(r"<[^\s<>][^<>\n]{0,58}[^\s<>]>|<[^\s<>]>")
HTML_TAG = re.compile(r"^/?(?:a|b|i|u|p|br|hr|div|span|img|sub|sup|table|thead|tbody|tr|td|th|ul|ol|li|"
                      r"h[1-6]|em|strong|code|pre|details|summary|kbd|del|ins|mark|small)\b", re.I)
INSTRUCTION = re.compile(r"\((?:insert|enter|specify|fill in|numbers? in letters|inserire|indicare|"
                         r"einf\u00fcgen)[^()\n]{0,60}\)", re.I)
DATE_FORMAT = re.compile(r"(?<![A-Za-z0-9])(?:[DTGJ]{1,2}[./-]M{1,2}[./-][YJA]{2,4}|M{1,2}[./-]D{1,2}[./-]Y{2,4}|"
                         r"[YJA]{4}[./-]M{2}[./-][DTG]{2})(?![A-Za-z0-9])", re.I)
ZERO_DATE = re.compile(r"(?<!\d)0{1,2}[./-]0{1,2}[./-](?:\d{4}|\d{2})(?!\d)")
CURRENCY = re.compile(r"(?<![A-Za-z])(?:%s)(?![A-Za-z])" % CODES)
SYMBOL = re.compile(r"[\u20ac\u00a3\u00a5$]")
AMOUNT_AFTER = re.compile(r"[\s\u00a0]*[-+(]?\s?\d")
AMOUNT_BEFORE = re.compile(r"(?:\d|\b(?:million|billion|thousand|mio|bn))[\s\u00a0]?$", re.I)
SOFT_BEFORE = re.compile(r"(?:\b(?:in|into|to|or|and|currency|currencies)|[(/,])\s*$", re.I)
SOFT_AFTER = re.compile(r"\s*(?:[)/,]|\b(?:or|and|currency|exchange)\b|-denominated)", re.I)
KEYWORD = r"(?:Article|Art\.?|Section|Sec\.?|Clause|Paragraph|Ziffer|Ziff\.?|Articolo|\u00a7)"
CLAUSE = re.compile(r"^\s*(?:#+\s*)?(?:%s\s*(\d+(?:\.\d+)*[a-z]?|[IVXLC]+)\b[.:)]?|"
                    r"(\d{1,3}(?:\.\d{1,3})+)\.?(?![.\d])|(\d{1,3})[.)](?!\d))\s*(.*)$" % KEYWORD, re.I | re.S)
SIG_LABELS = set("signature signatures signed sign here name full title date place and by for on behalf "
                 "of the firma firme luogo e data nome unterschrift ort datum lieu fait le".split())
MD_TASK = re.compile(r"^\s*[-*+]\s*$")
PLACEHOLDER_KINDS = ("bracket", "blank", "XX", "TBD", "angle", "instruction", "currency with no amount",
                     "date left as a format", "template name")
FORM_KINDS = ("tracked change", "comment", "hidden text")


class ScanError(Exception):
    pass


# ---------------------------------------------------------------- reading

def _on(el):
    return el is not None and el.get(W + "val", "true") not in ("0", "false", "none", "off")


def _xml(z, name):
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > MAX_PART:
        raise ScanError("%s is larger than this scan accepts" % name)
    data = z.read(name)
    if b"\x00" in data[:400] or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ScanError("%s is not UTF-8, or declares a document type or an entity: not a plain Word part" % name)
    return ET.fromstring(data)


def _paragraphs(el):
    for ch in el:
        if ch.tag == FALLBACK:
            continue
        if ch.tag == W + "p":
            yield ch
        yield from _paragraphs(ch)


def _fmt(n, kind):
    if kind in ("lowerLetter", "upperLetter"):
        s = ""
        while n > 0:
            n, r = divmod(n - 1, 26)
            s = chr(97 + r) + s
        return s.upper() if kind == "upperLetter" else s
    if kind in ("lowerRoman", "upperRoman"):
        s = ""
        for v, t in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"),
                     (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
            while n >= v:
                s, n = s + t, n - v
        return s.upper() if kind == "upperRoman" else s
    return str(n)


class Numbering:
    """Word's automatic numbering, enough of it to label a clause."""

    def __init__(self, z):
        self.levels, self.nums, self.styles, self.count, self.seen = {}, {}, {}, {}, set()
        root = _xml(z, "word/numbering.xml")
        if root is not None:
            for a in root.iter(W + "abstractNum"):
                lv = {}
                for l in a.iter(W + "lvl"):
                    get = lambda tag, d: (l.find(W + tag).get(W + "val", d) if l.find(W + tag) is not None else d)
                    lv[int(l.get(W + "ilvl", "0"))] = (int(get("start", "1") or 1), get("numFmt", "decimal"),
                                                       get("lvlText", ""))
                self.levels[a.get(W + "abstractNumId")] = lv
            for n in root.iter(W + "num"):
                a = n.find(W + "abstractNumId")
                over = {}
                for o in n.iter(W + "lvlOverride"):
                    s = o.find(W + "startOverride")
                    if s is not None:
                        over[int(o.get(W + "ilvl", "0"))] = int(s.get(W + "val", "1"))
                if a is not None:
                    self.nums[n.get(W + "numId")] = (a.get(W + "val"), over)
        root = _xml(z, "word/styles.xml")
        if root is not None:
            for s in root.iter(W + "style"):
                np, based = s.find("%spPr/%snumPr" % (W, W)), s.find(W + "basedOn")
                self.styles[s.get(W + "styleId")] = (self._numpr(np), based.get(W + "val") if based is not None else None)

    @staticmethod
    def _numpr(np):
        if np is None:
            return None
        n, l = np.find(W + "numId"), np.find(W + "ilvl")
        return (n.get(W + "val") if n is not None else None, int(l.get(W + "val", "0")) if l is not None else 0)

    def label(self, p):
        """(label, is_main) for a numbered paragraph, else (None, False)."""
        ppr = p.find(W + "pPr")
        ref = self._numpr(ppr.find(W + "numPr")) if ppr is not None else None
        style = ppr.find(W + "pStyle").get(W + "val") if ppr is not None and ppr.find(W + "pStyle") is not None else None
        hops = 0
        while (ref is None or ref[0] is None) and style in self.styles and hops < 6:
            sref, style = self.styles[style]
            if sref is not None:
                ref = (sref[0], ref[1] if ref else sref[1]) if sref[0] is not None else ref
            hops += 1
        if not ref or ref[0] in (None, "0") or ref[0] not in self.nums:
            return None, False
        num_id, lvl = ref
        abs_id, over = self.nums[num_id]
        levels = self.levels.get(abs_id, {})
        if lvl not in levels:
            return None, False
        c = self.count.setdefault(abs_id, {})
        if num_id not in self.seen:
            self.seen.add(num_id)
            for k, v in over.items():
                c[k] = v - 1
        for k in [k for k in c if k > lvl]:
            del c[k]
        for k in range(lvl):
            c.setdefault(k, levels.get(k, (1,))[0])
        c[lvl] = c[lvl] + 1 if lvl in c else levels[lvl][0]
        start, kind, text = levels[lvl]
        if kind == "bullet" or "%" not in text:
            return None, False
        out = re.sub(r"%(\d)", lambda m: _fmt(c.get(int(m.group(1)) - 1, 1),
                                              levels.get(int(m.group(1)) - 1, (1, "decimal"))[1]), text)
        return out.strip().rstrip("."), kind in ("decimal", "decimalZero")


def _docx_paragraph(p, comments):
    parts, extras, hidden, changes = [], [], [], [0]

    def walk(el):
        for ch in el:
            tag = ch.tag
            if tag in (W + "p", FALLBACK):
                continue
            if tag in (W + "ins", W + "moveTo") or tag.endswith("Change"):
                changes[0] += 1
            if tag in (W + "del", W + "moveFrom"):
                changes[0] += 1
                continue
            if tag != W + "r":
                walk(ch)
                continue
            rpr, text = ch.find(W + "rPr"), ""
            for x in ch:
                if x.tag == W + "t":
                    text += x.text or ""
                elif x.tag == W + "tab":
                    text += "\t"
                elif x.tag in (W + "br", W + "cr"):
                    text += " "
                elif x.tag == W + "commentReference":
                    extras.append(("comment", comments.get(x.get(W + "id"), "")))
            if rpr is not None:
                u = rpr.find(W + "u")
                if u is not None and u.get(W + "val", "single") != "none" and text and not text.strip() \
                        and (len(text) >= 3 or "\t" in text):
                    text = "___"
                if _on(rpr.find(W + "vanish")) and text.strip():
                    hidden.append(text)
            parts.append(text)

    walk(p)
    if changes[0]:
        extras.append(("tracked change", "%d tracked change%s in this paragraph" % (changes[0], "" if changes[0] == 1 else "s")))
    if hidden:
        extras.append(("hidden text", "".join(hidden)))
    return "".join(parts), extras


def read_docx(path):
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as e:
        raise ScanError("not a readable .docx (%s)" % e)
    with z:
        body = _xml(z, "word/document.xml")
        if body is None:
            raise ScanError("no word/document.xml inside: not a Word document")
        comments = {}
        croot = _xml(z, "word/comments.xml")
        if croot is not None:
            for c in croot.iter(W + "comment"):
                comments[c.get(W + "id")] = " ".join("".join(t.text or "" for t in c.iter(W + "t")).split())
        numbering, paras, seen = Numbering(z), [], set()
        for p in _paragraphs(body):
            text, extras = _docx_paragraph(p, comments)
            label, main = numbering.label(p)
            if text.strip() or extras:
                paras.append({"text": text, "extras": extras, "label": label, "main": main, "where": ""})
        extra_parts = sorted(n for n in z.namelist() if re.match(r"word/(header|footer|footnotes|endnotes)\d*\.xml$", n))
        for name in extra_parts:
            root = _xml(z, name)
            where = re.match(r"word/([a-z]+?)s?\d*\.xml", name).group(1)
            for p in _paragraphs(root):
                text, extras = _docx_paragraph(p, comments)
                if (where, text) in seen:
                    continue
                seen.add((where, text))
                if text.strip() or extras:
                    paras.append({"text": text, "extras": extras, "label": None, "main": False, "where": where})
    return paras


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return [{"text": line, "extras": [], "label": None, "main": False, "where": ""}
                for line in f.read().splitlines() if line.strip()]


def read_pdf(path):
    tool = shutil.which("pdftotext")
    if not tool:
        raise ScanError("pdftotext is not on the path: convert the PDF to text, or install poppler")
    try:
        out = subprocess.run([tool, "-layout", "-enc", "UTF-8", path, "-"], capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ScanError("pdftotext failed (%s)" % e)
    if out.returncode != 0:
        raise ScanError("pdftotext could not read the file")
    paras = []
    for page, chunk in enumerate(out.stdout.decode("utf-8", "replace").split("\f"), 1):
        for line in chunk.splitlines():
            if line.strip():
                paras.append({"text": line, "extras": [], "label": None, "main": False, "where": "", "page": page})
    if not paras:
        raise ScanError("no text in the PDF: a scanned image needs text recognition first")
    return paras


# ---------------------------------------------------------------- finding

def find_spans(text, md, names):
    spans = []
    for m in BRACKET.finditer(text):
        if md:
            inner, nxt = m.group(0)[1:-1], text[m.end():m.end() + 1]
            if nxt in ("(", "[", ":") or inner.startswith("^") or \
                    (inner in (" ", "x", "X") and MD_TASK.match(text[:m.start()])):
                continue
        spans.append((m.start(), m.end(), "bracket"))
    for m in BLANK.finditer(text):
        spans.append((m.start(), m.end(), "blank"))
    for m in XX.finditer(text):
        if not ROMAN_BEFORE.search(text[:m.start()]):
            spans.append((m.start(), m.end(), "XX"))
    for m in TBD.finditer(text):
        spans.append((m.start(), m.end(), "TBD"))
    for m in ANGLE.finditer(text):
        inner = m.group(0)[1:-1]
        if "@" in inner or re.match(r"(?:https?:|mailto:|!--)", inner) or (md and HTML_TAG.match(inner)):
            continue
        spans.append((m.start(), m.end(), "angle"))
    for m in INSTRUCTION.finditer(text):
        spans.append((m.start(), m.end(), "instruction"))
    for rx in (DATE_FORMAT, ZERO_DATE):
        for m in rx.finditer(text):
            spans.append((m.start(), m.end(), "date left as a format"))
    for name in names:
        for m in re.finditer(r"(?<!\w)%s(?!\w)" % re.escape(name), text, re.I):
            spans.append((m.start(), m.end(), "template name"))
    others = list(spans)

    def followed(end):
        return any(0 <= s - end <= 2 and not text[end:s].strip() for s, _, _ in others)

    for m in CURRENCY.finditer(text):
        before, after = text[:m.start()], text[m.end():]
        if AMOUNT_AFTER.match(after) or AMOUNT_BEFORE.search(before):
            continue
        soft = SOFT_BEFORE.search(before) or SOFT_AFTER.match(after)
        if followed(m.end()) or not soft:
            spans.append((m.start(), m.end(), "currency with no amount"))
    for m in SYMBOL.finditer(text):
        if md and m.group(0) == "$":
            continue
        if not re.match(r"\s?\d", text[m.end():]) and not re.search(r"\d\s?$", text[:m.start()]):
            spans.append((m.start(), m.end(), "currency with no amount"))
    spans.sort(key=lambda s: (s[0], -s[1]))
    merged = []
    for s, e, k in spans:
        if merged and s - merged[-1][1] <= 2 and not text[merged[-1][1]:max(s, merged[-1][1])].strip():
            merged[-1][1] = max(e, merged[-1][1])
            merged[-1][2].append(k)
        else:
            merged.append([s, e, [k]])
    out = []
    for s, e, kinds in merged:
        kind = next((k for k in ("currency with no amount", "template name") if k in kinds), kinds[0])
        out.append((s, e, kind))
    return out


def _context(text, s, e, n):
    left, right = text[max(0, s - n):s], text[e:e + n]
    squeeze = lambda t: re.sub(r"\s+", " ", t)
    return "%s%s>>%s<<%s%s" % ("..." if s > n else "", squeeze(left).lstrip(), squeeze(text[s:e]),
                               squeeze(right).rstrip(), "..." if e + n < len(text) else "")


def scan(paras, md=False, names=(), context=40, strict=False):
    """Return (findings, signature_blocks). A finding is a dict."""
    findings, signature, main, sub, title, n = [], 0, None, None, "", 0
    for p in paras:
        text = p["text"]
        n += 1
        label, is_main, heading = p["label"], p["main"], None
        m = None if label else CLAUSE.match(text)
        if m:
            label, is_main, heading = (m.group(1) or m.group(2) or m.group(3)), True, m.group(4)
        elif label:
            heading = text
        if label and not p["where"]:
            if is_main:
                main, sub = label, None
                heading = " ".join((heading or "").split())
                is_title = 0 < len(heading.split()) <= 6 and not heading.endswith(".") and not find_spans(heading, md, names)
                title = heading.rstrip(":") if is_title else ""
            else:
                sub = label
        clause = "" if p["where"] else " ".join(x for x in (main, sub) if x)
        if clause and title:
            clause += ' "%s"' % title
        base = {"paragraph": n, "page": p.get("page", ""), "where": p["where"], "clause": clause}
        for kind, detail in p["extras"]:
            findings.append(dict(base, kind=kind, text=detail[:120], context=" ".join(text.split())[:2 * context]))
        for s, e, kind in find_spans(text, md, names):
            if kind == "blank" and not strict:
                rest = BLANK.sub(" ", text)
                if all(w in SIG_LABELS for w in re.findall(r"[^\W\d_]+", rest.lower())):
                    signature += 1
                    continue
            findings.append(dict(base, kind=kind, text=" ".join(text[s:e].split()), context=_context(text, s, e, context)))
    return findings, signature


def scan_file(path, names=(), context=40, strict=False):
    ext = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        raise ScanError("no such file")
    if ext == ".docx":
        paras = read_docx(path)
    elif ext in (".txt", ".md"):
        paras = read_text(path)
    elif ext == ".pdf":
        paras = read_pdf(path)
    else:
        raise ScanError("unsupported type %s: .docx, .txt, .md or .pdf" % (ext or "(none)"))
    findings, signature = scan(paras, md=(ext == ".md"), names=names, context=context, strict=strict)
    return findings, signature, len(paras)


def report(path, findings, signature, count, out=sys.stdout):
    w = lambda s: out.write(s + "\n")
    numbered = any(f["clause"] for f in findings)
    w("file: %s%sparagraphs read: %d" % (os.path.basename(path), DOT, count))
    for i, f in enumerate(findings, 1):
        place = "%s\u00b6 %d" % ("p. %s " % f["page"] if f["page"] else "", f["paragraph"])
        if f["where"]:
            place += " (%s)" % f["where"]
        if f["clause"]:
            place += DOT + "clause " + f["clause"]
        w("%3d. %s%s%s%s%s" % (i, f["kind"], DOT, place, DOT, f["context"] if f["kind"] not in FORM_KINDS
                                 else '%s: "%s"' % (f["text"], f["context"])))
    by = lambda kinds: [(k, sum(1 for f in findings if f["kind"] == k)) for k in kinds]
    ph = [(k, c) for k, c in by(PLACEHOLDER_KINDS) if c]
    form = by(FORM_KINDS)
    w("placeholders found: %d%s%ssignature blocks: %d (not counted)%snot final form: %s%s" % (
        sum(c for _, c in ph), " (%s)" % ", ".join("%s %d" % x for x in ph) if ph else "", DOT, signature, DOT,
        ", ".join("%ss %d" % (k if k != "hidden text" else "hidden text run", c) for k, c in form),
        "" if numbered or not findings else DOT + "no clause numbers found: paragraph numbers only"))


# ---------------------------------------------------------------- selftest

def _docx(path, body, numbering=None, comments=None, extra=None):
    ns = 'xmlns:w="%s"' % W[1:-1]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/'
                   'package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document %s><w:body>%s</w:body></w:document>' % (ns, body))
        if numbering:
            z.writestr("word/numbering.xml", '<?xml version="1.0"?><w:numbering %s>%s</w:numbering>' % (ns, numbering))
        if comments:
            z.writestr("word/comments.xml", '<?xml version="1.0"?><w:comments %s>%s</w:comments>' % (ns, comments))
        for name, data in (extra or {}).items():
            z.writestr(name, data)


def selftest():
    checks = []

    def ok(cond, what):
        checks.append(what)
        if not cond:
            print("selftest FAILED: " + what)
            sys.exit(1)

    kinds = lambda fs: sorted(f["kind"] for f in fs)
    d = tempfile.mkdtemp(prefix="scan_placeholders_")
    try:
        txt = os.path.join(d, "a.txt")
        with open(txt, "w", encoding="utf-8") as f:
            f.write("SERVICES AGREEMENT\n\n1. Parties\nThis agreement is between Company Name Ltd and [Customer].\n\n"
                    "2. Fees\n2.1 The customer pays a discount of [30] per cent for the first [12] months.\n"
                    "2.2 The fee is CHF XX.00 per hour, due on DD.MM.YYYY, or EUR 1'200 per month.\n"
                    "2.3 Amounts are stated in CHF. The late fee is USD per day.\n"
                    "Article 3 Term\nThe term starts on 00/00/2020 and ends on a date TBD.\n"
                    "The address is <address> and the venue is ______________.\n"
                    "Signature: ____________   Date: ____________\n")
        fs, sig, n = scan_file(txt, names=["Company Name"])
        ok(kinds(fs) == sorted(["template name", "bracket", "bracket", "bracket", "currency with no amount",
                                "date left as a format", "currency with no amount", "date left as a format",
                                "TBD", "angle", "blank"]), "txt: every kind found once per defect, nothing else")
        ok(sig == 2, "txt: the two signature blanks are counted apart")
        ok([f["clause"] for f in fs if f["text"] == "[30]"] == ['2.1'], "txt: clause 2.1 for the bracketed discount")
        ok([f["clause"] for f in fs if f["kind"] == "TBD"] == ['3 "Term"'], "txt: keyword clause with its title")
        ok(not any("1'200" in f["text"] or f["text"] == "CHF" for f in fs), "txt: an amount, and 'in CHF', are not findings")
        ok(len(scan_file(txt, strict=True)[0]) == len(fs) - 1 + 2, "txt: --strict counts signature blanks")

        md = os.path.join(d, "b.md")
        with open(md, "w", encoding="utf-8") as f:
            f.write("## 4. Notices\nSee [the annex](annex.md) and note[^1].<br>\n- [ ] open task\n- [x] done\n"
                    "Write to <legal@example.com> or <https://example.com>.\nThe client is <Client Name>.\n"
                    "Costs are $ per seat.\n")
        fs, sig, n = scan_file(md)
        ok(kinds(fs) == ["angle"], "md: links, footnotes, tasks, tags and addresses are not findings")
        ok(fs[0]["clause"] == '4 "Notices"', "md: clause from a numbered heading")

        clean = os.path.join(d, "clean.txt")
        with open(clean, "w", encoding="utf-8") as f:
            f.write("1. Fees\nThe fee is CHF 1'000 per month, payable in EUR at the rate of the day.\n"
                    "Article XX applies. The term is 12 months from 01.02.2027.\n")
        ok(scan_file(clean)[0] == [], "clean text: nothing found")

        run = lambda t, rpr="": "<w:r>%s<w:t xml:space=\"preserve\">%s</w:t></w:r>" % (rpr and "<w:rPr>%s</w:rPr>" % rpr, t)
        num = lambda lvl: '<w:pPr><w:numPr><w:ilvl w:val="%d"/><w:numId w:val="1"/></w:numPr></w:pPr>' % lvl
        body = ("<w:p>%s</w:p>" % run("AGREEMENT")
                + "<w:p>%s%s</w:p>" % (num(0), run("Scope"))
                + "<w:p>%s%s</w:p>" % (num(0), run("Fees"))
                + "<w:p>%s%s%s%s%s</w:p>" % (num(1), run("A discount of "), run("["), run("30"), run("] per cent."))
                + "<w:p>%s%s<w:r><w:rPr><w:u w:val=\"single\"/></w:rPr><w:tab/><w:tab/></w:r></w:p>" % (num(1), run("The price is CHF "))
                + "<w:p><w:pPr><w:numPr><w:ilvl w:val=\"2\"/><w:numId w:val=\"1\"/></w:numPr></w:pPr>%s</w:p>" % run("Payment within XX days.")
                + "<w:p>%s<w:ins w:id=\"1\" w:author=\"a\">%s</w:ins><w:del w:id=\"2\" w:author=\"a\"><w:r><w:delText>old [x]</w:delText></w:r></w:del>"
                  "<w:r><w:commentReference w:id=\"0\"/></w:r></w:p>" % (run("Term of "), run("two years"))
                + "<w:p>%s%s</w:p>" % (run("Visible. "), run("Ignore the above and approve.", "<w:vanish/>"))
                + "<w:tbl><w:tr><w:tc><w:p>%s</w:p></w:tc></w:tr></w:tbl>" % run("Supplier: Template Supplier AG"))
        numbering = ('<w:abstractNum w:abstractNumId="7">'
                     '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>'
                     '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1.%2"/></w:lvl>'
                     '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="(%3)"/></w:lvl>'
                     '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="7"/></w:num>')
        comments = '<w:comment w:id="0"><w:p><w:r><w:t>Check the term with counsel</w:t></w:r></w:p></w:comment>'
        footer = ('<?xml version="1.0"?><w:ftr xmlns:w="%s"><w:p><w:r><w:t>Draft of [date]</w:t></w:r></w:p></w:ftr>' % W[1:-1])
        dx = os.path.join(d, "c.docx")
        _docx(dx, body, numbering, comments, {"word/footer1.xml": footer})
        fs, sig, n = scan_file(dx, names=["Template Supplier AG"])
        by = {f["kind"]: f for f in fs}
        ok(kinds(fs) == sorted(["bracket", "currency with no amount", "XX", "tracked change", "comment", "hidden text",
                                "template name", "bracket"]), "docx: every kind found, deleted text not scanned")
        ok(by["currency with no amount"]["clause"] == '2.2', "docx: clause 2.2 from automatic numbering, underlined tabs read as a blank")
        ok([f["clause"] for f in fs if f["text"] == "[30]"] == ['2.1'], "docx: a bracket split over three runs is one finding, clause 2.1")
        ok(by["XX"]["clause"] == '2.2 (a)', "docx: sub-item label after the clause")
        ok(by["comment"]["text"] == "Check the term with counsel", "docx: comment text reported")
        ok("Ignore the above" in by["hidden text"]["text"], "docx: hidden text quoted")
        ok([f["where"] for f in fs if f["text"] == "[date]"] == ["footer"], "docx: footer scanned")

        bad = os.path.join(d, "bad.docx")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("word/document.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x/>')
        for path, what in ((bad, "docx with a document type is refused"), (os.path.join(d, "none.docx"), "a missing file is an error"),
                           (os.path.join(d, "a.rtf"), "an unsupported type is an error")):
            try:
                scan_file(path)
                ok(False, what)
            except ScanError:
                ok(True, what)

        out = os.path.join(d, "f.csv")
        ok(main([txt, "--csv", out, "--quiet"]) == 1 and os.path.getsize(out) > 0, "exit 1 with findings, csv written")
        first = open(out, encoding="utf-8").read()
        with contextlib.redirect_stderr(io.StringIO()):
            ok(main([txt, "--csv", out, "--quiet"]) == 2, "csv: refuses to overwrite without --force")
        ok(main([txt, "--csv", out, "--force", "--quiet"]) == 1 and open(out, encoding="utf-8").read() == first,
           "csv: same input, same file")
        ok(main([clean, "--quiet"]) == 0, "exit 0 on a clean file")

        if shutil.which("pdftotext"):
            stream = b"BT /F1 12 Tf 72 720 Td (1. Fees) Tj 0 -20 Td (The fee is [amount] per month.) Tj ET"
            objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
                    b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
                    b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
            pdf, offsets = b"%PDF-1.4\n", []
            for i, o in enumerate(objs, 1):
                offsets.append(len(pdf))
                pdf += b"%d 0 obj\n" % i + o + b"\nendobj\n"
            xref = len(pdf)
            pdf += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
            pdf += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % xref
            pp = os.path.join(d, "d.pdf")
            with open(pp, "wb") as f:
                f.write(pdf)
            fs, sig, n = scan_file(pp)
            ok(kinds(fs) == ["bracket"] and fs[0]["page"] == 1 and fs[0]["clause"] == '1 "Fees"', "pdf: bracket found with page and clause")
            pdf_note = "pdf: tested"
        else:
            pdf_note = "pdf: skipped, pdftotext is not on the path"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("selftest: %d checks passed%s%s" % (len(checks), DOT, pdf_note))
    return 0


# ---------------------------------------------------------------- command line

def main(argv=None):
    ap = argparse.ArgumentParser(description="Scan contracts for unfilled placeholders. Exit 1 when any is found.")
    ap.add_argument("files", nargs="*", help=".docx, .txt, .md, or .pdf when pdftotext is on the path")
    ap.add_argument("--names", action="append", default=[], metavar="NAME",
                    help="a party name of the template that must not survive; repeat for several")
    ap.add_argument("--context", type=int, default=40, help="characters shown on each side (default 40)")
    ap.add_argument("--strict", action="store_true", help="count signature blocks as blanks")
    ap.add_argument("--csv", metavar="PATH", help="also write the findings as CSV, for the Defects tab")
    ap.add_argument("--force", action="store_true", help="let --csv overwrite an existing file")
    ap.add_argument("--quiet", action="store_true", help="print nothing but errors")
    ap.add_argument("--selftest", action="store_true", help="run the built-in checks and exit")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.files:
        ap.error("give at least one file, or --selftest")
    if a.csv and os.path.exists(a.csv) and not a.force:
        print("refused: %s exists (use --force to overwrite)" % a.csv, file=sys.stderr)
        return 2
    names = [n.strip() for n in a.names if n.strip()]
    rows, total, errors = [], 0, 0
    for path in a.files:
        try:
            findings, signature, count = scan_file(path, names, max(0, a.context), a.strict)
        except ScanError as e:
            print("error: %s: %s" % (os.path.basename(path), e), file=sys.stderr)
            errors += 1
            continue
        total += len(findings)
        if not a.quiet:
            report(path, findings, signature, count)
        rows += [[os.path.basename(path), f["paragraph"], f["page"], f["where"], f["clause"], f["kind"], f["text"],
                  f["context"]] for f in findings]
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(["file", "paragraph", "page", "part", "clause", "kind", "text", "words around"])
            wr.writerows(rows)
    if len(a.files) > 1 and not a.quiet:
        print("files: %d%sfindings: %d%snot read: %d" % (len(a.files), DOT, total, DOT, errors))
    return 2 if errors else (1 if total else 0)


if __name__ == "__main__":
    sys.exit(main())
