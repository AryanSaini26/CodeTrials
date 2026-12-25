"""Build environment provenance for an evidence bundle."""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from codetrials import __version__
from codetrials.git.repo import run_git


@dataclass(frozen=True, slots=True)
class Provenance:
    tool: str
    codetrials_version: str
    python_version: str
    platform: str
    repo_head: str | None
    generated_at: str


def build_provenance(repo_root: Path) -> Provenance:
    return Provenance(
        tool="codetrials",
        codetrials_version=__version__,
        python_version=sys.version.split()[0],
        platform=platform.platform(),
        repo_head=_repo_head(repo_root),
        generated_at=datetime.now(UTC).isoformat(),
    )


def _repo_head(repo_root: Path) -> str | None:
    result = run_git(repo_root, "rev-parse", "HEAD")
    return result.stdout.strip() if result.returncode == 0 else None
