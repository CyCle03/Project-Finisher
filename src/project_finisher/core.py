"""Core models and scanner orchestration."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import IntEnum
from pathlib import Path
from typing import Protocol

from project_finisher.context import ProjectContext


class Severity(IntEnum):
    INFO = 1
    WARNING = 2
    ERROR = 3
    CRITICAL = 4

    @classmethod
    def parse(cls, value: str) -> Severity:
        return cls[value.upper()]


@dataclass(frozen=True, slots=True)
class Finding:
    category: str
    severity: Severity
    code: str
    message: str
    recommendation: str
    file: str | None = None
    line: int | None = None
    fixable: bool = False

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["severity"] = self.severity.name.lower()
        return data


class Analyzer(Protocol):
    category: str

    def analyze(self, context: ProjectContext) -> list[Finding]: ...


CATEGORY_WEIGHTS = {
    "environment": 20,
    "dependencies": 20,
    "structure": 20,
    "tests": 15,
    "git": 15,
    "security": 10,
}

SEVERITY_PENALTIES = {
    Severity.INFO: 0,
    Severity.WARNING: 3,
    Severity.ERROR: 7,
    Severity.CRITICAL: 12,
}


@dataclass(frozen=True, slots=True)
class ScanResult:
    root: Path
    project_type: str
    findings: tuple[Finding, ...]
    scores: dict[str, int]

    @property
    def score(self) -> int:
        return sum(self.scores.values())

    def to_dict(
        self,
        displayed_findings: tuple[Finding, ...] | None = None,
        *,
        category: str | None = None,
        minimum_severity: str | None = None,
    ) -> dict[str, object]:
        displayed = self.findings if displayed_findings is None else displayed_findings
        return {
            "schema_version": "1.0",
            "tool_version": "0.1.0",
            "project": {"path": str(self.root), "type": self.project_type},
            "summary": {
                "score": self.score,
                "finding_count": len(self.findings),
                "displayed_finding_count": len(displayed),
            },
            "filter": {
                "category": category,
                "minimum_severity": minimum_severity,
            },
            "scores": self.scores,
            "findings": [finding.to_dict() for finding in displayed],
        }


def _score(findings: list[Finding]) -> dict[str, int]:
    scores = dict(CATEGORY_WEIGHTS)
    for finding in findings:
        if finding.category in scores:
            scores[finding.category] = max(
                0, scores[finding.category] - SEVERITY_PENALTIES[finding.severity]
            )
    return scores


def scan(root: Path) -> ScanResult:
    from project_finisher.analyzers import ANALYZERS

    resolved = root.expanduser().resolve()
    if not resolved.is_dir():
        raise ValueError(f"Not a directory: {root}")
    context = ProjectContext.build(resolved)
    findings: list[Finding] = []
    for analyzer in ANALYZERS:
        findings.extend(analyzer.analyze(context))
    for error in context.walk_errors:
        findings.append(
            Finding(
                category="structure",
                severity=Severity.WARNING,
                code="STR005",
                message="A project path could not be inspected",
                recommendation=f"Check permissions and scan again: {error}",
            )
        )
    findings.sort(key=lambda item: (-int(item.severity), item.category, item.code, item.file or ""))
    is_python = bool(context.with_suffix(".py")) or context.named("pyproject.toml") is not None
    return ScanResult(
        root=resolved,
        project_type="Python" if is_python else "Unknown",
        findings=tuple(findings),
        scores=_score(findings),
    )
