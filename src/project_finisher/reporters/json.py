"""Stable JSON output."""

import json

from project_finisher.core import Finding, ScanResult


def render(
    result: ScanResult,
    findings: tuple[Finding, ...] | None = None,
    *,
    category: str | None = None,
    minimum_severity: str | None = None,
) -> str:
    return json.dumps(
        result.to_dict(findings, category=category, minimum_severity=minimum_severity),
        indent=2,
        ensure_ascii=False,
    )
