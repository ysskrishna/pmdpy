## Why

<!-- What was wrong or missing, and who it affects. Link the issue: "Fixes #123". -->

## What changed

<!-- The changes a reviewer needs to know, in a few bullets. -->

## Screenshots

<!--
Required when the PR changes anything a user can see: CLI help text, README
examples or other visible wording.
Otherwise delete this section.

Paste the command and its output, or the rendered page. No credentials or
private documents.
-->

## How I verified

<!--
- `PYTHONPATH=src python -W error -m pytest -q` result.
- Which samples or commands you ran by hand.
-->

## Merge Danger

**Door:** <!-- two-way: a revert fully undoes it (docs, CLI wording).
one-way: a revert cannot fully undo it (file format written by pack or recalc,
version headers accepted, error codes callers match on). -->

**Blast Radius:** <!-- small: one error code or a rare path. medium: formulas,
recalc or the command output. large: every file that parse or check accepts.
Say why. -->

## Checklist

- [ ] `PYTHONPATH=src python -W error -m pytest -q` passes
- [ ] CHANGELOG describes the current project version, for user-visible changes
- [ ] `__version__` matches `project.version`
- [ ] Spec samples under `tests/fixtures/samples` were not edited
- [ ] Screenshots or command output for visible changes, or this PR changes nothing a user can see
- [ ] No AI tool, model or agent credited as an author or co-author
