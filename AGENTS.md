# `Project-Finisher` Agent Guide

## Turn-0 Environment & Coordinates
- **Stack:** Python `>=3.10`, `uv`, `pytest`, `ruff`, `mypy` (strict mode).
- **Dependencies:** `.venv` is pre-installed in the repo root; do not run `uv sync` or `pip install` unprompted.
- **Key Paths:**
  - `src/project_finisher/` (CLI & health check engine)
  - `tests/`
  - `pyproject.toml`, `docs/`

## Verification Gate
- Run all checks in one chained command:
  - PowerShell: `.venv\Scripts\python.exe -m pytest -q; if ($?) { .venv\Scripts\ruff.exe check . }; if ($?) { .venv\Scripts\mypy.exe src }`
  - Bash (Linux/macOS): `.venv/bin/pytest -q && .venv/bin/ruff check . && .venv/bin/mypy src`
