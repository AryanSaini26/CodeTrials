"""Detect a repository's language, package manager, tests, and CI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class RepoProfile:
    language: str
    package_manager: str
    test_command: list[str]
    has_tests: bool
    has_ci: bool


def detect_profile(repo_root: Path) -> RepoProfile:
    language = _language(repo_root)
    package_manager = _package_manager(repo_root, language)
    has_tests = _has_tests(repo_root, language)
    return RepoProfile(
        language=language,
        package_manager=package_manager,
        test_command=_test_command(language, package_manager),
        has_tests=has_tests,
        has_ci=(repo_root / ".github" / "workflows").is_dir(),
    )


def _language(repo_root: Path) -> str:
    if (repo_root / "pyproject.toml").is_file() or (repo_root / "setup.py").is_file():
        return "python"
    if (repo_root / "package.json").is_file():
        return "node"
    if (repo_root / "go.mod").is_file():
        return "go"
    if (repo_root / "Cargo.toml").is_file():
        return "rust"
    if any(repo_root.glob("*.py")):
        return "python"
    return "unknown"


def _package_manager(repo_root: Path, language: str) -> str:
    markers = {
        "uv.lock": "uv",
        "poetry.lock": "poetry",
        "requirements.txt": "pip",
        "pnpm-lock.yaml": "pnpm",
        "yarn.lock": "yarn",
        "package-lock.json": "npm",
    }
    for marker, manager in markers.items():
        if (repo_root / marker).is_file():
            return manager
    if language == "python":
        return "pip"
    if language == "node":
        return "npm"
    return "unknown"


def _has_tests(repo_root: Path, language: str) -> bool:
    if (repo_root / "tests").is_dir() or (repo_root / "test").is_dir():
        return True
    if language == "python":
        return any(repo_root.rglob("test_*.py"))
    if language == "node":
        return any(repo_root.rglob("*.test.js")) or any(repo_root.rglob("*.spec.ts"))
    return False


def _test_command(language: str, package_manager: str) -> list[str]:
    if language == "python":
        return ["uv", "run", "pytest"] if package_manager == "uv" else ["pytest"]
    if language == "node":
        return [package_manager, "test"] if package_manager != "unknown" else ["npm", "test"]
    if language == "go":
        return ["go", "test", "./..."]
    if language == "rust":
        return ["cargo", "test"]
    return ["echo", "configure-your-test-command"]
