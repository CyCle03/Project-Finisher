# Project Finisher

[한국어 문서](README.ko.md) · [Finding reference](docs/findings.md) ·
[Architecture](docs/architecture.md) · [Changelog](CHANGELOG.md) ·
[Contributing](CONTRIBUTING.md)

> AI coding tools can generate code quickly. Project Finisher checks what happens after generation.

Project Finisher is a deterministic, local-first CLI for Python and JavaScript/TypeScript projects
that answers a project-level question:
**is this repository ready to run, maintain, share, and deploy?** It finds environment,
dependency, structure, test, Git, and security hygiene issues, then gives concrete next steps.

It does not replace Ruff, mypy, or pytest. It sits one level above them, does not execute the
scanned project, and does not send source code or credentials anywhere.

## Installation

Project Finisher requires Python 3.10 or newer.

```bash
git clone https://github.com/CyCle03/Project-Finisher.git
cd Project-Finisher
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
```

For development:

```bash
python -m pip install -e '.[dev]'
```

## Quick Start

```bash
project-finisher scan .
project-finisher scan . --json
project-finisher scan . --category security
project-finisher scan . --severity warning
```

`--severity` is a minimum threshold. Filters affect displayed findings and the exit code, but the
score always represents the complete scan.

Exit codes are CI-friendly: `0` means the displayed result has no findings, `1` means findings
were displayed, and `2` means the scan could not run.

Safe fixes are previewed by default and written only with explicit consent:

```bash
project-finisher fix .
project-finisher fix . --apply
```

The first safe fixer adds missing Python, generated-file, and credential patterns to `.gitignore`.
It never removes user content or dependencies.

## Example Output

```text
Project Finisher

Project: Python

Tests
! [TST001] No tests detected
  Fix: Add focused tests under `tests/` and run them in CI.

Score
Environment      20/20
Dependencies     20/20
Structure        20/20
Tests            12/15
Git              15/15
Security         10/10
Total            97/100
```

## Checks

- Environment: detected language and Python virtual-environment signals
- Dependencies: requirements, PEP 621 and Poetry `pyproject.toml`, Pipfile, Poetry lock, uv lock,
  PEP 508 requirements, common import/distribution aliases, and undeclared imports
- Structure: README, installation guidance, license, and `.gitignore`
- JavaScript/TypeScript: nested package manifests, common lock files, imports, and dependencies
- Tests: Python and JavaScript/TypeScript test filename conventions
- Git: repository/worktree presence, effective sensitive/generated rules, and tracked sensitive files
- Security: likely assignments, known token shapes, and private-key headers, with values redacted

Static evidence can be ambiguous. Dependency and environment signals are warnings or information
when the scanner cannot safely prove an error.

See the [finding reference](docs/findings.md) for every stable code and recommended response.

## Suppressing Accepted Findings

Create `.project-finisher.toml` when a reviewed finding or generated path is intentionally accepted:

```toml
[suppress]
codes = ["ENV002"]
paths = ["generated/**", "tests/fixtures/**"]
```

Each JSON finding includes `confidence` (`low`, `medium`, or `high`) to help integrations prioritize
manual review. Suppression happens before scoring and should be committed only with a clear reason.

## JSON Output

`--json` emits a versioned document containing project metadata, filter metadata, category scores,
a summary, and stable finding objects. `finding_count` is the complete scan count,
`displayed_finding_count` is the count after filters, and scores always describe the complete scan.
The format is intended for future editors, CI integrations, and dashboards.

```json
{
  "schema_version": "1.0",
  "summary": {
    "score": 97,
    "finding_count": 1,
    "displayed_finding_count": 0
  },
  "filter": {
    "category": "security",
    "minimum_severity": "warning"
  },
  "findings": []
}
```

## Development

```bash
python -m pip install -e '.[dev]'
pytest
ruff check .
mypy
```

CI runs the tests on Python 3.10 through 3.13 and runs lint and type checking separately.

## Current Limitations

- Import-to-distribution matching uses a small built-in alias table and may need manual verification.
- JavaScript import analysis is intentionally conservative and does not fully parse every syntax form.
- Static analysis cannot prove that every declared dependency is used at runtime.
- Automatic fixes currently cover only missing `.gitignore` rules.

## Architecture

Analyzers are independent and return a shared immutable `Finding` model. The scanner aggregates
and scores findings; terminal and JSON reporters only render the result. See
[`docs/architecture.md`](docs/architecture.md) for scoring and extension guidance.

## Roadmap

- Additional safe, previewable automatic fixes
- Richer Python packaging and dependency reconciliation
- JavaScript/TypeScript, Rust, Go, and Java analyzers
- GitHub Actions and pre-commit integrations
- Optional local or user-configured AI explanations and patch proposals

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). New checks should have stable finding codes, actionable
recommendations, and tests. Please never commit real secrets in fixtures.

## License

MIT. See [`LICENSE`](LICENSE).
