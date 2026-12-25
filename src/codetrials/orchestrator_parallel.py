"""Bounded-concurrency execution of independent agent runs.

Each planned run is fully isolated (its own worktree, artifact directory, and
trace), so attempts can run concurrently. Results are returned in the original
plan order to keep reports deterministic, and database writes are left to the
caller's main thread to avoid concurrent SQLite writers.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from codetrials.results import RunResult
from codetrials.runtime.runner import run_cancel

RunTask = Callable[[], RunResult]


def execute_runs(tasks: Sequence[RunTask], *, max_workers: int) -> list[RunResult]:
    """Run each task, preserving input order regardless of completion order.

    ``max_workers <= 1`` (or a single task) runs sequentially. Each task is
    expected to capture its own exceptions and return a ``RunResult``; a task
    that raises will propagate after outstanding work is cancelled.
    """
    if max_workers <= 1 or len(tasks) <= 1:
        return [task() for task in tasks]

    cancel = Event()

    def execute(task: RunTask) -> RunResult | None:
        if cancel.is_set():
            return None
        token = run_cancel.set(cancel)
        try:
            return task()
        except BaseException:
            cancel.set()
            raise
        finally:
            run_cancel.reset(token)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        try:
            # Workers signal cancellation immediately. map preserves plan order
            # and keeps submission inside the interrupt handler as well.
            return [result for result in executor.map(execute, tasks) if result is not None]
        except BaseException:
            cancel.set()
            raise
