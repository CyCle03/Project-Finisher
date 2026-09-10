"""Small, explicit, and previewable project fixes."""

from __future__ import annotations

import difflib
import os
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


def plan_safe_fixes(root: Path) -> tuple[FileChange, ...]:
    ignore = root / ".gitignore"
    before = ignore.read_text(errors="ignore") if ignore.exists() else ""
    rules = _active_lines(ignore)
    context = ProjectContext.build(root)
    missing = [pattern for pattern in required_patterns(context) if not _covered(pattern, rules)]
    if not missing:
        return ()
    separator = "" if not before or before.endswith("\n") else "\n"
    heading = "# Added by Project Finisher\n" if not before else "\n# Project Finisher\n"
    after = before + separator + heading + "".join(f"{pattern}\n" for pattern in missing)
    return (FileChange(ignore, before, after),)


def apply_changes(changes: tuple[FileChange, ...]) -> None:
    for change in changes:
        change.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{change.path.name}.", dir=change.path.parent, text=True
        )
        try:
            with os.fdopen(descriptor, "w") as temporary:
                temporary.write(change.after)
            os.replace(temporary_name, change.path)
        except BaseException:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass
            raise
