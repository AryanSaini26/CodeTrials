"""Keep references alive so garbage collection cannot hide leaked connections."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from codetrials.db.repository import RunRepository


def test_internal_connections_close_without_gc(tmp_path: Path) -> None:
    opened: list[sqlite3.Connection] = []
    original = sqlite3.connect

    def tracked(path: Path, *, timeout: float) -> sqlite3.Connection:
        db = original(path, timeout=timeout)
        opened.append(db)
        return db

    # Restore sqlite3 before pytest-cov stores per-test context in its own database.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sqlite3, "connect", tracked)
        repo = RunRepository(tmp_path)
        for _ in range(200):
            assert repo.get_latest_suite_run() is None
        assert len(opened) == 201
        for db in opened:
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                db.execute("SELECT 1")

        with closing(repo.connect()) as client:
            with client:
                client.execute("DROP TABLE suite_runs")
            assert client.execute("SELECT 1").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            repo.get_latest_suite_run()
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            opened[-1].execute("SELECT 1")


def test_analysis_and_auxiliary_stores_close_handles(tmp_path: Path) -> None:
    from typing import Any

    from codetrials.analysis import compare, reliability, trust
    from codetrials.approvals.store import ApprovalStore
    from codetrials.runtime.probes import ProbeStore
    from codetrials.runtime.shadow import ShadowStore
    from codetrials.usage.store import UsageStore

    opened: list[sqlite3.Connection] = []
    connect = sqlite3.connect

    def tracked(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        conn = connect(*args, **kwargs)
        opened.append(conn)
        return conn

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sqlite3, "connect", tracked)
        repo = RunRepository(tmp_path)
        compare._load_attempts(repo, "empty")  # pyright: ignore[reportPrivateUsage]
        reliability._load_evidence(repo, "empty")  # pyright: ignore[reportPrivateUsage]
        trust._critical_run_ids(repo, "empty")  # pyright: ignore[reportPrivateUsage]
        ApprovalStore(tmp_path).get("missing")
        ProbeStore(tmp_path).list()
        ShadowStore(tmp_path)
        UsageStore(tmp_path)
        assert len(opened) >= 8
        for conn in opened:
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                conn.execute("SELECT 1")
