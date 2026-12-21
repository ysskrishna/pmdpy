# Security policy

## Supported versions

Security fixes target the latest published stable release and `main`. Older
releases and unmerged branches are not maintained separately.

## Report a vulnerability

Use [GitHub's private vulnerability reporting](https://github.com/ysskrishna/pmdpy/security/advisories/new).
Include the affected version or commit, reproduction steps, and likely impact.
Do not post credentials or exploit details in public issues.

The maintainer will review the report and coordinate a fix and disclosure. There
is no guaranteed response time or bug bounty program.

## What this package does with files

`pmdpy` reads the `.pmd` paths and asset files you pass on the command line, and
writes only the output path you name. It does not open the network. Checking a
file does not execute document content.
