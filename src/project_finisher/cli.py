"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from project_finisher.core import CATEGORY_WEIGHTS, Finding, ScanResult, Severity, scan
from project_finisher.fixes import apply_changes, plan_safe_fixes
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
    scan_parser.add_argument(
        "--compact", action="store_true", help="omit empty categories from terminal output"
    )
    scan_parser.add_argument("--category", choices=tuple(CATEGORY_WEIGHTS))
    scan_parser.add_argument(
        "--severity",
        choices=("info", "warning", "error", "critical"),
        help="minimum severity",
    )
    scan_parser.add_argument(
        "--fail-on",
        choices=("info", "warning", "error", "critical", "none"),
        help="minimum severity that causes a non-zero exit code",
    )
    scan_parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="glob pattern of paths or filenames to exclude",
    )
    fix_parser = subparsers.add_parser("fix", help="preview or apply safe fixes")
    fix_parser.add_argument("path", nargs="?", default=".")
    fix_parser.add_argument(
        "--apply", action="store_true", help="write the previewed changes to disk"
    )
    return parser


def _filtered(
    result: ScanResult, category: str | None, severity: str | None
) -> tuple[Finding, ...]:
    threshold = Severity.parse(severity) if severity else Severity.INFO
    findings = tuple(
        item
        for item in result.findings
        if item.severity >= threshold and (category is None or item.category == category)
    )
    return findings


def _exit_code(findings: tuple[Finding, ...], fail_on: str | None) -> int:
    if fail_on == "none":
        return 0
    if fail_on is None:
        return 1 if findings else 0
    threshold = Severity.parse(fail_on)
    return 1 if any(item.severity >= threshold for item in findings) else 0


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "fix":
        try:
            root = Path(args.path).expanduser().resolve()
            if not root.is_dir():
                raise ValueError(f"Not a directory: {args.path}")
            changes = plan_safe_fixes(root)
            if not changes:
                print("No safe fixes available.")
                return 0
            for change in changes:
                print(change.diff(root), end="")
            if args.apply:
                apply_changes(changes)
                print(f"Applied {len(changes)} file change(s).")
                return 0
            print("Dry run only. Re-run with --apply to write these changes.")
            return 1
        except (OSError, ValueError) as exc:
            print(f"project-finisher: {exc}", file=sys.stderr)
            return 2
    try:
        result = scan(Path(args.path), exclude=args.exclude)
        findings = _filtered(result, args.category, args.severity)
    except (OSError, ValueError) as exc:
        print(f"project-finisher: {exc}", file=sys.stderr)
        return 2
    print(
        json_reporter.render(
            result,
            findings,
            category=args.category,
            minimum_severity=args.severity,
        )
        if args.as_json
        else terminal.render(
            result,
            findings,
            (args.category,) if args.category else None,
            compact=args.compact,
        )
    )
    return _exit_code(findings, args.fail_on)


if __name__ == "__main__":
    raise SystemExit(main())
