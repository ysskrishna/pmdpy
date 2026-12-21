"""Portable Markdown (PMD 0.1) for Python: parse, check, recalc and write .pmd files.

Pure Python, no dependencies. Follows the PMD 0.1 draft at
https://github.com/portable-markdown/spec (SPEC.md). Layout (LAYOUT.md, proposed
for 0.2) is not implemented, but the layout section's form, version and assets are checked as
SPEC.md 0.1 asks (bad-layout, unsupported-layout); stale-layout needs a layout engine and is not checked.
"""
from __future__ import annotations

import base64
import binascii
import datetime as _dt
import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Dict, List, Optional, Tuple

__all__ = [
    "Asset", "Document", "Issue", "ParseError", "parse", "check", "recalc", "to_dict",
    "SUPPORTED_VERSIONS",
]
__version__ = "0.1.0"

SUPPORTED_VERSIONS = {(0, 1), (0, 2)}
SECTION_ORDER = ["meta", "body", "style", "asset", "layout", "form", "comments", "signature"]
SINGLE_META = {"title", "date", "lang", "subject"}
KEY_RE = re.compile(r"[a-z][a-z0-9-]*\Z")
ASSET_ID_RE = re.compile(r"[a-z0-9][a-z0-9._-]*\Z")
NAME_RE = re.compile(r"[a-z][a-z0-9-]*\Z")
COLNAME_RE = re.compile(r"[a-z][a-z0-9_]*\Z")
LANG_RE = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*\Z")
DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})(T(\d{2}):(\d{2})(:(\d{2})(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?\Z")
SCHEME_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
BT = "\x60"
FENCE_RE = re.compile("(" + BT + "{3,})(.*)\\Z")
DIRECTIVE_RE = re.compile(r"(:{2,3})\s+([a-z][a-z0-9-]*)\s*(\{.*\})?\s*\Z")
CLOSE_DIR_RE = re.compile(r":{3,}\s*\Z")
HEADING_RE = re.compile(r"(#{1,6}) (.*)\Z")
OL_RE = re.compile(r"(\d{1,9})\. ")
DELIM_RE = re.compile(r"\|(\s*:?-+:?\s*\|)+\s*\Z")
BLOCK_CHARS = "#>|-:" + BT


class ParseError(ValueError):
    """Raised by parse() when the container cannot be read."""

    def __init__(self, code: str, message: str, line: int = 0):
        super().__init__(f"{code}: {message} (line {line})")
        self.code, self.message, self.line = code, message, line


@dataclass
class Issue:
    code: str
    message: str
    line: int = 0

    def __str__(self) -> str:
        return f"{self.line}: {self.code}: {self.message}"


@dataclass
class Asset:
    id: str
    media_type: str
    encoding: str
    text: str

    def data(self) -> bytes:
        if self.encoding == "base64":
            return base64.b64decode("".join(self.text.split()), validate=True)
        return self.text.encode("utf-8")


@dataclass
class Document:
    version: Tuple[int, int] = (0, 1)
    meta: List[Tuple[str, str]] = field(default_factory=list)
    body: str = ""
    style: Optional[str] = None
    assets: List[Asset] = field(default_factory=list)
    layout: Optional[str] = None
    form: List[Tuple[str, str]] = field(default_factory=list)
    comments: Optional[str] = None
    signature: Optional[Tuple[str, str]] = None
    body_line: int = 0  # file line number of the %PMD:body marker

    def get(self, key: str) -> Optional[str]:
        for k, v in self.meta:
            if k == key:
                return v
        return None

    def add_asset(self, asset_id: str, media_type: str, data: bytes, encoding: str = "base64") -> Asset:
        if encoding == "base64":
            raw = base64.b64encode(data).decode("ascii")
            text = "\n".join(raw[i:i + 76] for i in range(0, len(raw), 76))
        else:
            text = data.decode("utf-8")
        a = Asset(asset_id, media_type, encoding, text)
        self.assets.append(a)
        return a

    def dumps(self) -> str:
        out = [f"%PMD-{self.version[0]}.{self.version[1]}", "%PMD:meta"]
        out += [f"{k}: {v}" for k, v in self.meta]
        out.append("%PMD:body")
        if self.body:
            out += self.body.rstrip("\n").split("\n")
        if self.style is not None:
            out.append("%PMD:style")
            out += _lines(self.style)
        for a in self.assets:
            out.append(f"%PMD:asset {a.id} {a.media_type} {a.encoding}")
            out += _lines(a.text)
        if self.layout is not None:
            out.append("%PMD:layout")
            out += _lines(self.layout)
        if self.form:
            out.append("%PMD:form")
            out += [f"{k}: {v}" for k, v in self.form]
        if self.comments is not None:
            out.append("%PMD:comments")
            out += _lines(self.comments)
        if self.signature is not None:
            out.append(f"%PMD:signature {self.signature[0]}".rstrip())
            out += _lines(self.signature[1])
        out.append("%PMD:end")
        return "\n".join(out) + "\n"


def _lines(text: str) -> List[str]:
    return text.rstrip("\n").split("\n") if text else []


def _kv(lines: List[Tuple[int, str]], code: str, issues: List[Issue]) -> List[Tuple[str, str]]:
    out = []
    for n, line in lines:
        if not line.strip():
            continue
        k, sep, v = line.partition(":")
        if not sep or not KEY_RE.match(k) or not v.strip():
            issues.append(Issue(code, f"not a 'key: value' entry: {line!r}", n))
            continue
        out.append((k, v.strip()))
    return out


def _parse(text: str, issues: List[Issue]) -> Document:
    if text.startswith("\ufeff"):
        raise ParseError("bad-encoding", "the file starts with a byte order mark", 1)
    if "\r" in text:
        raise ParseError("bad-encoding", "carriage return in the file", text[: text.index("\r")].count("\n") + 1)
    lines = text.split("\n")
    m = re.match(r"%PMD-(\d+)\.(\d+)\Z", lines[0])
    if not m:
        raise ParseError("not-pmd", "the first line is not %PMD-<major>.<minor>", 1)
    version = (int(m.group(1)), int(m.group(2)))
    if version not in SUPPORTED_VERSIONS:
        raise ParseError("unsupported-version", f"PMD {version[0]}.{version[1]} is not supported", 1)
    if not text.endswith("%PMD:end\n"):
        raise ParseError("missing-end", "the file does not end with %PMD:end and a newline", len(lines))
    lines = lines[:-1]
    sections: List[Tuple[str, str, int, List[Tuple[int, str]]]] = []
    for i, line in enumerate(lines[1:], start=2):
        if line.startswith("%PMD:"):
            name, _, args = line[5:].partition(" ")
            sections.append((name, args, i, []))
        elif not sections:
            raise ParseError("section-order", "content before the first section marker", i)
        else:
            sections[-1][3].append((i, line))
    order = [s[0] for s in sections[:-1]]
    for name, _, n, _ in sections[:-1]:
        if name not in SECTION_ORDER:
            raise ParseError("section-order", f"unknown section %PMD:{name}", n)
    ranks = [SECTION_ORDER.index(o) for o in order]
    if order[:2] != ["meta", "body"] or ranks != sorted(ranks) or any(
        o != "asset" and order.count(o) > 1 for o in order
    ):
        raise ParseError("section-order", "sections are missing or out of order (meta, body, style, asset..., layout, form, comments, signature, end)", sections[0][2])
    doc = Document(version=version)
    for name, args, n, content in sections[:-1]:
        raw = "\n".join(l for _, l in content)
        if name == "meta":
            doc.meta = _kv(content, "bad-meta", issues)
        elif name == "body":
            doc.body, doc.body_line = raw, n
        elif name == "style":
            doc.style = raw
        elif name == "asset":
            parts = args.split(" ")
            if len(parts) != 3 or not ASSET_ID_RE.match(parts[0]) or parts[2] not in ("utf8", "base64"):
                issues.append(Issue("bad-asset", f"asset marker needs '<id> <media-type> utf8|base64': {args!r}", n))
                parts = (parts + ["", "", ""])[:3]
            doc.assets.append(Asset(parts[0], parts[1], parts[2], raw))
        elif name == "layout":
            doc.layout = raw
        elif name == "form":
            doc.form = _kv(content, "bad-form", issues)
        elif name == "comments":
            doc.comments = raw
        elif name == "signature":
            doc.signature = (args, raw)
    return doc


def parse(text: str) -> Document:
    """Parse the container of a PMD file. Raises ParseError if it cannot be read."""
    return _parse(text, [])


# ---------------------------------------------------------------- attributes

def _empty_attrs() -> dict:
    return {"id": None, "classes": [], "attrs": {}}


def parse_attrs(s: str) -> Optional[dict]:
    """Parse '{#id .class key=value key="q"}'. Returns None if it is not valid."""
    s = s.strip()
    if not (s.startswith("{") and s.endswith("}")):
        return None
    inner, i, out = s[1:-1], 0, _empty_attrs()
    while i < len(inner):
        c = inner[i]
        if c == " ":
            i += 1
            continue
        if c in "#.":
            m = re.match(r"[^\s{}\"'#.=][^\s{}\"'=]*", inner[i + 1:])
            if not m:
                return None
            if c == "#":
                if out["id"] is not None:
                    return None
                out["id"] = m.group(0)
            else:
                out["classes"].append(m.group(0))
            i += 1 + len(m.group(0))
            continue
        m = re.match(r"([a-z][a-z0-9_-]*)=", inner[i:])
        if not m:
            return None
        key = m.group(1)
        i += len(m.group(0))
        if i < len(inner) and inner[i] == '"':
            j, val = i + 1, []
            while j < len(inner) and inner[j] != '"':
                if inner[j] == "\\" and j + 1 < len(inner) and inner[j + 1] in '"\\':
                    j += 1
                val.append(inner[j])
                j += 1
            if j >= len(inner):
                return None
            value, i = "".join(val), j + 1
        else:
            m2 = re.match(r"[^\s\"'{}]+", inner[i:])
            if not m2:
                return None
            value, i = m2.group(0), i + len(m2.group(0))
        if key in out["attrs"]:
            return None
        out["attrs"][key] = value
    return out


INLINE_DIR_RE = re.compile(r"(?<![A-Za-z0-9:\\]):([a-z][a-z0-9-]*)(\[(?:[^\[\]]|\[[^\[\]]*\])*\])?(\{[^{}]*\})?")
CODE_SPAN_RE = re.compile("(" + BT + "+)(.+?)\\1")
IMAGE_RE = re.compile(r"!\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(([^()\s]*(?:\([^()\s]*\)[^()\s]*)*)\)")
LINK_RE = re.compile(r"(?<![!\\])\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(([^()\s]*(?:\([^()\s]*\)[^()\s]*)*)\)")


def _strip_code(s: str) -> str:
    return CODE_SPAN_RE.sub(lambda m: " " * len(m.group(0)), s)


def _valid_date(v: str) -> bool:
    m = DATE_RE.match(v)
    if not m:
        return False
    try:
        _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if m.group(4):
            hh, mm, ss = int(m.group(5)), int(m.group(6)), int(m.group(8) or 0)
            if hh > 23 or mm > 59 or ss > 59:
                return False
    except ValueError:
        return False
    return True


# ---------------------------------------------------------------- body scan

@dataclass
class _Table:
    start: int
    rows: List[Tuple[int, List[str], Optional[str]]]  # (file line, cells, trailing attr text)
    delim_index: int
    aligns: List[str]
    directive: Optional[dict] = None
    columns: List[Tuple[int, dict]] = field(default_factory=list)


def split_row(line: str) -> Tuple[List[str], Optional[str]]:
    cells, cur, i, last_pipe_end = [], [], 1, 1
    while i < len(line):
        c = line[i]
        if c == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            cur.append("\\|")
            i += 2
            continue
        if c == "|":
            cells.append("".join(cur))
            cur = []
            last_pipe_end = i + 1
        else:
            cur.append(c)
        i += 1
    rest = line[last_pipe_end:].strip()
    return [c.strip() for c in cells], (rest or None)


class _Checker:
    def __init__(self, doc: Document, issues: List[Issue]):
        self.doc, self.issues = doc, issues
        self.ids: Dict[str, int] = {}
        self.links: List[Tuple[int, str]] = []
        self.images: List[Tuple[int, str]] = []
        self.fields: List[Tuple[int, str, dict, bool]] = []
        self.pages: List[Tuple[int, dict, bool]] = []
        self.tables: List[_Table] = []
        self._cur_cols: List[Tuple[int, dict]] = []

    def err(self, code: str, msg: str, line: int) -> None:
        self.issues.append(Issue(code, msg, line))

    def add_id(self, ident: Optional[str], line: int) -> None:
        if ident is None:
            return
        if ident in self.ids:
            self.err("duplicate-id", f"id #{ident} is also used on line {self.ids[ident]}", line)
        else:
            self.ids[ident] = line

    def attrs_common(self, a: dict, line: int) -> None:
        self.add_id(a["id"], line)
        lang = a["attrs"].get("lang")
        if lang is not None and not LANG_RE.match(lang):
            self.err("bad-attribute", f"lang={lang!r} is not a language tag", line)

    def inlines(self, text: str, line: int) -> None:
        t = _strip_code(text)
        for m in IMAGE_RE.finditer(t):
            self.images.append((line, m.group(1)))
        for m in LINK_RE.finditer(IMAGE_RE.sub(lambda mm: " " * len(mm.group(0)), t)):
            self.links.append((line, m.group(1)))
        for m in INLINE_DIR_RE.finditer(t):
            name, content, attrs = m.group(1), m.group(2), m.group(3)
            if content is None and attrs is None:
                continue
            a = parse_attrs(attrs) if attrs else _empty_attrs()
            if a is None:
                continue
            self.attrs_common(a, line)
            if name in ("field", "check", "choice"):
                self.fields.append((line, name, a, content is not None))
            elif name == "page":
                self.pages.append((line, a, content is not None))

    def scan_body(self, lines: List[str], base: int) -> None:
        fence: Optional[Tuple[str, int]] = None
        indents: List[int] = []
        dir_stack: List[Tuple[str, int, dict]] = []
        table_lines: List[Tuple[int, str]] = []

        def flush_table():
            if table_lines:
                in_table_dir = bool(dir_stack) and dir_stack[-1][0] == "table"
                self.table(list(table_lines), dir_stack[-1] if in_table_dir else None)
                table_lines.clear()

        for idx, raw in enumerate(lines):
            n = base + idx
            if fence is not None:
                if re.match(re.escape(fence[0]) + r"\s*\Z", raw.lstrip(" ")):
                    fence = None
                continue
            if not raw.strip():
                flush_table()
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            line = raw[indent:]
            if indent:
                if indent not in indents:
                    self.err("bad-indent", f"line indented by {indent} spaces outside a list item", n)
                indents = [i for i in indents if i <= indent]
            elif not (line.startswith("- ") or OL_RE.match(line)):
                indents = []
            if line.startswith(("* ", "+ ")):
                self.err("bad-list-marker", "bullets are written '- ', not '* ' or '+ '", n)
                continue
            fm = FENCE_RE.match(line)
            if fm:
                flush_table()
                fence = (fm.group(1), n)
                continue
            if line.startswith("- "):
                indents = [i for i in indents if i <= indent] + [indent + 2]
                line = line[2:]
            else:
                om = OL_RE.match(line)
                if om:
                    indents = [i for i in indents if i <= indent] + [indent + len(om.group(0))]
                    line = line[len(om.group(0)):]
            while line.startswith(">"):
                line = line[1:].lstrip(" ")
            if line.startswith("|"):
                table_lines.append((n, line))
                continue
            flush_table()
            dm = DIRECTIVE_RE.match(line)
            if dm:
                a = parse_attrs(dm.group(3)) if dm.group(3) else _empty_attrs()
                if a is None:
                    self.err("bad-attribute", "attribute block cannot be read", n)
                    a = _empty_attrs()
                self.attrs_common(a, n)
                if dm.group(1) == ":::":
                    dir_stack.append((dm.group(2), n, a))
                    if len(dir_stack) > 32:
                        self.err("too-deep", "directives nest more than 32 deep", n)
                    if dm.group(2) == "table":
                        self._cur_cols = []
                elif dir_stack and dir_stack[-1][0] == "table" and dm.group(2) == "column":
                    self._cur_cols.append((n, a))
                continue
            if CLOSE_DIR_RE.match(line):
                if dir_stack:
                    dir_stack.pop()
                continue
            hm = HEADING_RE.match(line)
            if hm:
                text = hm.group(2)
                am = re.search(r"(?:^|\s)(\{.*\})\s*\Z", text)
                if am:
                    a = parse_attrs(am.group(1))
                    if a is not None:
                        self.attrs_common(a, n)
                        text = text[: am.start(1)]
                self.inlines(text, n)
                continue
            self.inlines(line, n)
        flush_table()
        if fence is not None:
            self.err("unclosed-fence", f"code block opened with {fence[0]} is never closed", fence[1])

    def table(self, tlines: List[Tuple[int, str]], directive) -> None:
        rows, delim = [], None
        for k, (n, line) in enumerate(tlines):
            cells, rest = split_row(line)
            if delim is None and DELIM_RE.match(line):
                delim = k
            rows.append((n, cells, rest))
        if delim is None or delim == 0:
            self.err("bad-table", "a table needs at least one header row and a delimiter row", tlines[0][0])
            return
        width = len(rows[delim][1])
        aligns = ["right" if c.endswith(":") and not c.startswith(":") else "left" for c in rows[delim][1]]
        t = _Table(tlines[0][0], rows, delim, aligns)
        for n, cells, rest in rows:
            if len(cells) != width:
                self.err("bad-table", f"row has {len(cells)} cells, the delimiter row has {width}", n)
                return
            if rest is not None:
                a = parse_attrs(rest)
                if a is None:
                    self.err("bad-table", "text after the last pipe is not an attribute block", n)
                    continue
                self.attrs_common(a, n)
            for c in cells:
                self.inlines(c, n)
        if directive is not None:
            t.directive = directive[2]
            t.columns = list(self._cur_cols)
        self.tables.append(t)


# ---------------------------------------------------------------- formulas

class FormulaError(ValueError):
    pass


_TOK = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([a-z][a-z0-9_]*(?:@[a-z][a-z0-9_]*)?)|(\S))")


def parse_formula(src: str):
    """Parse a PMD 0.1 formula into a small tuple tree. Raises FormulaError."""
    if len(src.encode()) > 255:
        raise FormulaError("formula longer than 255 bytes")
    toks, pos = [], 0
    while pos < len(src):
        m = _TOK.match(src, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            toks.append(("num", m.group(1)))
        elif m.group(2):
            toks.append(("name", m.group(2)))
        elif m.group(3):
            toks.append(("op", m.group(3)))
    toks.append(("end", ""))
    i = [0]
    depth = [0]

    def peek():
        return toks[i[0]]

    def take(kind=None, val=None):
        t = toks[i[0]]
        if (kind and t[0] != kind) or (val is not None and t[1] != val):
            raise FormulaError(f"unexpected {t[1] or 'end'!r}")
        i[0] += 1
        return t

    def formula():
        node = term()
        while peek() in (("op", "+"), ("op", "-")):
            op = take()[1]
            node = (op, node, term())
        return node

    def term():
        node = factor()
        while peek() in (("op", "*"), ("op", "/")):
            op = take()[1]
            node = (op, node, factor())
        return node

    def factor():
        depth[0] += 1
        if depth[0] > 32:
            raise FormulaError("nests more than 32 deep")
        try:
            t = peek()
            if t == ("op", "-"):
                take()
                return ("neg", factor())
            if t[0] == "num":
                take()
                if len(t[1].replace(".", "")) > 18:
                    raise FormulaError("number with more than 18 digits")
                return ("num", Fraction(t[1]))
            if t == ("op", "("):
                take()
                node = formula()
                take("op", ")")
                return node
            if t[0] == "name":
                take()
                name = t[1]
                if peek() == ("op", "("):
                    take()
                    if name in ("sum", "count", "min", "max"):
                        take("name", "above")
                        take("op", ")")
                        return ("agg", name)
                    if name == "abs":
                        node = formula()
                        take("op", ")")
                        return ("abs", node)
                    if name == "round":
                        node = formula()
                        take("op", ",")
                        d = take("num")[1]
                        if not d.isdigit() or len(d) != 1:
                            raise FormulaError("round() takes one digit")
                        take("op", ")")
                        return ("round", node, int(d))
                    raise FormulaError(f"unknown function {name}()")
                return ("cell", name)
            raise FormulaError(f"unexpected {t[1] or 'end'!r}")
        finally:
            depth[0] -= 1

    node = formula()
    take("end")
    return node


LIMIT = 10 ** 18


def round_half_away(x: Fraction, n: int) -> Fraction:
    q = x * (10 ** n)
    sign = -1 if q < 0 else 1
    q = abs(q)
    whole = q.numerator // q.denominator
    if q - whole >= Fraction(1, 2):
        whole += 1
    return Fraction(sign * whole, 10 ** n)


def fmt_number(x: Fraction, decimals: int) -> str:
    x = round_half_away(x, decimals)
    scaled = abs(x) * (10 ** decimals)
    digits = str(scaled.numerator // scaled.denominator).rjust(decimals + 1, "0")
    s = digits if decimals == 0 else digits[:-decimals] + "." + digits[-decimals:]
    return ("-" + s) if x < 0 else s


def is_number(c: str, decimals: int) -> bool:
    frac = r"\.\d{%d}" % decimals if decimals else ""
    if not re.fullmatch(r"-?(0|[1-9]\d*)" + frac, c):
        return False
    if re.fullmatch(r"-0(\.0+)?", c):
        return False
    return len(c.lstrip("-").replace(".", "")) <= 18


def _evaluate(node, lookup, above):
    def ev(nd):
        k = nd[0]
        if k == "num":
            return nd[1]
        if k == "cell":
            return lookup(nd[1])
        if k == "neg":
            v = ev(nd[1])
            return None if v is None else -v
        if k == "abs":
            v = ev(nd[1])
            return None if v is None else abs(v)
        if k == "round":
            v = ev(nd[1])
            return None if v is None else round_half_away(v, nd[2])
        if k == "agg":
            vals = above()
            if nd[1] == "sum":
                return sum(vals, Fraction(0))
            if nd[1] == "count":
                return Fraction(len(vals))
            if not vals:
                return None
            return min(vals) if nd[1] == "min" else max(vals)
        a, b = ev(nd[1]), ev(nd[2])
        if a is None or b is None:
            return None
        if k == "+":
            r = a + b
        elif k == "-":
            r = a - b
        elif k == "*":
            r = a * b
        else:
            if b == 0:
                return None
            r = a / b
        if abs(r.numerator) >= LIMIT or r.denominator >= LIMIT:
            raise FormulaError("a value is too large")
        return r

    return ev(node)


def _check_table(t: _Table, chk: _Checker, fixes: Optional[dict]) -> None:
    hdr = t.rows[: t.delim_index]
    body = t.rows[t.delim_index + 1:]
    width = len(t.aligns)
    in_dir = t.directive is not None
    if in_dir:
        for r_i, (n, cells, _) in enumerate(t.rows):
            if r_i == t.delim_index:
                continue
            if cells and cells[0] == "<":
                chk.err("bad-table", "a row cannot start with '<'", n)
            if (r_i == 0 or r_i == t.delim_index + 1) and "^" in cells:
                chk.err("bad-table", "'^' cannot be in the first header row or the first row below the delimiter", n)
    row_attrs = [parse_attrs(rest) if rest else None for _, _, rest in t.rows]
    body_attrs = row_attrs[t.delim_index + 1:]
    for k, (n, _, _) in enumerate(hdr):
        a = row_attrs[k]
        if a and ("is" in a["attrs"] or "name" in a["attrs"]):
            chk.err("bad-table", "a header row has no name and no formula", n)
    cols = t.columns
    if not in_dir or not cols:
        for k, (n, _, _) in enumerate(body):
            a = body_attrs[k]
            if a and "is" in a["attrs"]:
                chk.err("bad-formula", "a row formula needs a table directive with column lines", n)
        return
    if len(cols) != width:
        chk.err("bad-table", f"{len(cols)} column lines for {width} columns", t.start)
        return
    spec, names = [], {}
    for ci, (n, a) in enumerate(cols):
        at = a["attrs"]
        bad = [k for k in at if k not in ("name", "type", "decimals", "unit", "is")]
        typ = at.get("type", "text")
        dec = at.get("decimals", "0")
        if a["id"] or bad or typ not in ("text", "number", "date") or not re.fullmatch(r"[0-9]", dec) or (
                "name" in at and not COLNAME_RE.match(at["name"])) or (
                typ != "number" and ("decimals" in at or "is" in at or "unit" in at)):
            chk.err("bad-column", "column line has an id, an unknown attribute or a bad value", n)
            return
        if "name" in at:
            if at["name"] in names:
                chk.err("bad-column", f"two columns are named {at['name']}", n)
                return
            names[at["name"]] = ci
        spec.append({"type": typ, "decimals": int(dec), "is": at.get("is"), "line": n})
    rownames: Dict[str, int] = {}
    for k, (n, cells, _) in enumerate(body):
        a = body_attrs[k]
        if a and "name" in a["attrs"]:
            nm = a["attrs"]["name"]
            if not COLNAME_RE.match(nm) or nm in rownames or nm in names:
                chk.err("bad-table", f"row name {nm!r} is not valid or not unique", n)
                return
            rownames[nm] = k
    vals: List[List[Optional[Fraction]]] = []
    ok = True
    for k, (n, cells, _) in enumerate(body):
        rowv: List[Optional[Fraction]] = []
        for ci, c in enumerate(cells):
            s = spec[ci]
            v = None
            if c in ("<", "^", ""):
                pass
            elif s["type"] == "number":
                if not is_number(c, s["decimals"]):
                    chk.err("bad-cell", f"{c!r} is not a number with {s['decimals']} decimals", n)
                    ok = False
                else:
                    v = Fraction(c)
            elif s["type"] == "date" and not _valid_date(c):
                chk.err("bad-cell", f"{c!r} is not a date", n)
                ok = False
            rowv.append(v)
        vals.append(rowv)
    if not ok:
        return
    parsed_cols = {}
    for ci, s in enumerate(spec):
        if s["is"]:
            try:
                parsed_cols[ci] = parse_formula(s["is"])
            except FormulaError as e:
                chk.err("bad-formula", f"{s['is']!r}: {e}", s["line"])
                return
    row_f = {}
    for k, (n, _, _) in enumerate(body):
        a = body_attrs[k]
        if a and "is" in a["attrs"]:
            try:
                row_f[k] = parse_formula(a["attrs"]["is"])
            except FormulaError as e:
                chk.err("bad-formula", f"{a['attrs']['is']!r}: {e}", n)
                return

    def cell_value(ci, ri):
        if spec[ci]["type"] != "number":
            raise FormulaError("names a cell that is not in a number column")
        return vals[ri][ci]

    def both(name):
        c, r = name.split("@")
        if c not in names or r not in rownames:
            raise FormulaError(f"unknown cell {name}")
        return cell_value(names[c], rownames[r])

    for k, (n, cells, _) in enumerate(body):
        for ci in range(width):
            if spec[ci]["type"] != "number" or cells[ci] in ("<", "^"):
                continue
            if k in row_f:
                if cells[ci] == "":
                    continue
                node = row_f[k]

                def lookup(name, ci=ci):
                    if "@" in name:
                        return both(name)
                    if name not in rownames:
                        raise FormulaError(f"unknown row {name}")
                    return cell_value(ci, rownames[name])

                def above(ci=ci, k=k):
                    j, out = k - 1, []
                    while j >= 0 and j not in row_f:
                        if vals[j][ci] is not None:
                            out.insert(0, vals[j][ci])
                        j -= 1
                    return out
            elif ci in parsed_cols:
                node = parsed_cols[ci]

                def lookup(name, k=k):
                    if "@" in name:
                        return both(name)
                    if name not in names:
                        raise FormulaError(f"unknown column {name}")
                    return cell_value(names[name], k)

                def above():
                    raise FormulaError("above is for row formulas only")
            else:
                continue
            try:
                v = _evaluate(node, lookup, above)
            except FormulaError as e:
                chk.err("bad-formula", str(e), n)
                return
            want = "" if v is None else fmt_number(v, spec[ci]["decimals"])
            if cells[ci] != want:
                if fixes is not None:
                    fixes[(n, ci)] = want
                chk.err("wrong-value", f"cell holds {cells[ci] or '(empty)'}, its formula gives {want or '(no value)'}", n)


# ---------------------------------------------------------------- top level

def _run(text: str, fixes: Optional[dict] = None):
    issues: List[Issue] = []
    try:
        doc = _parse(text, issues)
    except ParseError as e:
        return None, [Issue(e.code, e.message, e.line)]
    chk = _Checker(doc, issues)
    seen: Dict[str, int] = {}
    for k, v in doc.meta:
        seen[k] = seen.get(k, 0) + 1
        if k in SINGLE_META and seen[k] > 1:
            issues.append(Issue("bad-meta", f"'{k}' may appear once", doc.body_line))
        if k == "date" and not _valid_date(v):
            issues.append(Issue("bad-meta", f"date {v!r} is not YYYY-MM-DD[THH:MM[:SS]zone]", doc.body_line))
        if k == "lang" and not LANG_RE.match(v):
            issues.append(Issue("bad-meta", f"lang {v!r} is not a language tag", doc.body_line))
    asset_ids = set()
    for a in doc.assets:
        if a.id in asset_ids:
            issues.append(Issue("duplicate-asset", f"asset {a.id} appears twice"))
        asset_ids.add(a.id)
        if a.encoding == "base64" and not _b64ok(a):
            issues.append(Issue("bad-base64", f"asset {a.id} is not valid base64"))
    chk.scan_body(doc.body.split("\n") if doc.body else [], doc.body_line + 1)
    for t in chk.tables:
        _check_table(t, chk, fixes)
    for n, target in chk.images:
        if not target.startswith("asset:"):
            chk.err("external-image", f"image target {target!r} is not asset:<id>", n)
        elif target[6:] not in asset_ids:
            chk.err("unknown-asset", f"no asset named {target[6:]!r}", n)
    for n, target in chk.links:
        if target.startswith("#"):
            if target[1:] not in chk.ids:
                chk.err("unknown-id", f"no element has id {target}", n)
        elif target.startswith("asset:"):
            if target[6:] not in asset_ids:
                chk.err("unknown-asset", f"no asset named {target[6:]!r}", n)
        elif not SCHEME_RE.match(target):
            chk.err("relative-link", f"link target {target!r} has no URL scheme", n)
    for n, a, has_content in chk.pages:
        of = a["attrs"].get("of")
        if has_content or not of:
            chk.err("bad-directive", ":page needs of=<id> and no content", n)
        elif of not in chk.ids:
            chk.err("unknown-id", f"no element has id #{of}", n)
    kinds: Dict[str, str] = {}
    choice_vals: Dict[str, set] = {}
    for n, kind, a, has_content in chk.fields:
        name = a["attrs"].get("name")
        if has_content or not name or not NAME_RE.match(name) or (kind == "choice" and "value" not in a["attrs"]):
            chk.err("bad-field", f":{kind} needs a valid name and no content (a choice also needs a value)", n)
            continue
        if name in kinds and (kinds[name] != kind or kind != "choice"):
            chk.err("bad-field", f"field name {name!r} is used twice", n)
            continue
        kinds[name] = kind
        if kind == "choice":
            vs = choice_vals.setdefault(name, set())
            if a["attrs"]["value"] in vs:
                chk.err("bad-field", f"choice group {name!r} repeats value {a['attrs']['value']!r}", n)
            vs.add(a["attrs"]["value"])
    form_seen = set()
    for k, v in doc.form:
        if k not in kinds:
            issues.append(Issue("bad-form", f"form entry {k!r} names no field of the body"))
        elif k in form_seen:
            issues.append(Issue("bad-form", f"form entry {k!r} appears twice"))
        elif kinds[k] == "check" and v not in ("yes", "no"):
            issues.append(Issue("bad-form", f"check {k!r} must be yes or no"))
        elif kinds[k] == "choice" and v not in choice_vals.get(k, set()):
            issues.append(Issue("bad-form", f"{v!r} is not a value of choice group {k!r}"))
        form_seen.add(k)
    if doc.comments is not None:
        _check_comments(doc, chk)
    if doc.layout is not None:
        file_lines = text.split("\n")
        start = file_lines.index("%PMD:layout") + 1 if "%PMD:layout" in file_lines else 0
        _check_layout(doc, issues, start)
    return doc, issues


# ---- layout section (LAYOUT.md section 10.1 and 10.3) -------------------------------------
# SPEC.md 0.1 (Validation, "Layout") asks a checker to check the section's form (bad-layout), its
# version (unsupported-layout) and that its faces and images are assets of the file (bad-layout).
# That needs no layout engine. Whether the section matches the document (stale-layout) is not checked.

LAYOUT_VERSIONS = {1}
_L_NUM = re.compile(r"^(?:0|-?[1-9][0-9]*)$")
_L_COLOUR = re.compile(r"^[0-9a-f]{6}$")
_L_FEATURE = re.compile(r"^[A-Za-z0-9]{4}=(?:0|[1-9][0-9]*)$")
FONT_TYPES = {"font/ttf", "font/otf"}
IMAGE_TYPES = {"image/png", "image/jpeg", "image/svg+xml"}
# record -> value kinds: N number, C colour, W word; "?" makes the last value optional
_L_RECORDS = {
    "rect": "NNNNC",
    "image": "NNNNW",
    "anchor": "NNW",
    "comment": "NNNNN",
    "field": "NNNNW?W",
    "heading": "NNN",
    "link": "NNNNW",
    "block": "N?N",
    "marker": "N",
    "lang": "?W",
}


def _l_word(w: str) -> bool:
    if not w:
        return False
    i = 0
    while i < len(w):
        if w[i] == "\\":
            if i + 1 >= len(w) or w[i + 1] not in "s\\":
                return False
            i += 2
        else:
            i += 1
    return True


def _l_value(kind: str, v: str) -> bool:
    if kind == "N":
        return bool(_L_NUM.match(v))
    if kind == "C":
        return bool(_L_COLOUR.match(v))
    return _l_word(v)


def _l_unescape(w: str) -> str:
    return w.replace("\\\\", "\x00").replace("\\s", " ").replace("\x00", "\\")


def _check_layout(doc: "Document", issues: List[Issue], first_line: int) -> None:
    def bad(msg: str, n: int) -> None:
        issues.append(Issue("bad-layout", msg, first_line + n))

    assets = {a.id: a.media_type for a in doc.assets}
    lines = doc.layout.split("\n") if doc.layout else [""]
    faces = 0
    page = False
    font = False
    for n, line in enumerate(lines, 1):
        if not line or line != line.strip(" ") or "  " in line or "\t" in line:
            bad("a record is a name and values with one space between each two; no empty lines", n)
            continue
        name, *vals = line.split(" ")
        if n == 1:
            if name != "version" or len(vals) != 1 or not _L_NUM.match(vals[0]):
                bad("the first record must be 'version <n>'", n)
                return
            if int(vals[0]) not in LAYOUT_VERSIONS:
                issues.append(Issue("unsupported-layout", f"layout version {vals[0]} is not known (known: 1)", first_line + n))
                return
            continue
        if name == "version":
            bad("'version' must be the first record only", n)
        elif name == "face":
            if page or len(vals) != 1 or not _l_word(vals[0]):
                bad("'face <asset>' records follow the version, before the first page", n)
            elif assets.get(_l_unescape(vals[0])) not in FONT_TYPES:
                bad(f"face {vals[0]!r} does not name a font asset (font/ttf or font/otf)", n)
            faces += 1
        elif name == "page":
            if len(vals) != 3 or not all(_l_value(k, v) for k, v in zip("NNW", vals)):
                bad("'page <width> <height> <label>'", n)
            page, font = True, False
        elif not page:
            bad(f"'{name}' before the first page", n)
        elif name == "font":
            if len(vals) < 3 or not _L_NUM.match(vals[0]) or not _L_NUM.match(vals[1]) or not _L_COLOUR.match(vals[2]) \
                    or not all(_L_FEATURE.match(f) for f in vals[3:]):
                bad("'font <face> <size> <colour> <tag=value>...'", n)
            elif not 0 <= int(vals[0]) < faces:
                bad(f"font face {vals[0]} is not one of the {faces} face record(s)", n)
            else:
                font = True
        elif name == "text":
            if len(vals) < 3 or len(vals) % 2 == 0 or not _L_NUM.match(vals[0]) \
                    or not all(_l_value("N" if i % 2 == 0 else "W", v) for i, v in enumerate(vals[1:])):
                bad("'text <baseline> <x> <word> ...'", n)
            elif not font:
                bad("words with no font record in force on the page", n)
        elif name in _L_RECORDS:
            spec = _L_RECORDS[name]
            need = spec.split("?")[0]
            allk = spec.replace("?", "")
            if not len(need) <= len(vals) <= len(allk) or not all(_l_value(k, v) for k, v in zip(allk, vals)):
                bad(f"'{name}' record has the wrong values", n)
            elif name == "image" and assets.get(_l_unescape(vals[4])) not in IMAGE_TYPES:
                bad(f"image {vals[4]!r} does not name an image asset", n)
            elif name == "field" and not font:
                bad("a form field with no font record in force on the page", n)
        else:
            bad(f"unknown record {name!r}", n)


def _plain(block: str) -> str:
    s = CODE_SPAN_RE.sub(lambda m: m.group(2), block)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "\ufffc", s)
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\s\{[^{}]*\}\s*$", "", s, flags=re.M)
    s = re.sub(r"^#{1,6} ", "", s, flags=re.M)
    s = s.replace("**", "").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def _check_comments(doc: Document, chk: _Checker) -> None:
    body = doc.body.split("\n")
    cids = set()
    entries = []
    for line in (doc.comments or "").split("\n"):
        dm = DIRECTIVE_RE.match(line)
        if dm and dm.group(2) == "comment":
            a = parse_attrs(dm.group(3) or "{}") or _empty_attrs()
            entries.append(a)
            if a["id"]:
                cids.add(a["id"])
                chk.add_id(a["id"], 0)
    for a in entries:
        at = a["attrs"]
        bad = None
        if "by" not in at:
            bad = "a comment needs by="
        elif "date" in at and not _valid_date(at["date"]):
            bad = f"date {at['date']!r} is not a date"
        elif "re" in at and (at["re"] not in cids or "at" in at or "quote" in at):
            bad = f"re={at['re']} names no comment, or the reply has at/quote"
        elif "at" in at:
            if not at["at"].isdigit() or not (1 <= int(at["at"]) <= len(body)) or not body[int(at["at"]) - 1].strip():
                bad = f"at={at['at']} is not a line where a block starts"
            elif "quote" in at:
                j, blk = int(at["at"]) - 1, []
                while j < len(body) and body[j].strip():
                    blk.append(body[j])
                    j += 1
                if at["quote"] not in _plain("\n".join(blk)):
                    bad = f"quote {at['quote']!r} is not in the block at line {at['at']}"
        if bad:
            chk.err("bad-comment", bad, 0)


def check(text: str) -> List[Issue]:
    """Return every problem found in a PMD file. An empty list means no problem was found."""
    return _run(text)[1]


def recalc(text: str) -> str:
    """Rewrite every cell whose formula gives another value, keeping column widths where they fit."""
    fixes: dict = {}
    doc, _ = _run(text, fixes)
    if doc is None or not fixes:
        return text
    lines = text.split("\n")
    for (n, ci), want in fixes.items():
        line = lines[n - 1]
        parts = re.split(r"(?<!\\)\|", line)
        raw = parts[ci + 1]
        right = (len(raw) - len(raw.rstrip(" "))) < (len(raw) - len(raw.lstrip(" ")))
        new = " " + want + " "
        if len(new) < len(raw):
            new = new.rjust(len(raw)) if right else new.ljust(len(raw))
        parts[ci + 1] = new
        lines[n - 1] = "|".join(parts)
    return "\n".join(lines)


def _b64ok(a: Asset) -> bool:
    try:
        a.data()
        return True
    except (binascii.Error, ValueError):
        return False


def to_dict(doc: Document) -> dict:
    return {
        "version": f"{doc.version[0]}.{doc.version[1]}",
        "meta": [{"key": k, "value": v} for k, v in doc.meta],
        "body": doc.body,
        "style": doc.style,
        "assets": [{"id": a.id, "media_type": a.media_type, "encoding": a.encoding,
                    "bytes": len(a.data()) if _b64ok(a) else None} for a in doc.assets],
        "layout": doc.layout,
        "form": [{"name": k, "value": v} for k, v in doc.form],
        "comments": doc.comments,
        "signature": list(doc.signature) if doc.signature else None,
    }
