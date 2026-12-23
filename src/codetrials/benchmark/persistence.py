"""Cooperating writers on a local filesystem, with lock-free snapshot reads."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


@contextmanager
def exclusive_update(path: Path) -> Generator[None, None, None]:
    """Serialize a complete read/modify/replace, including across CLI processes.

    A separate, stable SQLite lock file survives replacement of the JSON inode.
    No rows are stored. The OS releases the writer lock if the process dies.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path.with_suffix(".lock.sqlite"), timeout=10)) as lock:
        lock.execute("BEGIN IMMEDIATE")
        try:
            yield
        finally:
            lock.rollback()


def replace_text(path: Path, content: str) -> None:
    """Publish only complete UTF-8 files. Never truncate an existing snapshot."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as stream:
        pending = Path(stream.name)
        try:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(pending, path)
        finally:
            stream.close()
            pending.unlink(missing_ok=True)
    if os.name == "posix":
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
