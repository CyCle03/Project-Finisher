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
    assert not any(f.code.startswith(("ENV", "DEP", "TST")) for f in empty.findings)
    write(tmp_path, "index.js", "console.log('hello')\n")
    assert scan(tmp_path).project_type == "JavaScript/TypeScript"


def test_javascript_dependencies_tests_and_language_specific_ignore(tmp_path: Path) -> None:
    write(
        tmp_path,
        "package.json",
        '{"dependencies":{"express":"^5"},"devDependencies":{"vitest":"^3"}}',
    )
    write(tmp_path, "package-lock.json", "{}")
    write(
        tmp_path, "src/app.ts", 'import express from "express";\nimport leftPad from "left-pad";\n'
    )
    write(tmp_path, "src/app.test.ts", "export {};\n")
    write(tmp_path, "README.md", "# App\n\n## Installation\n")
    write(tmp_path, "LICENSE", "MIT")
    write(tmp_path, ".gitignore", ".env\n*.pem\n*.key\nnode_modules/\n")
    (tmp_path / ".git").mkdir()
    result = scan(tmp_path)
    assert result.project_type == "JavaScript/TypeScript"
    assert any(f.code == "DEP008" and "left-pad" in f.message for f in result.findings)
    assert not any(f.code in {"DEP001", "ENV002", "TST001"} for f in result.findings)
    assert not any(".venv" in f.message or "__pycache__" in f.message for f in result.findings)


