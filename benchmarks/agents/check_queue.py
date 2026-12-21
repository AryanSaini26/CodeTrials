"""Verify durable ownership, duplicate delivery and abandoned-worker recovery."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from queue_db import claim, finish, run, setup

with TemporaryDirectory() as directory:
    db = Path(directory) / "test.db"
    weights = {"small": 1, "large": 9}
    setup(db, weights.items())
    with closing(sqlite3.connect(db)) as conn:
        assert claim(conn, 1) == ("large", 1)
        assert claim(conn, 2) == ("small", 1)
        assert finish(conn, "small", 1, "ok")
        assert not finish(conn, "small", 1, "duplicate")
        assert claim(conn, 120) is None
        assert claim(conn, 121) == ("large", 2)
        assert not finish(conn, "large", 1, "stale")
        assert finish(conn, "large", 2, "recovered")
    assert run(db, weights, lambda _: 1 / 0) == {"small": "ok", "large": "recovered"}
    for n in (1, 2, 4, 8):
        data = {str(i): i for i in range(120)}
        assert run(Path(directory) / str(n), data, int, n) == data
print("QUEUE stale, duplicate, restart and concurrency checks passed")
