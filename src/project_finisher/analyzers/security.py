"""Conservative credential-pattern checks."""

from __future__ import annotations

import re
from pathlib import Path

from project_finisher.core import Finding, Severity

ASSIGNMENT = re.compile(
    r"(?i)\b(api[_-]?key|password|secret|token)\b\s*[:=]\s*['\"]([^'\"]{8,})['\"]"
)
PRIVATE_KEY = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
SKIP_PARTS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache"}


class SecurityAnalyzer:
    category = "security"

    def analyze(self, root: Path) -> list[Finding]:
        findings: list[Finding] = []
        for path in root.rglob("*"):
            if not path.is_file() or any(
                part in SKIP_PARTS for part in path.relative_to(root).parts
            ):
                continue
            try:
                if path.stat().st_size > 1_000_000:
                    continue
                lines = path.read_text(errors="ignore").splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                if ASSIGNMENT.search(line) or PRIVATE_KEY.search(line):
                    findings.append(
                        Finding(
                            self.category,
                            Severity.CRITICAL,
                            "SEC001",
                            "Possible hard-coded credential (value redacted)",
                            "Remove the value from source, rotate it if real, and load it "
                            "from a protected environment variable.",
                            str(path.relative_to(root)),
                            number,
                        )
                    )
        return findings
