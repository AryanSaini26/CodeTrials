from __future__ import annotations

import os
import time
from pathlib import Path

from codetrials.retention import (
    RetentionPolicy,
    load_retention_policy,
    plan_prune,
    run_prune,
    save_retention_policy,
)


def test_policy_roundtrip(tmp_path: Path) -> None:
    save_retention_policy(tmp_path, RetentionPolicy(reports_days=90, artifacts_days=30))
    loaded = load_retention_policy(tmp_path)
    assert loaded.reports_days == 90
    assert loaded.artifacts_days == 30


def test_keep_forever_default(tmp_path: Path) -> None:
    assert load_retention_policy(tmp_path) == RetentionPolicy(0, 0)


def _make_old(path: Path, days: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix:
        path.write_text("x", encoding="utf-8")
    else:
        path.mkdir(exist_ok=True)
        (path / "report.html").write_text("x", encoding="utf-8")
    old = time.time() - days * 86400
    os.utime(path, (old, old))


def test_prune_respects_windows(tmp_path: Path) -> None:
    runs = tmp_path / ".codetrials" / "runs"
    _make_old(runs / "old-report.html", 100)
    _make_old(runs / "new-report.html", 1)
    _make_old(runs / "old-artifacts", 100)
    _make_old(runs / "new-artifacts", 1)
    policy = RetentionPolicy(reports_days=90, artifacts_days=30)
    plan = plan_prune(tmp_path, policy)
    names = {p.name for p in plan.reports} | {p.name for p in plan.artifacts}
    assert "old-report.html" in names
    assert "old-artifacts" in names
    assert "new-report.html" not in names


def test_run_prune_deletes(tmp_path: Path) -> None:
    runs = tmp_path / ".codetrials" / "runs"
    _make_old(runs / "old-report.html", 100)
    plan = run_prune(tmp_path, RetentionPolicy(reports_days=90, artifacts_days=90))
    assert len(plan.reports) == 1
    assert not (runs / "old-report.html").exists()


def test_keep_forever_prunes_nothing(tmp_path: Path) -> None:
    runs = tmp_path / ".codetrials" / "runs"
    _make_old(runs / "old-report.html", 1000)
    plan = plan_prune(tmp_path, RetentionPolicy(0, 0))
    assert plan.total == 0
