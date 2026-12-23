from pathlib import Path

import pytest

from project_finisher.fixes import apply_changes, plan_safe_fixes


def test_plan_and_apply_preserves_crlf_without_double_cr(tmp_path: Path) -> None:
    ignore = tmp_path / ".gitignore"
    ignore.write_bytes(b"*.log\r\n.env\r\n")

    changes = plan_safe_fixes(tmp_path)
    assert len(changes) == 1
    apply_changes(changes)

    raw = ignore.read_bytes()
    assert b"\r\r\n" not in raw
    assert b"\n" not in raw.replace(b"\r\n", b"")
    assert raw.startswith(b"*.log\r\n.env\r\n\r\n# Project Finisher\r\n")
    assert b"*.pem\r\n" in raw
    assert b"*.key\r\n" in raw


@pytest.mark.parametrize("header", ["# Project Finisher", "# Added by Project Finisher"])
def test_plan_and_apply_does_not_duplicate_existing_header(
    tmp_path: Path, header: str
) -> None:
    ignore = tmp_path / ".gitignore"
    ignore.write_text(f"*.log\n\n{header}\n.env\n", encoding="utf-8", newline="")

    changes = plan_safe_fixes(tmp_path)
    assert len(changes) == 1
    apply_changes(changes)

    content = ignore.read_text(encoding="utf-8")
    assert content.count(header) == 1
    assert content == f"*.log\n\n{header}\n.env\n*.pem\n*.key\n"


def test_plan_and_apply_handles_non_utf8_bytes_safely(tmp_path: Path) -> None:
    ignore = tmp_path / ".gitignore"
    ignore.write_bytes(b"*.log\n# \xff\n")

    changes = plan_safe_fixes(tmp_path)
    assert len(changes) == 1
    apply_changes(changes)

    raw = ignore.read_bytes()
    assert raw.startswith(b"*.log\n# \xef\xbf\xbd\n")
    assert b".env\n" in raw
    assert b"*.pem\n" in raw
    assert b"*.key\n" in raw
