import json
from pathlib import Path

import pytest

from project_finisher.cli import main


def test_json_output_is_machine_readable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["scan", str(tmp_path), "--json", "--category", "security"])
    output = capsys.readouterr().out
    data = json.loads(output)
    assert code == 0
    assert data["schema_version"] == "1.0"
    assert data["findings"] == []


def test_invalid_path_returns_two(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["scan", str(tmp_path / "missing")])
    assert code == 2
    assert "Not a directory" in capsys.readouterr().err


def test_fix_is_dry_run_by_default_and_apply_is_explicit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "app.py").write_text("")
    assert main(["fix", str(tmp_path)]) == 1
    preview = capsys.readouterr().out
    assert "Dry run only" in preview
    assert not (tmp_path / ".gitignore").exists()

    assert main(["fix", str(tmp_path), "--apply"]) == 0
    assert "Applied 1 file change" in capsys.readouterr().out
    content = (tmp_path / ".gitignore").read_text()
    assert ".env\n" in content
    assert ".venv/\n" in content
    assert main(["fix", str(tmp_path)]) == 0
    assert "No safe fixes" in capsys.readouterr().out
