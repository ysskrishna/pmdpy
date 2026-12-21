"""pmdpy: check, inspect, recalc and pack Portable Markdown (.pmd) files."""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from . import Document, __version__, check, parse, recalc, to_dict, ParseError


ASSET_TYPES = {".ttf": "font/ttf", ".otf": "font/otf", ".png": "image/png", ".jpg": "image/jpeg",
               ".jpeg": "image/jpeg", ".svg": "image/svg+xml"}


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="pmdpy", description=__doc__)
    ap.add_argument("--version", action="version", version=f"pmdpy {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="report every problem in one or more .pmd files (exit 1 if any)")
    c.add_argument("files", nargs="+")
    c.add_argument("--json", action="store_true", help="print issues as JSON")
    j = sub.add_parser("json", help="print the file's sections as JSON")
    j.add_argument("file")
    r = sub.add_parser("recalc", help="rewrite cells that do not hold what their formula gives")
    r.add_argument("file")
    r.add_argument("output", nargs="?", help="write here instead of stdout")
    p = sub.add_parser("pack", help="make a .pmd file from a Markdown body and asset files")
    p.add_argument("body", help="Markdown body (PMD 0.1 dialect)")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--meta", action="append", default=[], metavar="KEY=VALUE")
    p.add_argument("--asset", action="append", default=[], metavar="ID=PATH")
    p.add_argument("--style", help="CSS file for the style section")
    a = ap.parse_args(argv)

    if a.cmd == "check":
        bad = 0
        report = {}
        for path in a.files:
            issues = check(_read(path))
            report[path] = [vars(i) for i in issues]
            if issues:
                bad += 1
            if not a.json:
                for i in issues:
                    print(f"{path}:{i.line}: {i.code}: {i.message}")
                if not issues:
                    print(f"{path}: ok")
        if a.json:
            print(json.dumps(report, indent=2))
        return 1 if bad else 0
    if a.cmd == "json":
        try:
            doc = parse(_read(a.file))
        except ParseError as e:
            print(f"{a.file}:{e.line}: {e.code}: {e.message}", file=sys.stderr)
            return 1
        print(json.dumps(to_dict(doc), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == "recalc":
        out = recalc(_read(a.file))
        if a.output:
            with open(a.output, "w", encoding="utf-8", newline="") as f:
                f.write(out)
        else:
            sys.stdout.write(out)
        return 0
    if a.cmd == "pack":
        doc = Document()
        for kv in a.meta:
            k, sep, v = kv.partition("=")
            if not sep or not k.strip() or "\n" in kv or "\r" in kv or ":" in k:
                print(f"pack: bad --meta {kv!r}: use KEY=VALUE on one line, no ':' in the key", file=sys.stderr)
                return 2
            doc.meta.append((k.strip(), v.strip()))
        doc.body = _read(a.body).replace("\r\n", "\n")
        if a.style:
            doc.style = _read(a.style).replace("\r\n", "\n")
        for spec in a.asset:
            ident, _, path = spec.partition("=")
            # An explicit table, not mimetypes: older Pythons do not know font/ttf and would guess wrongly.
            mt = ASSET_TYPES.get(os.path.splitext(path)[1].lower())
            if not ident or not mt:
                print(f"pack: --asset {spec!r}: need ID=PATH with a .ttf .otf .png .jpg .jpeg or .svg file", file=sys.stderr)
                return 2
            with open(path, "rb") as f:
                data = f.read()
            enc = "base64"
            if mt == "image/svg+xml":
                try:
                    data.decode("utf-8")
                    enc = "utf8" if b"\n%PMD" not in data and not data.startswith(b"%PMD") else "base64"
                except UnicodeDecodeError:
                    enc = "base64"
            doc.add_asset(ident, mt, data, enc)
        text = doc.dumps()
        with open(a.output, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        issues = check(text)
        for i in issues:
            print(f"{a.output}:{i.line}: {i.code}: {i.message}", file=sys.stderr)
        print(f"wrote {a.output} ({os.path.getsize(a.output)} bytes)")
        return 1 if issues else 0
    return 2
