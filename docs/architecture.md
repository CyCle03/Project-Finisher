# Architecture

[한국어](architecture.ko.md) · [Finding reference](findings.md)

The scanner is a small orchestration layer over independent analyzers. A shared `ProjectContext`
indexes files once, excludes generated directories, and never follows symbolic links. Every
analyzer accepts that context and returns immutable `Finding` values. Reporters consume the
resulting `ScanResult`; they do not perform analysis. This keeps terminal and JSON output consistent.

The scanner uses small parsing dependencies but never imports or executes files from the scanned
project. Language-specific analyzers share the same interface, while project-wide checks such as
Git and security remain reusable.

## Finding codes

Codes are stable public identifiers grouped by prefix: `ENV`, `DEP`, `STR`, `TST`, `GIT`, and
`SEC`. A code's meaning must not change incompatibly after release.

## Scoring

Category maxima total 100. Each finding deterministically subtracts 0, 3, 7, or 12 points for
info, warning, error, or critical severity, capped at zero per category. Filtering output does
not change the underlying health score. JSON distinguishes total and displayed finding counts.

## Safe fixes

Fixes are planned separately from analysis, rendered as unified diffs, and are dry-run by default.
`--apply` writes each changed file through a temporary sibling followed by an atomic replacement.
The initial fixer only appends missing `.gitignore` rules; it does not delete or rewrite user code.

## Security boundary

The scanner does not import or execute target code. Files reached through symbolic links and common
generated or dependency directories are excluded. Credential findings contain only file locations,
line numbers, and redacted descriptions.

## Language routing and suppressions

`ProjectContext.languages` routes language-specific analyzers while repository-wide checks remain
shared. Nested manifests support monorepos. Reviewed codes and glob paths can be suppressed through
`.project-finisher.toml`; suppression occurs before scoring. Every finding exposes a confidence level.
