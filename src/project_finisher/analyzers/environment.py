"""Python environment checks."""

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity


class EnvironmentAnalyzer:
    category = "environment"
    supported_languages = frozenset({"python"})

    def analyze(self, context: ProjectContext) -> list[Finding]:
        findings: list[Finding] = []
        if not context.with_suffix(".py") and context.named("pyproject.toml") is None:
            findings.append(
                Finding(
                    self.category,
                    Severity.INFO,
                    "ENV001",
                    "No Python project detected",
                    "Point the scanner at a Python project directory.",
                )
            )
        if not any((context.root / name).is_dir() for name in (".venv", "venv")):
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "ENV002",
                    "No local virtual environment detected",
                    "Create one with `python -m venv .venv` "
                    "(or use an external environment manager).",
                )
            )
        return findings
