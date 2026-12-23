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


def test_json_summary_includes_lowercase_severity_counts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "app.py").write_text("import requests\n")
    main(["scan", str(tmp_path), "--json"])
    data = json.loads(capsys.readouterr().out)
    counts = data["summary"]["severity_counts"]
    assert counts["critical"] == 0
    assert counts["error"] == 1
    assert counts["warning"] >= 1
    assert counts["info"] == 0


def test_json_severity_counts_reflect_displayed_findings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "app.py").write_text("import requests\n")
    main(["scan", str(tmp_path), "--json", "--category", "security"])
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["severity_counts"] == {
        "critical": 0,
        "error": 0,
        "warning": 0,
        "info": 0,
    }


def _write(root: Path, name: str, content: str = "") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _healthy_project(root: Path) -> None:
    _write(root, "pyproject.toml", '[project]\nname="sample"\nversion="0.1.0"\n')
    _write(root, "README.md", "# Sample\n\n## Installation\n")
    _write(root, "LICENSE", "MIT")
    _write(root, ".gitignore", ".env\n*.pem\n*.key\n__pycache__/\n.venv/\n")
    _write(root, "src/sample/__init__.py")
    _write(root, "tests/test_sample.py", "def test_ok():\n    assert True\n")
    (root / ".git").mkdir()
    (root / ".venv").mkdir()


def test_fail_on_severity_threshold(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _healthy_project(tmp_path)
    _write(tmp_path, "src/sample/client.py", "import requests\n")

    assert main(["scan", str(tmp_path), "--fail-on", "error"]) == 0
    capsys.readouterr()
    assert main(["scan", str(tmp_path)]) == 1
    capsys.readouterr()

    _write(tmp_path, ".project-finisher.toml", "[invalid")
    assert main(["scan", str(tmp_path), "--fail-on", "error"]) == 1


def test_fail_on_none_returns_zero_even_with_findings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _healthy_project(tmp_path)
    _write(tmp_path, ".project-finisher.toml", "[invalid")

    code = main(["scan", str(tmp_path), "--fail-on", "none", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert len(data["findings"]) >= 1
    assert main(["scan", str(tmp_path / "missing"), "--fail-on", "none"]) == 2


def test_fail_on_evaluates_filtered_findings_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _healthy_project(tmp_path)
    _write(tmp_path, "src/sample/client.py", "import requests\n")
    _write(tmp_path, ".project-finisher.toml", "[invalid")

    code_dep = main(
        ["scan", str(tmp_path), "--category", "dependencies", "--fail-on", "error", "--json"]
    )
    dep_data = json.loads(capsys.readouterr().out)
    assert code_dep == 0
    assert [item["code"] for item in dep_data["findings"]] == ["DEP002"]

    code_crit = main(
        ["scan", str(tmp_path), "--severity", "critical", "--fail-on", "error", "--json"]
    )
    crit_data = json.loads(capsys.readouterr().out)
    assert code_crit == 0
    assert crit_data["findings"] == []

    assert main(["scan", str(tmp_path), "--category", "structure", "--fail-on", "error"]) == 1
