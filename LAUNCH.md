# Launch drafts (not posted)

## Show HN
Title: Show HN: Portable Markdown for Python – check, recalc and write .pmd files
Body: PMD (portablemarkdown.com, on HN 11 Dec) is Markdown that lays out like a PDF: one text file with styles, fonts, images, form values and checked table formulas. The reference implementation is Rust. I wrote a pure-Python package so pipelines (invoice generators, RAG ingestion, Docling, which has an open issue asking for PMD) can read and write it: `pmdpy check` reports the spec's error codes (passes all 28 official samples), `pmdpy recalc` fixes totals that don't match their formulas using exact fractions, `pmdpy pack` turns Markdown + assets into a .pmd. https://github.com/ysskrishna/pmdpy

## X (@sivasaissk)
Portable Markdown (.pmd) = Markdown that pages like a PDF, with invoice formulas a checker can verify.

The reference impl is Rust, so I made the Python one:
pip install pmdpy
pmdpy check invoice.pmd -> "wrong-value: cell holds 1238.00, formula gives 1299.90"
https://github.com/ysskrishna/pmdpy

## Docling issue comment (docling-project/docling#5890)
For the PMD reader/writer: there is now a dependency-free Python implementation of the PMD 0.1 container, checker and formula engine (pmdpy on PyPI) that a declarative backend and serializer could build on. Happy to open a PR for the output serializer if that helps.

## Product-led follow-up (your site)
A free "PMD invoice checker" page on ysskrishna.space: drop a .pmd, see issues and a recalculated copy, all in the browser (the same checker runs under Pyodide, or port the formula engine to TypeScript). Links back to the package and your portfolio.
