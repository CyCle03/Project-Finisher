"""Git hygiene checks without executing project code."""

from pathlib import Path

from project_finisher.core import Finding, Severity

REQUIRED_PATTERNS = (".env", "*.pem", "*.key", "__pycache__/", ".venv/")


class GitAnalyzer:
    category = "git"

    def analyze(self, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        if not (root / ".git").exists():
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "GIT001",
                    "Git repository not detected",
                    "Run `git init` when you are ready to track this project.",
                )
            )
        ignore = root / ".gitignore"
        content = ignore.read_text(errors="ignore") if ignore.exists() else ""
        for pattern in REQUIRED_PATTERNS:
            if pattern not in content:
                findings.append(
                    Finding(
                        self.category,
                        Severity.WARNING,
                        "GIT002",
                        f"Sensitive or generated path is not clearly ignored: {pattern}",
                        f"Add `{pattern}` to `.gitignore`.",
                        ".gitignore" if ignore.exists() else None,
                        fixable=True,
                    )
                )
        return findings
