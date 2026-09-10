"""Test-readiness checks."""

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity


class TestAnalyzer:
    category = "tests"

    def analyze(self, context: ProjectContext) -> list[Finding]:
        has_tests = any(
            path.name.startswith("test_") or path.name.endswith("_test.py")
            for path in context.with_suffix(".py")
        )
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
