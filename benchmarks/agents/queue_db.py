"""Durable, cost-ordered evaluation with expiring claims and fenced completion."""

import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing


def setup(path, tasks):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
          key TEXT PRIMARY KEY, weight INTEGER NOT NULL, expires REAL DEFAULT 0,
          generation INTEGER DEFAULT 0, result TEXT)""")
        conn.executemany("INSERT OR IGNORE INTO jobs(key, weight) VALUES (?,?)", tasks)


def claim(conn, now, lease=120, longest=True):
    order = "weight DESC, key" if longest else "key"
    with conn:
        return conn.execute(f"""UPDATE jobs SET expires=?, generation=generation+1
          WHERE key=(SELECT key FROM jobs WHERE result IS NULL AND expires<=?
          ORDER BY {order} LIMIT 1) RETURNING key, generation""", (now + lease, now)).fetchone()


def finish(conn, key, generation, value):
    with conn:
        return conn.execute(
            "UPDATE jobs SET result=? WHERE key=? AND generation=? AND result IS NULL",
            (json.dumps(value, sort_keys=True), key, generation),
        ).rowcount == 1


def run(path, weights, evaluate, workers=4, longest=True):
    setup(path, weights.items())

    def worker():
        with closing(sqlite3.connect(path, timeout=30)) as conn:
            while job := claim(conn, time.time(), longest=longest):
                key, generation = job
                finish(conn, key, generation, evaluate(key))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = [pool.submit(worker) for _ in range(workers)]
        for task in tasks:
            task.result()
    with closing(sqlite3.connect(path)) as conn:
        rows = conn.execute("SELECT key,result FROM jobs ORDER BY key").fetchall()
    if set(weights) != {k for k, _ in rows} or any(v is None for _, v in rows):
        raise RuntimeError("Job set changed or claims are outstanding. Retry after lease expiry.")
    return {key: json.loads(value) for key, value in rows}
