from pathlib import Path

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
