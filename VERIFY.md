# VERIFY: pmdpy (Portable Markdown for Python, unofficial)

Reviewed and finished 15 Dec 2026 (draft from 13 Dec). Nothing was pushed or published.

## Naming (changed from the draft)
The draft published as PyPI `portable-markdown`, the spec organisation's name. It is now PyPI distribution **`pmdpy`**, import `pmdpy`, command `pmdpy`, repo `ysskrishna/pmdpy`, and the README says it is unofficial. Free today (15 Dec): PyPI `pmdpy` 404, PyPI `portable-markdown` 404, GitHub `ysskrishna/pmdpy` 404. pmd-rs (Rust) is the only other implementation found; GitHub search on 15 Dec found no Python PMD checker.

## Sources re-checked (15 Dec 2026)
- HN "Portable Markdown – A PDF Alternative": https://news.ycombinator.com/item?id=50859578 (577 points, 272 comments, posted 2026-12-11T21:32Z). Real.
- docling issue #5890, open, by wittjeff, 12 Dec: https://github.com/docling-project/docling/issues/5890 . It asks for PMD input and output in Docling; it does not name a Python package.
- Spec repo https://github.com/portable-markdown/spec : HEAD 1fa5557 (12 Dec). The 5 valid + 23 invalid samples in tests/fixtures are byte-identical to it.

## Main changes vs the draft
- **bad-layout sample no longer skipped.** SPEC.md 0.1 (Validation, "Layout") requires checking the section's form, version and faces/images, and LAYOUT.md section 10.3 says that needs no layout. Implemented from section 10.1: record names and value types (numbers, colours, escaped words, features), version first, faces before pages, font/face references, fonts and images naming real font/image assets (unsupported-layout for versions other than 1). stale-layout is not checked.
- Now 23 of 23 official invalid samples report exactly their named code; 5 of 5 valid samples are clean.
- `pack`: explicit media-type table (the draft used mimetypes, which misses fonts on older Pythons), errors on unknown asset types and on malformed --meta, SVG only stored as utf8 when safe.
- Package renamed to pmdpy; CI on 3.9-3.14 with verified SHA pins; publish workflow guards tag-on-main and tag/version match.

## Results (my computer, `PYTHONPATH=src python -W error -m pytest`)
**63 passed** on Python 3.9, 3.10, 3.11, 3.12, 3.13, 3.14 (was 40 passed + 1 skipped). Wheel built with `uv build`, installed in a clean venv: `pmdpy --version`, `pmdpy check` on the official invoice and bad-layout samples, `pmdpy recalc` on wrong-value.

## Not verified
- Interop with pmd-rs beyond the spec samples (not built here); the layout checks follow LAYOUT.md section 10 as written, which is a 0.2 proposal and may change.
- Full CommonMark validation, rendering, stale-layout.
- Workflows on real runners.

## Ship (about 15 min)
1. `tar xzf pmdpy.tar.gz && cd pmdpy` (one commit on main, author ysskrishna).
2. Create empty public repo `ysskrishna/pmdpy`; `git remote add origin git@github.com:ysskrishna/pmdpy.git && git push -u origin main`.
3. Settings > Environments: create `pypi` with yourself as required reviewer.
4. PyPI > Publishing > pending publisher: project `pmdpy`, owner `ysskrishna`, repo `pmdpy`, workflow `publish.yml`, environment `pypi`.
5. `git tag v0.1.0 && git push origin v0.1.0`, approve the deployment.
6. Check: `pipx run pmdpy --version`.
Do not comment on docling#5890 until the package is live (LAUNCH.md has a draft; post it yourself in your own words).
