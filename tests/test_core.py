from fractions import Fraction

import pytest

import pmdpy as pmd
from pmdpy import fmt_number, parse_formula, round_half_away, FormulaError

INVOICE = """%PMD-0.1
%PMD:meta
title: Test invoice
date: 2026-12-13
%PMD:body
::: table {#lines}
:: column {name=item}
:: column {name=qty type=number}
:: column {name=price type=number decimals=2 unit=EUR}
:: column {name=net type=number decimals=2 unit=EUR is="qty * price"}
| Item | Qty | Unit price | Net |
|:--|--:|--:|--:|
| Paper | 12 | 4.50 | 54.00 |
| Toner | 21 | 61.90 | 1238.00 |
| Subtotal | | | 1292.00 | {name=subtotal is="sum(above)"}
| VAT 22% | | | 284.24 | {name=vat is="round(subtotal * 0.22, 2)"}
| Total | | | 1576.24 | {is="subtotal + vat"}
:::
%PMD:end
"""


def test_rounding_half_away_from_zero():
    assert fmt_number(Fraction("0.125"), 2) == "0.13"
    assert fmt_number(Fraction("-0.125"), 2) == "-0.13"
    assert fmt_number(Fraction(1, 3) * 3, 0) == "1"
    assert fmt_number(Fraction("-0.001"), 2) == "0.00"
    assert round_half_away(Fraction("2.5"), 0) == 3


def test_formula_grammar():
    assert parse_formula("round(subtotal * 0.22, 2)")[0] == "round"
    assert parse_formula("sum(above)") == ("agg", "sum")
    for bad in ["qty *", "foo(above)", "round(x, 22)", "(a", "a b"]:
        with pytest.raises(FormulaError):
            parse_formula(bad)


def test_wrong_value_then_recalc_fixes_every_dependent_cell():
    codes = [i.code for i in pmd.check(INVOICE)]
    assert codes.count("wrong-value") == 1  # only Toner net; totals are checked against stated numbers
    fixed = pmd.recalc(INVOICE)
    assert "| 1299.90 |" in fixed
    # after one pass the subtotal is now stale, so a second pass settles the rest
    twice = pmd.recalc(fixed)
    again = pmd.recalc(twice)
    assert pmd.check(pmd.recalc(again)) == []


def test_division_by_zero_requires_empty_cell():
    doc = INVOICE.replace('is="qty * price"', 'is="qty / 0"').replace("54.00", "").replace("1238.00", "")
    doc = doc.replace("| 1292.00 | {name=subtotal is=\"sum(above)\"}", "| 0.00 | {name=subtotal is=\"sum(above)\"}")
    doc = doc.replace("284.24", "0.00").replace("1576.24", "0.00")
    assert pmd.check(doc) == []


def test_writer_roundtrip_and_assets():
    d = pmd.Document(meta=[("title", "Hello"), ("lang", "en")], body="# Hello {#top}\n\n![Logo](asset:logo)\n\n[Back](#top)")
    d.add_asset("logo", "image/png", b"\x89PNG\r\n\x1a\n" + bytes(range(200)))
    d.form = []
    text = d.dumps()
    assert text.startswith("%PMD-0.1\n%PMD:meta\n") and text.endswith("%PMD:end\n")
    assert pmd.check(text) == []
    back = pmd.parse(text)
    assert back.assets[0].data()[:4] == b"\x89PNG"
    assert back.get("title") == "Hello"
    assert back.dumps() == text


def test_container_errors():
    assert pmd.check("%PMD-0.1\r\n")[0].code == "bad-encoding"
    assert pmd.check("hello\n")[0].code == "not-pmd"
    ok = "%PMD-0.1\n%PMD:meta\n%PMD:body\nHi\n%PMD:end\n"
    assert pmd.check(ok) == []
    assert pmd.check(ok.replace("%PMD:body\nHi\n", "%PMD:body\nHi\n%PMD:form\n%PMD:style\n"))[0].code == "section-order"


def test_forms_and_page_refs():
    body = "# Sign up {#s}\n\nName: :field{name=full-name}\n\nSize: :choice{name=size value=s} S :choice{name=size value=l} L\n\nSee page :page{of=s}."
    base = "%PMD-0.1\n%PMD:meta\ntitle: F\n%PMD:body\n" + body + "\n%PMD:form\nfull-name: Ada\nsize: {v}\n%PMD:end\n"
    assert pmd.check(base.replace("{v}", "l")) == []
    assert [i.code for i in pmd.check(base.replace("{v}", "xl"))] == ["bad-form"]
    assert "unknown-id" in [i.code for i in pmd.check(base.replace("{v}", "l").replace("of=s", "of=nope"))]


def test_code_spans_and_fences_are_not_checked_as_links():
    t = "%PMD-0.1\n%PMD:meta\n%PMD:body\nUse \x60[x](rel.md)\x60 here.\n\n\x60\x60\x60md\n![a](b.png)\n    indented\n\x60\x60\x60\n%PMD:end\n"
    assert pmd.check(t) == []
