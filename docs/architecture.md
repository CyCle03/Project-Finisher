# Architecture

The scanner is a small orchestration layer over independent analyzers. Every analyzer accepts a
project root and returns immutable `Finding` values. Reporters consume the resulting `ScanResult`;
they do not perform analysis. This keeps terminal and JSON output consistent.

The MVP uses the Python standard library and never imports or executes files from the scanned
project. New language support should add language-specific analyzers behind the same interface,
while project-wide checks such as Git and security remain reusable.

## Finding codes

Codes are stable public identifiers grouped by prefix: `ENV`, `DEP`, `STR`, `TST`, `GIT`, and
`SEC`. A code's meaning must not change incompatibly after release.

## Scoring

Category maxima total 100. Each finding deterministically subtracts 0, 3, 7, or 12 points for
info, warning, error, or critical severity, capped at zero per category. Filtering output does
not change the underlying health score.

