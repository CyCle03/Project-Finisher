import os
import shutil
import stat
from pathlib import Path

import pytest

from project_finisher.fixes import FileChange, apply_changes, plan_safe_fixes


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


def test_plan_safe_fixes_rejects_gitignore_directory(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").mkdir()

    with pytest.raises(ValueError, match=r"Refusing to modify unsafe path"):
        plan_safe_fixes(tmp_path)


def test_apply_changes_rejects_directory_target(tmp_path: Path) -> None:
    target = tmp_path / ".gitignore"
    target.mkdir()

    with pytest.raises(ValueError, match=r"Refusing to modify unsafe path"):
        apply_changes((FileChange(target, "", ".env\n"),))


def test_apply_changes_rejects_symlink_target(tmp_path: Path) -> None:
    target = tmp_path / "real.gitignore"
    target.write_text("*.log\n", encoding="utf-8")
    link = tmp_path / ".gitignore"
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        pytest.skip("symbolic links are unavailable")

    with pytest.raises(ValueError, match="Refusing to modify unsafe path"):
        apply_changes((FileChange(link, "*.log\n", "*.log\n.env\n"),))

    assert target.read_text(encoding="utf-8") == "*.log\n"


def test_apply_changes_preserves_mode_and_writes_atomically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / ".gitignore"
    target.write_text("*.log\n", encoding="utf-8")
    if os.name != "nt":
        target.chmod(0o640)
    expected_mode = stat.S_IMODE(target.stat().st_mode)

    copymode_calls: list[tuple[Path, str]] = []
    real_copymode = shutil.copymode

    def tracked_copymode(src: os.PathLike[str] | str, dst: os.PathLike[str] | str) -> None:
        copymode_calls.append((Path(src), str(dst)))
        real_copymode(src, dst)

    monkeypatch.setattr("project_finisher.fixes.shutil.copymode", tracked_copymode)

    apply_changes((FileChange(target, "*.log\n", "*.log\n.env\n"),))

    assert target.read_text(encoding="utf-8") == "*.log\n.env\n"
    assert stat.S_IMODE(target.stat().st_mode) == expected_mode
    assert len(copymode_calls) == 1
    assert copymode_calls[0][0] == target
    assert [p.name for p in tmp_path.iterdir()] == [".gitignore"]
