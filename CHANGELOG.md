# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Removed CLAUDE.md, which only pointed at AGENTS.md, so Claude Code loads the repository rules.

## [1.0.1] - 2026-12-22

### Added

- Add Context7 and DeepWiki documentation badges to the README.
- Link to the published PyPI package from the README.

## [1.0.0] - 2026-12-21

### Added

- Parser, checker, formula recalculation, writer and the `pmdpy` command for Portable Markdown 0.1.
- Error codes for the container, meta, assets, body, forms, comments, tables and formulas, covered by the official sample set.
- Form checks for the layout section (`bad-layout`, `unsupported-layout`). There is no page renderer and `stale-layout` is not checked.
