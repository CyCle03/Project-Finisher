"""Test-readiness checks."""

import re

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity


class TestAnalyzer:
    category = "tests"
    supported_languages = frozenset({"python", "javascript"})

    def analyze(self, context: ProjectContext) -> list[Finding]:
        has_tests = any(
            path.name.startswith("test_")
            or path.name.endswith("_test.py")
            or ".test." in path.name
            or ".spec." in path.name
            or path.name in {"tests.js", "tests.ts"}
            or bool(re.match(r"test[A-Z_]", path.stem))
            for path in context.files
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