def test_monorepo_discovers_nested_python_and_javascript_manifests(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    (tmp_path / "pyproject.toml").unlink()
    write(tmp_path, "backend/requirements.txt", "requests>=2\n")
    write(tmp_path, "backend/app.py", "import requests\n")
    write(tmp_path, "web/package.json", '{"dependencies":{"react":"^19"}}')
    write(tmp_path, "web/package-lock.json", "{}")
    write(tmp_path, "web/app.tsx", 'import React from "react";\n')
    result = scan(tmp_path)
    assert result.project_type == "JavaScript/TypeScript + Python"
    assert not any(f.code in {"DEP001", "DEP002", "DEP008"} for f in result.findings)


def test_env_template_is_allowed_and_security_ignores_variable_flow(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, ".env.example", "API_KEY=replace-me\n")
    write(
        tmp_path,
        "app.ts",
        "const password = process.env.DB_PASSWORD;\nfunction f(token: string) {}\n",
    )
    assert not any(f.code in {"GIT003", "SEC001"} for f in scan(tmp_path).findings)


def test_suppression_by_code_and_path_and_confidence_output(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "one.py", "import requests\n")
    write(tmp_path, "generated/two.py", "import flask\n")
    write(
        tmp_path,
        ".project-finisher.toml",
        '[suppress]\ncodes=["ENV002"]\npaths=["generated/**"]\n',
    )
    result = scan(tmp_path)
    dependency_findings = [f for f in result.findings if f.code == "DEP002"]
    assert len(dependency_findings) == 1
    assert dependency_findings[0].file == "one.py"
    assert dependency_findings[0].to_dict()["confidence"] == "medium"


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


def test_scan_exclude_skips_matching_paths_and_files(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "one.py", "import requests\n")
    write(tmp_path, "generated/two.py", 'import flask\nAPI_KEY = "super-secret-value-123"\n')
    write(tmp_path, "src/sample/auto.gen.py", 'import boto3\nTOKEN = "another-secret-value-456"\n')
    write(
        tmp_path,
        ".project-finisher.toml",
        '[scan]\nexclude = ["generated/**", "*.gen.py"]\n',
    )
    findings = scan(tmp_path).findings
    assert not any(f.code == "SEC001" for f in findings)
    dep_findings = [f for f in findings if f.code == "DEP002"]
    assert len(dep_findings) == 1
    assert dep_findings[0].file == "one.py"


def test_scan_exclude_argument_merges_with_config_excludes(tmp_path: Path) -> None:
    healthy_project(tmp_path)
    write(tmp_path, "one.py", "import requests\n")
    write(tmp_path, "generated/two.py", 'import flask\nAPI_KEY = "super-secret-value-123"\n')
    write(tmp_path, "ignored/three.py", 'import boto3\nTOKEN = "another-secret-value-456"\n')
    write(
        tmp_path,
        ".project-finisher.toml",
        '[scan]\nexclude = ["generated/**"]\n',
    )
    findings = scan(tmp_path, exclude=("ignored/**",)).findings
    assert not any(f.code == "SEC001" for f in findings)
    dep_findings = [f for f in findings if f.code == "DEP002"]
    assert len(dep_findings) == 1
    assert dep_findings[0].file == "one.py"


@pytest.mark.parametrize("exclude_value", ['"invalid"', "[123]"])
def test_invalid_scan_exclude_reports_str006(tmp_path: Path, exclude_value: str) -> None:
    healthy_project(tmp_path)
    write(tmp_path, ".project-finisher.toml", f"[scan]\nexclude = {exclude_value}\n")
    findings = [f for f in scan(tmp_path).findings if f.code == "STR006"]
    assert len(findings) == 1
    assert findings[0].severity is Severity.ERROR
    assert findings[0].file == ".project-finisher.toml"


def test_walk_permission_error_reports_str005(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    healthy_project(tmp_path)
    real_walk = os.walk

    def fake_walk(top, *, topdown=True, followlinks=False, onerror=None):  # type: ignore[no-untyped-def]
        if onerror is not None:
            onerror(PermissionError(13, "Permission denied", str(tmp_path / "restricted")))
        yield from real_walk(top, topdown=topdown, followlinks=followlinks, onerror=onerror)

    monkeypatch.setattr("project_finisher.context.os.walk", fake_walk)
    findings = [f for f in scan(tmp_path).findings if f.code == "STR005"]
    assert len(findings) == 1
    assert findings[0].severity is Severity.WARNING
    assert "restricted" in findings[0].recommendation


def test_js_subpath_imports_and_node_builtins_do_not_trigger_dep008(tmp_path: Path) -> None:
    write(tmp_path, "package.json", '{"dependencies":{"express":"^5"}}')
    write(tmp_path, "package-lock.json", "{}")
    write(
        tmp_path,
        "src/index.ts",
        "\n".join(
            [
                'import express from "express";',
                'import helper from "#internal/helper";',
                'import { performance } from "perf_hooks";',
                'import { Worker } from "worker_threads";',
                'import { setTimeout } from "timers/promises";',
            ]
        )
        + "\n",
    )
    dep008 = [f for f in scan(tmp_path).findings if f.code == "DEP008"]
    assert dep008 == []


def test_js_undeclared_external_package_still_reports_dep008(tmp_path: Path) -> None:
    write(tmp_path, "package.json", '{"dependencies":{"express":"^5"}}')
    write(tmp_path, "package-lock.json", "{}")
    write(
        tmp_path,
        "src/index.ts",
        'import express from "express";\nimport _ from "lodash";\n',
    )
    dep008 = [f for f in scan(tmp_path).findings if f.code == "DEP008"]
    assert len(dep008) == 1
    assert "lodash" in dep008[0].message


def test_env_templates_and_placeholder_values_do_not_trigger_sec001(tmp_path: Path) -> None:
    write(tmp_path, ".env.example", 'api_key = "real_secret_value_123"\n')
    write(
        tmp_path,
        "src/config.py",
        "\n".join(
            [
                'api_key = "your-api-key-here"',
                'password = "changeme123"',
                'secret = "xxxxxxxx"',
            ]
        )
        + "\n",
    )
    sec001 = [f for f in scan(tmp_path).findings if f.code == "SEC001"]
    assert sec001 == []


def test_embedded_credential_url_triggers_sec004(tmp_path: Path) -> None:
    write(
        tmp_path,
        "src/db.py",
        'DATABASE_URL = "postgres://admin:s3cr3tPass!@db.example.com/app"\n',
    )
    sec004 = [f for f in scan(tmp_path).findings if f.code == "SEC004"]
    assert len(sec004) == 1
    assert sec004[0].severity is Severity.WARNING
    assert sec004[0].confidence == "high"


def test_real_hardcoded_assignment_still_triggers_sec001(tmp_path: Path) -> None:
    write(tmp_path, "src/config.py", 'api_key = "real_secret_value_123"\n')
    sec001 = [f for f in scan(tmp_path).findings if f.code == "SEC001"]
    assert len(sec001) == 1
    assert sec001[0].severity is Severity.WARNING
    assert sec001[0].confidence == "low"


def test_non_code_test_files_still_trigger_tst001(tmp_path: Path) -> None:
    write(tmp_path, "src/app.py", "def run() -> int:\n    return 1\n")
    write(tmp_path, "test_notes.md", "# Test notes\n")
    write(tmp_path, "test_data.json", '{"ok": true}\n')
    tst001 = [f for f in scan(tmp_path).findings if f.code == "TST001"]
    assert len(tst001) == 1
    assert tst001[0].severity is Severity.WARNING


def test_real_test_code_files_do_not_trigger_tst001(tmp_path: Path) -> None:
    write(tmp_path, "src/app.py", "def run() -> int:\n    return 1\n")
    write(tmp_path, "tests/test_app.py", "def test_run() -> None:\n    assert True\n")
    tst001 = [f for f in scan(tmp_path).findings if f.code == "TST001"]
    assert tst001 == []
