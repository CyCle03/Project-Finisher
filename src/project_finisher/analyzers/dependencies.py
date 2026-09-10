"""Dependency declaration and import checks."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

try:
    import tomllib
except ImportError:  # pragma: no cover - exercised by the Python 3.10 CI job
    import tomli as tomllib  # type: ignore[import-not-found,no-redef]

import sys

from project_finisher.core import Finding, Severity

FILES = ("requirements.txt", "pyproject.toml", "poetry.lock", "uv.lock", "Pipfile")


def _normalized(name: str) -> str:
    return name.lower().replace("_", "-")


def _project_dependencies(data: dict[str, Any]) -> list[str]:
    project = data.get("project", {})
    values = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        values.extend(group)
    return [value for value in values if isinstance(value, str)]


def _declared(root: Path) -> set[str]:
    names: set[str] = set()
    requirements = root / "requirements.txt"
    if requirements.exists():
        for line in requirements.read_text(errors="ignore").splitlines():
            value = line.split("#", 1)[0].strip()
            if value and not value.startswith(("-", "http", "git+")):
                names.add(
                    _normalized(
                        value.split(";", 1)[0]
                        .split("[", 1)[0]
                        .split("=", 1)[0]
                        .split(">", 1)[0]
                        .split("<", 1)[0]
                        .strip()
                    )
                )
    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        try:
            data = tomllib.loads(pyproject.read_text())
            for value in _project_dependencies(data):
                names.add(
                    _normalized(
                        value.split(";", 1)[0]
                        .split("[", 1)[0]
                        .split("=", 1)[0]
                        .split(">", 1)[0]
                        .split("<", 1)[0]
                        .strip()
                    )
                )
        except (tomllib.TOMLDecodeError, OSError):
            pass
    return names


class DependencyAnalyzer:
    category = "dependencies"

    def analyze(self, root: Path) -> list[Finding]:
        manifests = [name for name in FILES if (root / name).exists()]
        if not manifests:
            return [
                Finding(
                    self.category,
                    Severity.ERROR,
                    "DEP001",
                    "No supported dependency file found",
                    "Add `pyproject.toml` or another supported dependency manifest.",
                )
            ]
        declared = _declared(root)
        imports: dict[str, tuple[str, int]] = {}
        local = {
            path.name
            for base in (root, root / "src")
            if base.exists()
            for path in base.iterdir()
            if path.is_dir()
        }
        for path in root.rglob("*.py"):
            if any(
                part.startswith(".") or part in {"venv", "__pycache__"}
                for part in path.relative_to(root).parts
            ):
                continue
            try:
                tree = ast.parse(path.read_text(errors="ignore"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported_name = node.names[0].name
                elif isinstance(node, ast.ImportFrom):
                    if node.module is None:
                        continue
                    imported_name = node.module
                else:
                    continue
                imports.setdefault(
                    imported_name.split(".")[0],
                    (str(path.relative_to(root)), node.lineno),
                )
        stdlib: set[str] = getattr(sys, "stdlib_module_names", set())
        missing = sorted(
            name
            for name in imports
            if name not in stdlib and name not in local and _normalized(name) not in declared
        )
        return [
            Finding(
                self.category,
                Severity.WARNING,
                "DEP002",
                f"Imported package `{name}` is not declared",
                "Add the distribution that provides this import to the "
                "dependency manifest after verification.",
                imports[name][0],
                imports[name][1],
            )
            for name in missing
        ]
