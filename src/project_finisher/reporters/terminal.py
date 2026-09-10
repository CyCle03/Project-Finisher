"""Human-readable terminal output."""

from project_finisher.core import CATEGORY_WEIGHTS, ScanResult, Severity

SYMBOLS = {Severity.INFO: "i", Severity.WARNING: "!", Severity.ERROR: "x", Severity.CRITICAL: "!!"}


def render(result: ScanResult) -> str:
    lines = ["Project Finisher", "", f"Project: {result.project_type}", f"Path: {result.root}"]
    for category in CATEGORY_WEIGHTS:
        lines.extend(["", category.title()])
        matches = [item for item in result.findings if item.category == category]
        if not matches:
            lines.append("✓ No issues detected")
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
    lines.extend(
        [
            f"{'Total':16} {result.score:>2}/100",
            "",
            f"{len(result.findings)} issues detected",
            f"{sum(item.fixable for item in result.findings)} automatic fixes available",
        ]
    )
    return "\n".join(lines)
