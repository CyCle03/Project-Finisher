"""JavaScript and TypeScript project-level dependency checks."""

from __future__ import annotations

import json
import re
from pathlib import Path

from project_finisher.context import ProjectContext
from project_finisher.core import Finding, Severity

IMPORT = re.compile(r"(?:\bfrom\s*|\brequire\s*\(\s*|\bimport\s*\(\s*)['\"]([^'\"]+)['\"]")
JS_SUFFIXES = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}
LOCK_NAMES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb"}
NODE_BUILTINS = {
    "assert",
    "async_hooks",
    "buffer",
    "child_process",
    "cluster",
    "crypto",
    "dgram",
    "diagnostics_channel",
    "dns",
    "events",
    "fs",
    "http",
    "http2",
    "https",
    "inspector",
    "module",
    "net",
    "os",
    "path",
    "perf_hooks",
    "querystring",
    "readline",
    "stream",
    "string_decoder",
    "timers",
    "tls",
    "tty",
    "url",
    "util",
    "v8",
    "vm",
    "worker_threads",
    "zlib",
}


def _package_name(specifier: str) -> str:
    parts = specifier.split("/")
    return "/".join(parts[:2]) if specifier.startswith("@") else parts[0]


def _nearest_manifest(path: Path, manifests: dict[Path, set[str]]) -> set[str]:
    candidates = [
        (root, names)
        for root, names in manifests.items()
        if root == path.parent or root in path.parents
    ]
    return max(candidates, key=lambda item: len(item[0].parts))[1] if candidates else set()


class JavaScriptDependencyAnalyzer:
    category = "dependencies"
    supported_languages = frozenset({"javascript"})

    def analyze(self, context: ProjectContext) -> list[Finding]:
        findings: list[Finding] = []
        manifests: dict[Path, set[str]] = {}
        for path in context.all_named("package.json"):
            try:
                data = json.loads(path.read_text())
            except (OSError, json.JSONDecodeError) as exc:
                findings.append(
                    Finding(
                        self.category,
                        Severity.ERROR,
                        "DEP006",
                        "package.json cannot be parsed",
                        f"Fix the JSON syntax and scan again ({exc}).",
                        context.relative(path),
                        confidence="high",
                    )
                )
                continue
            declared: set[str] = set()
            for section in (
                "dependencies",
                "devDependencies",
                "peerDependencies",
                "optionalDependencies",
            ):
                values = data.get(section, {})
                if isinstance(values, dict):
                    declared.update(values)
            manifests[path.parent] = declared
            if not any((path.parent / name) in context.files for name in LOCK_NAMES):
                findings.append(
                    Finding(
                        self.category,
                        Severity.INFO,
                        "DEP007",
                        "No JavaScript lock file found beside package.json",
                        "Commit the lock file produced by the chosen package manager "
                        "for reproducible installs.",
                        context.relative(path),
                        confidence="high",
                    )
                )
        if not manifests:
            return [
                Finding(
                    self.category,
                    Severity.WARNING,
                    "DEP009",
                    "No package.json found for JavaScript/TypeScript sources",
                    "Add a package manifest when external packages are required.",
                    confidence="medium",
                )
            ]
        for path in (item for item in context.files if item.suffix.lower() in JS_SUFFIXES):
            declared = _nearest_manifest(path, manifests)
            for number, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
                for specifier in IMPORT.findall(line):
                    if specifier.startswith((".", "/", "node:", "@/", "~/", "#")):
                        continue
                    package = _package_name(specifier)
                    if package not in declared and package not in NODE_BUILTINS:
                        findings.append(
                            Finding(
                                self.category,
                                Severity.WARNING,
                                "DEP008",
                                f"Imported package `{package}` is not declared in the "
                                "nearest package.json",
                                "Declare it in the package that owns this source file.",
                                context.relative(path),
                                number,
                                confidence="medium",
                            )
                        )
        return findings
