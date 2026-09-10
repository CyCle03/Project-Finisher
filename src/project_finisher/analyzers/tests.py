"""Test-readiness checks."""

from pathlib import Path

from project_finisher.core import Finding, Severity


class TestAnalyzer:
    category = "tests"

    def analyze(self, root: Path) -> list[Finding]:
        has_tests = any(root.rglob("test_*.py")) or any(root.rglob("*_test.py"))
        return (
            []
            if has_tests
            else [
                Finding(
                    self.category,
                    Severity.WARNING,
                    "TST001",
                    "No tests detected",
                    "Add focused tests under `tests/` and run them in CI.",
                    fixable=True,
                )
            ]
        )
