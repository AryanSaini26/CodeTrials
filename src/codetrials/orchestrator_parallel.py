"""Bounded-concurrency execution of independent agent runs.

Each planned run is fully isolated (its own worktree, artifact directory, and
trace), so attempts can run concurrently. Results are returned in the original
plan order to keep reports deterministic, and database writes are left to the
caller's main thread to avoid concurrent SQLite writers.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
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

    def execute(task: RunTask) -> RunResult:
        token = run_cancel.set(cancel)
        try:
            return task()
        except BaseException:
            cancel.set()
            raise
        finally:
            run_cancel.reset(token)

    results: list[RunResult | None] = [None] * len(tasks)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {
            executor.submit(execute, task): index for index, task in enumerate(tasks)
        }
        try:
            done, _ = wait(future_to_index, return_when=FIRST_EXCEPTION)
            for future in done:
                results[future_to_index[future]] = future.result()
            for future, index in future_to_index.items():
                if results[index] is None:
                    results[index] = future.result()
        except BaseException:
            cancel.set()
            for future in future_to_index:
                future.cancel()
            raise
    return [result for result in results if result is not None]
