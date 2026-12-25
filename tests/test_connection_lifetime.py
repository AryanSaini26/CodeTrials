"""Keep references alive so garbage collection cannot hide leaked connections."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from codetrials.db.repository import RunRepository


def test_internal_connections_close_without_gc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[sqlite3.Connection] = []
    original = sqlite3.connect

    def tracked(path: Path, *, timeout: float) -> sqlite3.Connection:
        db = original(path, timeout=timeout)
        opened.append(db)
        return db

    monkeypatch.setattr(sqlite3, "connect", tracked)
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
