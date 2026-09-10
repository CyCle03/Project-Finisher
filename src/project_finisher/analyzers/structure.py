"""Repository structure and documentation checks."""

from pathlib import Path

from project_finisher.core import Finding, Severity


class StructureAnalyzer:
    category = "structure"

    def analyze(self, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        readmes = [
            root / name
            for name in ("README.md", "README.rst", "README.txt")
            if (root / name).exists()
        ]
        if not readmes:
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "STR001",
                    "README is missing",
                    "Add a README with purpose, installation, and quick-start instructions.",
                )
            )
        elif "install" not in readmes[0].read_text(errors="ignore").lower():
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "STR002",
                    "README may be missing installation instructions",
                    "Add an Installation section with reproducible commands.",
                    readmes[0].name,
                )
            )
        if not any((root / name).exists() for name in ("LICENSE", "LICENSE.md", "COPYING")):
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "STR003",
                    "License file is missing",
                    "Choose a license and add its full text at the repository root.",
                )
            )
        if not (root / ".gitignore").exists():
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "STR004",
                    ".gitignore is missing",
                    "Add a Python-aware `.gitignore`.",
                    fixable=True,
                )
            )
        return findings
