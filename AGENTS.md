# Working on Portable Markdown for Python

## Scope

This repository is an unofficial Python reader, checker, formula recalculator
and writer for [Portable Markdown](https://github.com/portable-markdown/spec)
0.1. It is not affiliated with the PMD project and it is not a layout engine.
Page rendering, PDF or SVG export, and `stale-layout` stay out of scope. Use
pmd-rs when a document must be drawn.

The body checker is line based. It reports the error codes named in the README.
It does not parse full CommonMark, and it does not check inline emphasis pairing.
Do not add a renderer or a third-party Markdown parser to close that gap unless
the task says so.

Version headers 0.1 and 0.2 are accepted (`SUPPORTED_VERSIONS`). The spec is
still a draft.

## Architecture

- `src/pmdpy/__init__.py` is the library: `parse`, `check`, `recalc`,
  `to_dict`, `Document.dumps` and `Document.add_asset`. Formula arithmetic uses
  `fractions.Fraction` and half-away-from-zero rounding. There are no runtime
  dependencies.
- `src/pmdpy/cli.py` is the `pmdpy` command: `check`, `json`, `recalc` and
  `pack`. `pack` maps `.ttf`, `.otf`, `.png`, `.jpg`, `.jpeg` and `.svg` itself
  instead of guessing a media type.
- `src/pmdpy/__main__.py` supports `python -m pmdpy`.
- `recalc` is one pass. A corrected line can leave a later subtotal stale.
  Callers run it again until `check` is clean. Do not hide that with a silent loop
  unless the task changes the command's contract.
- `%PMD:layout` is checked for record form, version and face or image ids only.

## Checks

Python 3.9 or newer. From a checkout:

```bash
python -m pip install pytest
PYTHONPATH=src python -W error -m pytest -q
```

`pyproject.toml` sets `filterwarnings = error` and `pythonpath = ["src"]`.
CI (`.github/workflows/ci.yml`) runs the same pytest command on Python 3.9,
3.10, 3.11, 3.12, 3.13 and 3.14.

`tests/fixtures/samples` are the official spec samples (MIT, see
`SPEC-LICENSE`). Embedded fonts are SIL OFL 1.1 (`OFL.txt`). Do not edit those
samples to make a check pass. `tests/test_samples.py` expects 5 valid files
with no issues and 23 invalid files whose error code is the file stem.

Keep `__version__` in `src/pmdpy/__init__.py` equal to `project.version` in
`pyproject.toml`.

## Releases

Keep the package version in `pyproject.toml` current. Put user-visible changes in
`CHANGELOG.md`: unfinished work under `## [Unreleased]`, and a shipped version
under `## [X.Y.Z] - YYYY-MM-DD`. Do not use a 0.x version.

`.github/workflows/publish.yml` runs only on tags `vX.Y.Z`. It refuses a tag
that is not contained in `main`, refuses a tag that does not match
`project.version` and `__version__`, runs the tests, builds an sdist and wheel,
and publishes to PyPI with trusted publishing from the `pypi` environment.
Publishing needs a required reviewer on that environment. CI does not create
the tag. Do not publish from an unmerged branch, and do not retag an existing
release to repair it.

Vulnerability reports follow `SECURITY.md`.
