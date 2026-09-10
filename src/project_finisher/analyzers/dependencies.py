"""Dependency declaration and import checks."""

from __future__ import annotations

import ast
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from packaging.requirements import InvalidRequirement, Requirement

try:
    import tomllib
except ImportError:  # pragma: no cover - exercised by the Python 3.10 CI job
    import tomli as tomllib  # type: ignore[import-not-found,no-redef]

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity

FILES = ("requirements.txt", "pyproject.toml", "poetry.lock", "uv.lock", "Pipfile")
IMPORT_DISTRIBUTION_ALIASES = {
    "bs4": {"beautifulsoup4"},
    "cv2": {"opencv-python", "opencv-python-headless", "opencv-contrib-python"},
    "paho": {"paho-mqtt"},
    "pil": {"pillow"},
    "sklearn": {"scikit-learn"},
    "yaml": {"pyyaml"},
}


def _normalized(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


def _requirement_name(value: str) -> str | None:
    try:
        return _normalized(Requirement(value).name)
    except InvalidRequirement:
        return None


def _string_values(value: object) -> Iterable[str]:
    if isinstance(value, list):
        return (item for item in value if isinstance(item, str))
    return ()


def _parse_toml(context: ProjectContext, path: Path) -> tuple[dict[str, Any], Finding | None]:
    name = context.relative(path)
    try:
        return tomllib.loads(path.read_text()), None
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return (
            {},
            Finding(
                "dependencies",
                Severity.ERROR,
                "DEP003",
                f"Cannot parse dependency file: {name}",
                f"Fix the TOML syntax and scan again ({exc}).",
                name,
            ),
        )


def _declared(context: ProjectContext) -> tuple[set[str], list[Finding]]:
    names: set[str] = set()
    findings: list[Finding] = []
    requirement_files = tuple(
        path
        for path in context.files
        if path.name.startswith("requirements") and path.suffix == ".txt"
    )
    for requirements in requirement_files:
        for number, line in enumerate(requirements.read_text(errors="ignore").splitlines(), 1):
            value = line.split("#", 1)[0].strip()
            if not value or value.startswith(("-", "http", "git+")):
                continue
            parsed = _requirement_name(value)
            if parsed:
                names.add(parsed)
            else:
                findings.append(
                    Finding(
                        "dependencies",
                        Severity.WARNING,
                        "DEP004",
                        "A requirement could not be interpreted",
                        "Rewrite it as a valid PEP 508 requirement.",
                        context.relative(requirements),
                        number,
                    )
                )

    for pyproject_path in context.all_named("pyproject.toml"):
        pyproject, error = _parse_toml(context, pyproject_path)
        if error:
            findings.append(error)
        project = pyproject.get("project", {})
        dependency_values = list(_string_values(project.get("dependencies", [])))
        for group in project.get("optional-dependencies", {}).values():
            dependency_values.extend(_string_values(group))
        poetry_dependencies = pyproject.get("tool", {}).get("poetry", {}).get("dependencies", {})
        if isinstance(poetry_dependencies, dict):
            names.update(_normalized(name) for name in poetry_dependencies if name != "python")
        names.update(filter(None, (_requirement_name(value) for value in dependency_values)))

    for pipfile_path in context.all_named("Pipfile"):
        pipfile, error = _parse_toml(context, pipfile_path)
        if error:
            findings.append(error)
        for section in ("packages", "dev-packages"):
            values = pipfile.get(section, {})
            if isinstance(values, dict):
                names.update(_normalized(name) for name in values)

    for lock_name in ("poetry.lock", "uv.lock"):
        for lock_path in context.all_named(lock_name):
            lock_data, error = _parse_toml(context, lock_path)
            if error:
                findings.append(error)
            packages = lock_data.get("package", [])
            if isinstance(packages, list):
                names.update(
                    _normalized(package["name"])
                    for package in packages
                    if isinstance(package, dict) and isinstance(package.get("name"), str)
                )
    return names, findings


class DependencyAnalyzer:
    category = "dependencies"
    supported_languages = frozenset({"python"})

    def analyze(self, context: ProjectContext) -> list[Finding]:
        manifests = [
            path
            for path in context.files
            if path.name in FILES or path.name.startswith("requirements") and path.suffix == ".txt"
        ]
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
        declared, findings = _declared(context)
        imports: dict[str, tuple[str, int]] = {}
        local = {
            path.name
            for base in (context.root, context.root / "src")
            if base.is_dir()
            for path in base.iterdir()
            if path.is_dir()
        }
        local.update(path.stem for path in context.with_suffix(".py"))
        for path in context.with_suffix(".py"):
            try:
                tree = ast.parse(path.read_text(errors="ignore"))
            except SyntaxError as exc:
                findings.append(
                    Finding(
                        self.category,
                        Severity.ERROR,
                        "DEP005",
                        "Python file contains invalid syntax",
                        "Fix the syntax error before dependency analysis.",
                        context.relative(path),
                        exc.lineno,
                    )
                )
                continue
            for node in ast.walk(tree):
                imported_names: list[str] = []
                if isinstance(node, ast.Import):
                    imported_names = [alias.name for alias in node.names]
                    line_number = node.lineno
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    imported_names = [node.module]
                    line_number = node.lineno
                else:
                    continue
                for imported_name in imported_names:
                    imports.setdefault(
                        imported_name.split(".")[0],
                        (context.relative(path), line_number),
                    )
        stdlib: set[str] = getattr(sys, "stdlib_module_names", set())
        missing = []
        for name in imports:
            distributions = IMPORT_DISTRIBUTION_ALIASES.get(_normalized(name), {_normalized(name)})
            if name not in stdlib and name not in local and not distributions & declared:
                missing.append(name)
        findings.extend(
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
            for name in sorted(missing)
        )
        return findings
