# Contributing

[한국어](CONTRIBUTING.ko.md)

Thanks for helping make AI-generated projects easier to maintain.

1. Create a virtual environment: `python -m venv .venv`.
2. Install development tools: `python -m pip install -e '.[dev]'`.
3. Run `pytest`, `ruff check .`, and `mypy` before opening a pull request.
4. Add tests for new finding codes and never include real credentials in fixtures.

Analyzer tests should cover at least one healthy case, an expected finding, malformed input, and
privacy-sensitive behavior such as redaction or symbolic-link boundaries. Fixes must support a
no-write dry run and be idempotent when applied repeatedly.

Finding codes are a public interface. Document behavior changes and avoid reusing a code
for a different meaning.
