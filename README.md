# Portable Markdown for Python

[![CI](https://github.com/ysskrishna/pmdpy/actions/workflows/ci.yml/badge.svg)](https://github.com/ysskrishna/pmdpy/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/pmdpy)](https://pypi.org/project/pmdpy/)
[![Context7](https://img.shields.io/badge/Context7-docs-18181B)](https://context7.com/ysskrishna/pmdpy)
[![Ask DeepWiki](https://img.shields.io/badge/DeepWiki-ask-18181B)](https://deepwiki.com/ysskrishna/pmdpy)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/ysskrishna/pmdpy/blob/main/LICENSE)
[![Author site](https://img.shields.io/badge/author-ysskrishna.space-informational)](https://ysskrishna.space)

Read, check, recalculate and write [Portable Markdown](https://portablemarkdown.com) (`.pmd`) files from Python. Pure Python, no runtime dependencies. The package and the command are both `pmdpy`.

PMD is a document format (draft 0.1, published 11 Dec 2026): one plain-text file holding Markdown, styles, fonts, images, form values and comments, meant to lay out to the same pages everywhere. The reference implementation is [pmd-rs](https://github.com/portable-markdown/pmd-rs) in Rust. This package is unofficial and is not affiliated with the PMD project.

## Features

Tested against every sample in the official spec repo (5 valid, 23 invalid, vendored in `tests/fixtures/samples` under the spec's MIT licence): all 5 valid files pass and all 23 invalid files report exactly the error they are named after.

- Container: encoding (no BOM, no CR), version line, section order, `%PMD:end` (`unsupported-version`, `section-order`, `missing-end`).
- Meta keys, single-entry keys, dates and language tags (`bad-meta`, `bad-attribute`).
- Assets: ids, encodings, base64 decoding, image targets (`bad-base64`, `unknown-asset`, `external-image`).
- Body: `*`/`+` bullets, indentation outside list items, unclosed fences, duplicate ids, internal links, relative links (`bad-list-marker`, `bad-indent`, `unclosed-fence`, `duplicate-id`, `unknown-id`, `relative-link`).
- Forms and page references (`bad-field`, `bad-form`, `bad-directive`).
- Comments: `by`, dates, `at` lines, quotes, replies (`bad-comment`).
- Tables: row widths, `table` directives, `column` lines, typed number/date cells, joined-cell markers (`bad-table`, `bad-column`, `bad-cell`).
- Formulas: the full 0.1 grammar (`+ - * /`, `sum/count/min/max(above)`, `abs`, `round`, `column@row`), exact fraction arithmetic, half-away-from-zero rounding, and `wrong-value` when a stated number disagrees. `recalc` rewrites those cells.

## Installation

Python 3.9 or newer.

```bash
pip install pmdpy
```

## Usage

```bash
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

## Development

From a checkout:

```bash
git clone https://github.com/ysskrishna/pmdpy
cd pmdpy
pip install .
python -m pip install pytest
PYTHONPATH=src python -W error -m pytest -q
```

CI runs that command on Python 3.9, 3.10, 3.11, 3.12, 3.13 and 3.14. Warnings are errors (`filterwarnings = error` in `pyproject.toml`).

## Limits

- Layout is checked for form only. `LAYOUT.md` (style, page layout, PDF/SVG export) is proposed for PMD 0.2. The `%PMD:layout` section's records, version and faces/images (`bad-layout`, `unsupported-layout`) are checked as SPEC.md 0.1 asks, with no layout engine. Whether the section matches the document (`stale-layout`) is not checked, and nothing is rendered. Use pmd-rs for that.
- The body checker is line based. It covers the error codes above, not a full CommonMark parse; inline emphasis pairing is not validated.
- `recalc` makes one pass, like a checker: a fixed line total can make the subtotal stale; run it again until `check` is clean.
- The spec is a draft and may change before its own 1.0. Version headers 0.1 and 0.2 are accepted.

## Project links

- [Source code](https://github.com/ysskrishna/pmdpy)
- [PyPI package](https://pypi.org/project/pmdpy/)
- [Issue tracker](https://github.com/ysskrishna/pmdpy/issues)
- [Changelog](CHANGELOG.md)

## Built and maintained by

Portable Markdown for Python is built and maintained by:

| | Name | GitHub | Role |
|---|------|--------|------|
| <img src="https://github.com/ysskrishna.png?size=120" width="60" height="60" alt="Y. Siva Sai Krishna"> | **Y. Siva Sai Krishna** | [@ysskrishna](https://github.com/ysskrishna) | Creator |

## Changelog

See [CHANGELOG](CHANGELOG.md) for release history.

## Support

If you find this tool helpful:

- ⭐ Star the repository
- 🐛 [Report issues](https://github.com/ysskrishna/pmdpy/issues)
- 🔀 Submit pull requests
- 💝 [Sponsor on GitHub](https://github.com/sponsors/ysskrishna)

## License

MIT © [Y. Siva Sai Krishna](https://github.com/ysskrishna) - see [LICENSE](LICENSE) for details.

Spec samples in `tests/fixtures/samples` are from [portable-markdown/spec](https://github.com/portable-markdown/spec) (MIT). Their embedded fonts are under the SIL OFL 1.1 (`OFL.txt`).

---

<p align="left">
  <a href="https://github.com/ysskrishna">Author's GitHub</a> •
  <a href="https://linkedin.com/in/ysskrishna">Author's LinkedIn</a> •
  <a href="https://ysskrishna.space">Author's site</a> •
  <a href="https://github.com/ysskrishna/pmdpy/issues">Report Issues</a>
</p>
