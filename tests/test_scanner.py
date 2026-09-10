import os
import subprocess
from pathlib import Path

import pytest

from project_finisher.cli import _filtered
from project_finisher.core import Severity, scan


def write(root: Path, name: str, content: str = "") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def healthy_project(root: Path) -> None:
    write(root, "pyproject.toml", '[project]\nname="sample"\nversion="0.1.0"\n')
    write(root, "README.md", "# Sample\n\n## Installation\n")
    write(root, "LICENSE", "MIT")
    write(root, ".gitignore", ".env\n*.pem\n*.key\n__pycache__/\n.venv/\n")
    write(root, "src/sample/__init__.py")
    write(root, "tests/test_sample.py", "def test_ok():\n    assert True\n")
    (root / ".git").mkdir()
    (root / ".venv").mkdir()


def test_healthy_python_project_has_full_score(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    result = scan(tmp_path)
    assert result.project_type == "Python"
    assert result.score == 100
    assert result.findings == ()


def test_missing_dependency_is_warning(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "src/sample/client.py", "import requests\n")
    findings = scan(tmp_path).findings
    assert any(f.code == "DEP002" and f.severity is Severity.WARNING for f in findings)


def test_no_tests_is_reported(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    (tmp_path / "tests/test_sample.py").unlink()
    assert any(f.code == "TST001" for f in scan(tmp_path).findings)


def test_incomplete_gitignore_is_reported(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, ".gitignore", "__pycache__/\n")
    assert any(f.code == "GIT002" and ".env" in f.message for f in scan(tmp_path).findings)


def test_secret_value_never_appears_in_finding(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    secret = "super-" + "secret-value-123"
    write(tmp_path, "settings.py", f'{"API"}_KEY = "{secret}"\n')
    result = scan(tmp_path)
    security = [f for f in result.findings if f.code == "SEC001"]
    assert security
    assert secret not in str(result.to_dict())
    assert security[0].file == "settings.py"
    assert security[0].line == 1


def test_empty_directory_and_non_python_directory(tmp_path: Path) -> None:
    empty = scan(tmp_path)
    assert empty.project_type == "Unknown"
    assert any(f.code == "ENV001" for f in empty.findings)
    write(tmp_path, "index.js", "console.log('hello')\n")
    assert scan(tmp_path).project_type == "Unknown"


def test_symlink_target_outside_project_is_not_scanned(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    outside = tmp_path.parent / f"{tmp_path.name}-outside.py"
    outside.write_text(f'{"API"}_KEY = "outside-secret-value"\n')
    try:
        os.symlink(outside, tmp_path / "linked.py")
    except OSError:
        pytest.skip("symbolic links are unavailable")
    assert not any(f.code.startswith("SEC") for f in scan(tmp_path).findings)


def test_multiple_imports_and_distribution_aliases(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(
        tmp_path,
        "pyproject.toml",
        '[project]\nname="sample"\nversion="0.1.0"\ndependencies=["PyYAML"]\n',
    )
    write(tmp_path, "app.py", "import yaml, requests\n")
    missing = [f.message for f in scan(tmp_path).findings if f.code == "DEP002"]
    assert not any("yaml" in message for message in missing)
    assert any("requests" in message for message in missing)


@pytest.mark.parametrize(
    ("manifest", "content"),
    [
        ("Pipfile", '[packages]\nrequests="*"\n'),
        ("poetry.lock", '[[package]]\nname="requests"\nversion="2.0"\n'),
        ("uv.lock", '[[package]]\nname="requests"\nversion="2.0"\n'),
    ],
)
def test_supported_manifests_are_parsed(tmp_path: Path, manifest: str, content: str) -> None:
    healthy_project(tmp_path)
    (tmp_path / "pyproject.toml").unlink()
    write(tmp_path, manifest, content)
    write(tmp_path, "app.py", "import requests\n")
    assert not any(f.code == "DEP002" for f in scan(tmp_path).findings)


def test_invalid_toml_and_python_syntax_are_reported(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "pyproject.toml", "[project\n")
    write(tmp_path, "broken.py", "if:\n")
    codes = {finding.code for finding in scan(tmp_path).findings}
    assert {"DEP003", "DEP005"} <= codes


def test_filter_keeps_overall_score_and_reports_displayed_count(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "app.py", "import requests\n")
    result = scan(tmp_path)
    displayed = _filtered(result, "security", None)
    data = result.to_dict(displayed)
    assert data["summary"]["finding_count"] == 1  # type: ignore[index]
    assert data["summary"]["displayed_finding_count"] == 0  # type: ignore[index]
    assert data["summary"]["score"] == 97  # type: ignore[index]


def test_git_file_and_tracked_sensitive_file(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    (tmp_path / ".git").rmdir()
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    write(tmp_path, ".env", "EXAMPLE=true\n")
    subprocess.run(["git", "add", "-f", ".env"], cwd=tmp_path, check=True)
    assert any(f.code == "GIT003" for f in scan(tmp_path).findings)

    worktree = tmp_path / "worktree"
    worktree.mkdir()
    healthy_project(worktree)
    (worktree / ".git").rmdir()
    write(worktree, ".git", "gitdir: ../repository/.git/worktrees/example\n")
    # A .git file is a valid repository marker used by worktrees and submodules.
    assert not any(f.code == "GIT001" for f in scan(worktree).findings)
