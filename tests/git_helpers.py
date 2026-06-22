from __future__ import annotations

import subprocess
from pathlib import Path


def git(path: Path, *arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments],
        cwd=path,
        check=check,
        capture_output=True,
        text=True,
    )


def create_repository(path: Path) -> Path:
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "CodeTrials Tests")
    git(path, "config", "user.email", "tests@codetrials.local")
    (path / ".gitignore").write_text(".codetrials/\n", encoding="utf-8")
    (path / "tracked.txt").write_text("base\n", encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "-m", "fixture")
    return path

