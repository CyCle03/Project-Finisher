"""Human-readable terminal output."""

from project_finisher.core import CATEGORY_WEIGHTS, Finding, ScanResult, Severity

SYMBOLS = {Severity.INFO: "i", Severity.WARNING: "!", Severity.ERROR: "x", Severity.CRITICAL: "!!"}


def render(
    result: ScanResult,
    findings: tuple[Finding, ...] | None = None,
    categories: tuple[str, ...] | None = None,
    compact: bool = False,
) -> str:
    displayed = result.findings if findings is None else findings
    lines = ["Project Finisher", "", f"Project: {result.project_type}", f"Path: {result.root}"]
    for category in categories or tuple(CATEGORY_WEIGHTS):
        matches = [item for item in displayed if item.category == category]
        if compact and not matches:
            continue
        lines.extend(["", category.title()])
        if not matches:
            lines.append("✓ No displayed issues")
        for finding in matches:
            location = (
                f" ({finding.file}:{finding.line})"
                if finding.file and finding.line
                else f" ({finding.file})"
                if finding.file
                else ""
            )
            lines.append(
                f"{SYMBOLS[finding.severity]} [{finding.code}] {finding.message}{location}"
            )
            lines.append(f"  Fix: {finding.recommendation}")
    lines.extend(["", "Score"])
    for category, maximum in CATEGORY_WEIGHTS.items():
        lines.append(f"{category.title():16} {result.scores[category]:>2}/{maximum}")
    severity_counts = ", ".join(
        f"{sum(item.severity == severity for item in displayed)} {severity.name.lower()}"
        for severity in (Severity.CRITICAL, Severity.ERROR, Severity.WARNING, Severity.INFO)
    )
    lines.extend(
        [
            f"{'Total':16} {result.score:>2}/100",
            "",
            f"{len(result.findings)} total issues detected",
            f"{len(displayed)} issues displayed",
            f"{sum(item.fixable for item in displayed)} displayed fixes available",
            f"Severity: {severity_counts}",
        ]
    )
    return "\n".join(lines)
