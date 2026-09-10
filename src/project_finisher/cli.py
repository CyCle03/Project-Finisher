"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from project_finisher.core import CATEGORY_WEIGHTS, ScanResult, Severity, scan
from project_finisher.reporters import json as json_reporter
from project_finisher.reporters import terminal


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project-finisher", description="Assess Python project readiness"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    scan_parser = subparsers.add_parser("scan", help="scan a project directory")
    scan_parser.add_argument("path", nargs="?", default=".")
    scan_parser.add_argument("--json", action="store_true", dest="as_json")
    scan_parser.add_argument("--category", choices=tuple(CATEGORY_WEIGHTS))
    scan_parser.add_argument(
        "--severity",
        choices=("info", "warning", "error", "critical"),
        help="minimum severity",
    )
    return parser


def _filtered(result: ScanResult, category: str | None, severity: str | None) -> ScanResult:
    threshold = Severity.parse(severity) if severity else Severity.INFO
    findings = tuple(
        item
        for item in result.findings
        if item.severity >= threshold and (category is None or item.category == category)
    )
    return ScanResult(result.root, result.project_type, findings, result.scores)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = _filtered(scan(Path(args.path)), args.category, args.severity)
    except (OSError, ValueError) as exc:
        print(f"project-finisher: {exc}", file=sys.stderr)
        return 2
    print(json_reporter.render(result) if args.as_json else terminal.render(result))
    return 1 if result.findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
