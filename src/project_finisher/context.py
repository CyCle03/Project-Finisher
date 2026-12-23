"""Safe, shared filesystem inventory for analyzers."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRECTORIES = {
    ".git",
    ".mypy_cache",
    ".next",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "coverage",
    "dist",
    "node_modules",
    "venv",
}


@dataclass(frozen=True, slots=True)
class ProjectContext:
    root: Path
    files: tuple[Path, ...]
    directories: frozenset[Path]
    walk_errors: tuple[str, ...]

    @property
    def languages(self) -> frozenset[str]:
        languages: set[str] = set()
        suffixes = {path.suffix.lower() for path in self.files}
        names = {path.name for path in self.files}
        if ".py" in suffixes or "pyproject.toml" in names or "requirements.txt" in names:
            languages.add("python")
        if suffixes & {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"} or "package.json" in names:
            languages.add("javascript")
        return frozenset(languages)

    @classmethod
    def build(cls, root: Path, exclude: tuple[str, ...] = ()) -> ProjectContext:
        files: list[Path] = []
        directories: set[Path] = set()
        errors: list[str] = []

        def record_error(error: OSError) -> None:
            errors.append(f"{error.filename or root}: {error.strerror or error}")

        for current, directory_names, file_names in os.walk(
            root, topdown=True, followlinks=False, onerror=record_error
        ):
            current_path = Path(current)
            safe_directories: list[str] = []
            for name in directory_names:
                candidate = current_path / name
                if (
                    name in SKIP_DIRECTORIES
                    or candidate.is_symlink()
                    or _is_excluded(candidate, root, exclude)
                ):
                    continue
                safe_directories.append(name)
                directories.add(candidate)
            directory_names[:] = safe_directories
            for name in file_names:
                candidate = current_path / name
                if candidate.is_symlink() or _is_excluded(candidate, root, exclude):
                    continue
                files.append(candidate)
        return cls(root, tuple(sorted(files)), frozenset(directories), tuple(errors))

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def named(self, name: str) -> Path | None:
        candidate = self.root / name
        return candidate if candidate in self.files else None

    def all_named(self, name: str) -> tuple[Path, ...]:
        return tuple(path for path in self.files if path.name == name)

    def with_suffix(self, suffix: str) -> tuple[Path, ...]:
        return tuple(path for path in self.files if path.suffix == suffix)


def _is_excluded(path: Path, root: Path, exclude: tuple[str, ...]) -> bool:
    if not exclude:
        return False
    relative = path.relative_to(root).as_posix()
    name = path.name
    return any(
        fnmatch.fnmatch(relative, pattern) or fnmatch.fnmatch(name, pattern)
        for pattern in exclude
    )
