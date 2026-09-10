"""Stable JSON output."""

import json

from project_finisher.core import ScanResult


def render(result: ScanResult) -> str:
    return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
