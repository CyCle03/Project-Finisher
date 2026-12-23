"""Core models and scanner orchestration."""

from __future__ import annotations

import fnmatch
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from enum import IntEnum
from pathlib import Path
from typing import Protocol

from project_finisher.context import ProjectContext

try:
    import tomllib
except ImportError:  # pragma: no cover - exercised by the Python 3.10 CI job
    import tomli as tomllib  # type: ignore[import-not-found,no-redef]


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
    confidence: str = "medium"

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
        counts: dict[str, int] = {
            severity.name.lower(): 0 for severity in reversed(Severity)
        }
        for item in displayed:
            key = item.severity.name.lower()
            counts[key] = counts.get(key, 0) + 1
        return {
            "schema_version": "1.0",
            "tool_version": "0.2.0",
            "project": {"path": str(self.root), "type": self.project_type},
            "summary": {
                "score": self.score,
                "finding_count": len(self.findings),
                "displayed_finding_count": len(displayed),
                "severity_counts": counts,
            },
            "filter": {
                "category": category,
                "minimum_severity": minimum_severity,
            },
            "scores": self.scores,
            "findings": [finding.to_dict() for finding in displayed],
        }


def _load_config(
    root: Path,
) -> tuple[set[str], tuple[str, ...], tuple[str, ...], Finding | None]:
    config = root / ".project-finisher.toml"
    if not config.exists():
        return set(), (), (), None
    try:
        data = tomllib.loads(config.read_text())
        suppress = data.get("suppress", {})
        if not isinstance(suppress, dict):
            raise TypeError("[suppress] must be a table")
        codes = {str(value) for value in suppress.get("codes", [])}
        paths = tuple(str(value) for value in suppress.get("paths", []))
        scan_section = data.get("scan", {})
        if not isinstance(scan_section, dict):
            raise TypeError("[scan] must be a table")
        raw_exclude = scan_section.get("exclude", [])
        if not isinstance(raw_exclude, list) or not all(
            isinstance(item, str) for item in raw_exclude
        ):
            raise TypeError("[scan] exclude must be a list of strings")
        exclude = tuple(raw_exclude)
        return codes, paths, exclude, None
    except (OSError, tomllib.TOMLDecodeError, TypeError) as exc:
        return (
            set(),
            (),
            (),
            Finding(
                "structure",
                Severity.ERROR,
                "STR006",
                "Project Finisher configuration cannot be parsed",
                f"Fix `.project-finisher.toml` and scan again ({exc}).",
                ".project-finisher.toml",
                confidence="high",
            ),
        )


def _score(findings: list[Finding]) -> dict[str, int]:
    scores = dict(CATEGORY_WEIGHTS)
    for finding in findings:
        if finding.category in scores:
            scores[finding.category] = max(
                0, scores[finding.category] - SEVERITY_PENALTIES[finding.severity]
            )
    return scores


def scan(root: Path, exclude: Sequence[str] = ()) -> ScanResult:
    from project_finisher.analyzers import ANALYZERS

    resolved = root.expanduser().resolve()
    if not resolved.is_dir():
        raise ValueError(f"Not a directory: {root}")
    suppressed_codes, suppressed_paths, exclude_patterns, config_error = _load_config(resolved)
    context = ProjectContext.build(resolved, exclude=exclude_patterns + tuple(exclude))
    findings: list[Finding] = []
    for analyzer in ANALYZERS:
        supported = getattr(analyzer, "supported_languages", None)
        if supported is None or context.languages & supported:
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
    if config_error:
        findings.append(config_error)
    findings = [
        finding
        for finding in findings
        if finding.code not in suppressed_codes
        and not (
            finding.file
            and any(fnmatch.fnmatch(finding.file, pattern) for pattern in suppressed_paths)
        )
    ]
    findings.sort(key=lambda item: (-int(item.severity), item.category, item.code, item.file or ""))
    labels = {"python": "Python", "javascript": "JavaScript/TypeScript"}
    project_type = " + ".join(labels[item] for item in sorted(context.languages)) or "Unknown"
    return ScanResult(
        root=resolved,
        project_type=project_type,
        findings=tuple(findings),
        scores=_score(findings),
    )
