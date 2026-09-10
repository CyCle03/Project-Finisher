"""Git hygiene checks without executing project code."""

from __future__ import annotations

import subprocess
from pathlib import Path, PurePosixPath

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity

REQUIRED_PATTERNS = (".env", "*.pem", "*.key")
PYTHON_PATTERNS = ("__pycache__/", ".venv/")
JAVASCRIPT_PATTERNS = ("node_modules/",)
SENSITIVE_PATTERNS = (".env", ".env.*", "*.pem", "*.key")
ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}


def required_patterns(context: ProjectContext) -> tuple[str, ...]:
    patterns = list(REQUIRED_PATTERNS)
    if "python" in context.languages:
        patterns.extend(PYTHON_PATTERNS)
    if "javascript" in context.languages:
        patterns.extend(JAVASCRIPT_PATTERNS)
    return tuple(patterns)


def _active_lines(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {
        line.strip().removeprefix("/")
        for line in path.read_text(errors="ignore").splitlines()
        if line.strip() and not line.lstrip().startswith("#") and not line.startswith("!")
    }


def _covered(pattern: str, rules: set[str]) -> bool:
    normalized = pattern.rstrip("/")
    candidates = {rule.rstrip("/") for rule in rules}
    if normalized in candidates:
        return True
    if pattern == ".env":
        return any(rule in {".env*", ".env.*"} for rule in candidates)
    return False


def _sensitive(path: str) -> bool:
    pure = PurePosixPath(path)
    if pure.name in ENV_TEMPLATES:
        return False
    return any(pure.match(pattern) or pure.name == pattern for pattern in SENSITIVE_PATTERNS)


def _tracked_files(root: Path) -> tuple[str, ...]:
    if not (root / ".git").exists():
        return ()
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            check=True,
            capture_output=True,
            timeout=5,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return ()
    return tuple(value for value in result.stdout.decode(errors="replace").split("\0") if value)


class GitAnalyzer:
    category = "git"

    def analyze(self, context: ProjectContext) -> list[Finding]:
        findings: list[Finding] = []
        git_marker = context.root / ".git"
        if not git_marker.exists():
            findings.append(
                Finding(
                    self.category,
                    Severity.WARNING,
                    "GIT001",
                    "Git repository not detected",
                    "Run `git init` when you are ready to track this project.",
                )
            )
        ignore = context.root / ".gitignore"
        rules = _active_lines(ignore)
        for pattern in required_patterns(context):
            if not _covered(pattern, rules):
                findings.append(
                    Finding(
                        self.category,
                        Severity.WARNING,
                        "GIT002",
                        f"Sensitive or generated path is not clearly ignored: {pattern}",
                        f"Add `{pattern}` to `.gitignore`.",
                        ".gitignore" if ignore.exists() else None,
                        fixable=True,
                    )
                )
        findings.extend(
            Finding(
                self.category,
                Severity.ERROR,
                "GIT003",
                "A potentially sensitive file is tracked by Git",
                "Remove it from Git history if necessary, rotate real credentials, and ignore it.",
                tracked,
            )
            for tracked in _tracked_files(context.root)
            if _sensitive(tracked)
        )
        return findings
