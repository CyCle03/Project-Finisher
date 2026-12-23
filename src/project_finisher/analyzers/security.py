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
EMBEDDED_URL = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^:\s/@]+:([^@\s/]+)@[^\s/]+")

_ENV_TEMPLATE_NAMES = frozenset({".env.example", ".env.sample", ".env.template"})
_PLACEHOLDER_MARKERS = ("example", "placeholder", "changeme", "dummy", "your_", "your-")
_DEFAULT_RECOMMENDATION = (
    "Remove the value from source, rotate it if real, and load it "
    "from a protected environment variable."
)


def _is_placeholder(value: str) -> bool:
    """Return True when a captured credential looks like a benign placeholder."""
    lowered = value.lower()
    if any(marker in lowered for marker in _PLACEHOLDER_MARKERS):
        return True
    if lowered.startswith("<") and lowered.endswith(">"):
        return True
    return len(set(lowered)) <= 2


class SecurityAnalyzer:
    category = "security"

    def analyze(self, context: ProjectContext) -> list[Finding]:
        findings: list[Finding] = []
        for path in context.files:
            if path.name in _ENV_TEMPLATE_NAMES:
                continue
            try:
                if path.stat().st_size > 1_000_000:
                    continue
                lines = path.read_text(errors="ignore").splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                private_key = PRIVATE_KEY.search(line)
                known_token = KNOWN_TOKEN.search(line)
                url_cred = EMBEDDED_URL.search(line)
                if url_cred and _is_placeholder(url_cred.group(1)):
                    url_cred = None
                assignment = ASSIGNMENT.search(line)
                if assignment and _is_placeholder(assignment.group(3)):
                    assignment = None

                if not (private_key or known_token or url_cred or assignment):
                    continue

                if private_key:
                    severity = Severity.CRITICAL
                    code = "SEC002"
                    message = "Private key material detected (value redacted)"
                    recommendation = _DEFAULT_RECOMMENDATION
                    confidence = "high"
                elif known_token:
                    severity = Severity.CRITICAL
                    code = "SEC003"
                    message = "Known credential pattern detected (value redacted)"
                    recommendation = _DEFAULT_RECOMMENDATION
                    confidence = "high"
                elif url_cred:
                    severity = Severity.WARNING
                    code = "SEC004"
                    message = "Embedded credential in URL detected (value redacted)"
                    recommendation = (
                        "Remove credentials from the URL and inject them from "
                        "environment variables."
                    )
                    confidence = "high"
                else:
                    severity = Severity.WARNING
                    code = "SEC001"
                    message = "Possible hard-coded credential (value redacted)"
                    recommendation = _DEFAULT_RECOMMENDATION
                    confidence = "low"

                findings.append(
                    Finding(
                        self.category,
                        severity,
                        code,
                        message,
                        recommendation,
                        context.relative(path),
                        number,
                        confidence=confidence,
                    )
                )
        return findings
