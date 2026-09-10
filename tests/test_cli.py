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
