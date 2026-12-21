# pmdpy: Portable Markdown (.pmd) for Python

Read, check, recalculate and write [Portable Markdown](https://portablemarkdown.com) (`.pmd`) files from Python. Pure Python, no dependencies.

PMD is a new document format (draft 0.1, published 11 Dec 2026): one plain-text file holding Markdown, styles, fonts, images, form values and comments, meant to lay out to the same pages everywhere, like a PDF a program can read without extraction. The reference implementation is [pmd-rs](https://github.com/portable-markdown/pmd-rs) in Rust. This is an unofficial package, not affiliated with the PMD project. It is the Python side: for document pipelines, invoice generators, LLM/RAG ingestion and converters such as Docling ([docling#5890](https://github.com/docling-project/docling/issues/5890) asks for PMD input and output).

```bash
pip install pmdpy
pmdpy check invoice.pmd           # every problem, with the spec's error codes
pmdpy recalc invoice.pmd out.pmd  # rewrite totals that don't match their formulas
pmdpy json form.pmd               # sections, meta, form values as JSON
pmdpy pack body.md -o report.pmd --meta title=Report --asset chart=chart.svg
```

```python
import pmdpy as pmd

issues = pmd.check(open("invoice.pmd", encoding="utf-8").read())
for i in issues:
    print(i.line, i.code, i.message)       # e.g. 23 wrong-value cell holds 1238.00, its formula gives 1299.90

doc = pmd.Document(meta=[("title", "Q4 report"), ("lang", "en")], body="# Q4 {#top}\n\n![Chart](asset:chart)")
doc.add_asset("chart", "image/png", open("chart.png", "rb").read())
open("q4.pmd", "w", encoding="utf-8").write(doc.dumps())
```

## What it checks (PMD 0.1)

Tested against every sample in the official spec repo (5 valid, 23 invalid, vendored in `tests/fixtures/samples` under the spec's MIT licence): all 5 valid files pass and all 23 invalid files report exactly the error they are named after.

- Container: encoding (no BOM, no CR), version line, section order, `%PMD:end` (`unsupported-version`, `section-order`, `missing-end`).
- Meta keys, single-entry keys, dates and language tags (`bad-meta`, `bad-attribute`).
- Assets: ids, encodings, base64 decoding, image targets (`bad-base64`, `unknown-asset`, `external-image`).
- Body: `*`/`+` bullets, indentation outside list items, unclosed fences, duplicate ids, internal links, relative links (`bad-list-marker`, `bad-indent`, `unclosed-fence`, `duplicate-id`, `unknown-id`, `relative-link`).
- Forms and page references (`bad-field`, `bad-form`, `bad-directive`).
- Comments: `by`, dates, `at` lines, quotes, replies (`bad-comment`).
- Tables: row widths, `table` directives, `column` lines, typed number/date cells, joined-cell markers (`bad-table`, `bad-column`, `bad-cell`).
- **Formulas**: the full 0.1 grammar (`+ - * /`, `sum/count/min/max(above)`, `abs`, `round`, `column@row`), exact fraction arithmetic, half-away-from-zero rounding, and `wrong-value` when a stated number disagrees. `recalc` rewrites those cells.

## Limits

- **Layout is checked for form only.** `LAYOUT.md` (style, page layout, PDF/SVG export) is proposed for PMD 0.2. The `%PMD:layout` section's records, version and faces/images (`bad-layout`, `unsupported-layout`) are checked as SPEC.md 0.1 asks, with no layout engine. Whether the section matches the document (`stale-layout`) is not checked, and nothing is rendered. Use pmd-rs for that.
- The body checker is line based. It covers the error codes above, not a full CommonMark parse; inline emphasis pairing is not validated.
- `recalc` makes one pass, like a checker: a fixed line total can make the subtotal stale; run it again until `check` is clean.
- The spec is a draft and may change before 1.0. Versions 0.1 and 0.2 headers are accepted.

## License

MIT. Spec samples in `tests/fixtures/samples` are from portable-markdown/spec (MIT); their embedded fonts are under the SIL OFL 1.1 (`OFL.txt`).
