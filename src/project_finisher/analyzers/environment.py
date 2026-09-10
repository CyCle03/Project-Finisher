"""Python environment checks."""

from pathlib import Path

from project_finisher.core import Finding, Severity


class EnvironmentAnalyzer:
    category = "environment"

    def analyze(self, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        if not any(root.rglob("*.py")) and not (root / "pyproject.toml").exists():
            findings.append(
                Finding(
                    self.category,
                    Severity.INFO,
                    "ENV001",
                    "No Python project detected",
                    "Point the scanner at a Python project directory.",
                )
            )
        if not any((root / name).is_dir() for name in (".venv", "venv")):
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
