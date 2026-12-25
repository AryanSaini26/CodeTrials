"""Configurable local retention policy and pruning of old artifacts."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

# A non-positive value means "keep forever".
KEEP_FOREVER = 0


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    reports_days: int = 0
    artifacts_days: int = 0


@dataclass(frozen=True, slots=True)
class PrunePlan:
    reports: tuple[Path, ...]
    artifacts: tuple[Path, ...]

    @property
    def total(self) -> int:
        return len(self.reports) + len(self.artifacts)


def _config_path(repo_root: Path) -> Path:
    return repo_root / ".codetrials" / "retention.json"


def load_retention_policy(repo_root: Path) -> RetentionPolicy:
    path = _config_path(repo_root)
    if not path.is_file():
        return RetentionPolicy()
    try:
        raw = cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, OSError):
        return RetentionPolicy()
    return RetentionPolicy(
        reports_days=int(cast("int", raw.get("reports_days", 0)) or 0),
        artifacts_days=int(cast("int", raw.get("artifacts_days", 0)) or 0),
    )


def save_retention_policy(repo_root: Path, policy: RetentionPolicy) -> None:
    path = _config_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(policy), indent=2) + "\n", encoding="utf-8")


def _older_than(path: Path, days: int, now: float) -> bool:
    if days <= KEEP_FOREVER:
        return False
    try:
        age_days = (now - path.stat().st_mtime) / 86400
    except OSError:
        return False
    return age_days > days


def plan_prune(repo_root: Path, policy: RetentionPolicy, *, now: float | None = None) -> PrunePlan:
    """Compute which report files and artifact directories exceed retention."""
    moment = now if now is not None else time.time()
    runs_dir = repo_root / ".codetrials" / "runs"
    reports: list[Path] = []
    artifacts: list[Path] = []
    if runs_dir.is_dir():
        for child in sorted(runs_dir.iterdir()):
            if child.is_dir() and _older_than(child, policy.artifacts_days, moment):
                artifacts.append(child)
            elif child.is_file() and child.suffix in (".html", ".json") and _older_than(
                child, policy.reports_days, moment
            ):
                reports.append(child)
    return PrunePlan(reports=tuple(reports), artifacts=tuple(artifacts))


def run_prune(repo_root: Path, policy: RetentionPolicy, *, now: float | None = None) -> PrunePlan:
    """Delete artifacts/reports beyond retention and return what was removed."""
    import shutil

    plan = plan_prune(repo_root, policy, now=now)
    for report in plan.reports:
        report.unlink(missing_ok=True)
    for artifact in plan.artifacts:
        shutil.rmtree(artifact, ignore_errors=True)
    return plan
