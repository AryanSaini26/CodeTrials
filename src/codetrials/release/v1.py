"""v1.0 readiness checklist, changelog generation, and release packaging."""

from __future__ import annotations

import re
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

from codetrials import __version__


@dataclass(frozen=True, slots=True)
class ReadinessCheck:
    name: str
    status: str  # ok | warn | fail
    detail: str


def _doc(repo_root: Path, name: str) -> bool:
    return (repo_root / name).is_file()


def _cold_import_ok() -> bool:
    result = subprocess.run(
        [sys.executable, "-c", "import codetrials.demo.scenarios; import codetrials.control_plane"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and "circular import" not in result.stderr


def v1_readiness(repo_root: Path) -> list[ReadinessCheck]:
    checks: list[ReadinessCheck] = []

    checks.append(
        ReadinessCheck("version", "ok", f"version is {__version__}")
    )
    changelog = repo_root / "CHANGELOG.md"
    has_changelog = changelog.is_file() and "##" in changelog.read_text(encoding="utf-8")
    checks.append(
        ReadinessCheck("changelog", "ok" if has_changelog else "fail",
                       "CHANGELOG present with entries" if has_changelog else "missing entries")
    )
    for label, name in (
        ("quickstart docs", "docs/quickstart.md"),
        ("runtime docs", "docs/runtime-edition.md"),
        ("control-plane docs", "docs/control-plane.md"),
        ("security docs", "SECURITY.md"),
        ("migration guide", "docs/migration-v0.10-to-v1.md"),
    ):
        present = _doc(repo_root, name)
        status = "ok" if present else ("warn" if "docs/" in name else "fail")
        checks.append(ReadinessCheck(label, status,
                                     f"{name} present" if present else f"{name} missing"))

    checks.append(
        ReadinessCheck("import-cycle", "ok" if _cold_import_ok() else "fail",
                       "cold imports succeed" if _cold_import_ok() else "import cycle detected")
    )

    # Release-hardening check (reuses the existing release check).
    try:
        from codetrials.release import run_release_check

        report = run_release_check(repo_root)
        detail = "all release checks pass" if report.ok else "release checks failing"
        checks.append(
            ReadinessCheck("release-check", "ok" if report.ok else "fail", detail)
        )
    except Exception as error:  # pragma: no cover - defensive
        checks.append(ReadinessCheck("release-check", "warn", f"could not run: {error}"))

    return checks


def readiness_summary(checks: list[ReadinessCheck]) -> dict[str, int]:
    summary = {"ok": 0, "warn": 0, "fail": 0}
    for check in checks:
        summary[check.status] = summary.get(check.status, 0) + 1
    return summary


_CONVENTIONAL = re.compile(
    r"^(?P<type>feat|fix|docs|refactor|test|chore|perf)(\(.+\))?:\s*(?P<desc>.+)$"
)
_TYPE_TITLES = {
    "feat": "Features",
    "fix": "Fixes",
    "docs": "Documentation",
    "refactor": "Refactoring",
    "perf": "Performance",
    "test": "Tests",
    "chore": "Chores",
}


def generate_changelog(repo_root: Path, *, since_ref: str | None = None, limit: int = 200) -> str:
    args = ["git", "-C", str(repo_root), "log", f"--max-count={limit}", "--format=%s"]
    if since_ref:
        args.insert(4, f"{since_ref}..HEAD")
    result = subprocess.run(args, capture_output=True, text=True, check=False)
    subjects = (
        [s for s in result.stdout.splitlines() if s.strip()] if result.returncode == 0 else []
    )

    grouped: dict[str, list[str]] = {}
    for subject in subjects:
        match = _CONVENTIONAL.match(subject)
        if match:
            grouped.setdefault(match.group("type"), []).append(match.group("desc"))
        else:
            grouped.setdefault("chore", []).append(subject)

    lines = [f"# Changelog (generated) — {__version__}", ""]
    for kind in ("feat", "fix", "perf", "refactor", "docs", "test", "chore"):
        items = grouped.get(kind)
        if not items:
            continue
        lines.append(f"## {_TYPE_TITLES[kind]}")
        lines.append("")
        lines += [f"- {item}" for item in items]
        lines.append("")
    if not subjects:
        lines.append("_No commits found (is this a git repository?)._")
        lines.append("")
    return "\n".join(lines) + "\n"


def build_release_package(repo_root: Path, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    checks = v1_readiness(repo_root)
    summary = readiness_summary(checks)
    readiness_md = "# v1 readiness\n\n" + "\n".join(
        f"- [{c.status}] {c.name}: {c.detail}" for c in checks
    ) + "\n"
    release_notes = (
        f"# CodeTrials {__version__} release notes\n\n"
        f"Readiness: ok {summary['ok']}, warn {summary['warn']}, fail {summary['fail']}.\n\n"
        "See CHANGELOG.md for details.\n"
    )
    includes = ["CHANGELOG.md", "README.md", "LICENSE", "SECURITY.md"]
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("RELEASE_NOTES.md", release_notes)
        archive.writestr("v1-readiness.md", readiness_md)
        archive.writestr("changelog-generated.md", generate_changelog(repo_root))
        for name in includes:
            path = repo_root / name
            if path.is_file():
                archive.writestr(name, path.read_text(encoding="utf-8"))
        docs = repo_root / "docs"
        if docs.is_dir():
            for doc in sorted(docs.glob("*.md")):
                archive.writestr(f"docs/{doc.name}", doc.read_text(encoding="utf-8"))
    return out_path
