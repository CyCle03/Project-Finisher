"""Conservative credential-pattern checks."""

from __future__ import annotations

import re

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity

ASSIGNMENT = re.compile(
    r"(?i)[\"']?\b(api[_-]?key|password|secret|token)\b[\"']?\s*[:=]\s*"
    r"([\"'])([^\"']{8,})\2"
)
PRIVATE_KEY = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
KNOWN_TOKEN = re.compile(r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{20,})\b")


class SecurityAnalyzer:
    category = "security"

    def analyze(self, context: ProjectContext) -> list[Finding]:
        findings: list[Finding] = []
        for path in context.files:
            try:
                if path.stat().st_size > 1_000_000:
                    continue
                lines = path.read_text(errors="ignore").splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                private_key = PRIVATE_KEY.search(line)
                known_token = KNOWN_TOKEN.search(line)
                assignment = ASSIGNMENT.search(line)
                if private_key or known_token or assignment:
                    severity = Severity.CRITICAL if private_key or known_token else Severity.WARNING
                    code = "SEC002" if private_key else "SEC003" if known_token else "SEC001"
                    message = (
                        "Private key material detected (value redacted)"
                        if private_key
                        else "Known credential pattern detected (value redacted)"
                        if known_token
                        else "Possible hard-coded credential (value redacted)"
                    )
                    findings.append(
                        Finding(
                            self.category,
                            severity,
                            code,
                            message,
                            "Remove the value from source, rotate it if real, and load it "
                            "from a protected environment variable.",
                            context.relative(path),
                            number,
                            confidence="high" if private_key or known_token else "low",
                        )
                    )
        return findings
