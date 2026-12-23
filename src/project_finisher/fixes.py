"""Small, explicit, and previewable project fixes."""

from __future__ import annotations

import difflib
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from project_finisher.analyzers.git import _active_lines, _covered, required_patterns
from project_finisher.context import ProjectContext


@dataclass(frozen=True, slots=True)
class FileChange:
    path: Path
    before: str
    after: str

    def diff(self, root: Path) -> str:
        name = self.path.relative_to(root).as_posix()
        return "".join(
            difflib.unified_diff(
                self.before.splitlines(keepends=True),
                self.after.splitlines(keepends=True),
                fromfile=f"a/{name}",
                tofile=f"b/{name}",
            )
        )


_FINISHER_HEADERS = frozenset({"# Project Finisher", "# Added by Project Finisher"})


def _read_gitignore(path: Path) -> str:
    if not path.exists():
        return ""
    with path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        return handle.read()


def _ensure_safe_target(path: Path) -> None:
    if path.is_symlink() or path.is_dir():
        raise ValueError(f"Refusing to modify unsafe path: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Refusing to modify non-regular file: {path}")


def plan_safe_fixes(root: Path) -> tuple[FileChange, ...]:
    ignore = root / ".gitignore"
    _ensure_safe_target(ignore)
    before = _read_gitignore(ignore)
    rules = _active_lines(ignore)
    context = ProjectContext.build(root)
    missing = [pattern for pattern in required_patterns(context) if not _covered(pattern, rules)]
    if not missing:
        return ()
    newline = "\r\n" if "\r\n" in before else "\n"
    separator = "" if not before or before.endswith(("\r\n", "\n")) else newline
    has_header = any(line.strip() in _FINISHER_HEADERS for line in before.splitlines())
    if has_header:
        heading = ""
    elif not before:
        heading = f"# Added by Project Finisher{newline}"
    else:
        heading = f"{newline}# Project Finisher{newline}"
    added = "".join(f"{pattern}{newline}" for pattern in missing)
    after = f"{before}{separator}{heading}{added}"
    return (FileChange(ignore, before, after),)


def apply_changes(changes: tuple[FileChange, ...]) -> None:
    for change in changes:
        _ensure_safe_target(change.path)
        change.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{change.path.name}.", dir=change.path.parent
        )
        try:
            try:
                temporary = os.fdopen(descriptor, "w", encoding="utf-8", newline="")
            except BaseException:
                os.close(descriptor)
                raise
            with temporary:
                temporary.write(change.after)
            if change.path.exists():
                shutil.copymode(change.path, temporary_name)
            os.replace(temporary_name, change.path)
        except BaseException:
            try:
                os.chmod(temporary_name, 0o600)
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            except OSError:
                pass
            raise
