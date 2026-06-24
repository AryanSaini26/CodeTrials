"""Process queued jobs with a pluggable executor."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from codetrials.queue.models import Job
from codetrials.queue.store import JobQueue

# An executor runs one job and returns the resulting suite_run_id.
JobExecutor = Callable[[Job], str]


@dataclass(frozen=True, slots=True)
class WorkerResult:
    processed: int
    succeeded: int
    failed: int
    failures: tuple[tuple[str, str], ...]  # (job_id, error)


def process_jobs(
    queue: JobQueue, executor: JobExecutor, *, max_jobs: int | None = None
) -> WorkerResult:
    """Claim and run queued jobs until the queue is empty or ``max_jobs`` is hit."""
    processed = 0
    succeeded = 0
    failures: list[tuple[str, str]] = []
    while max_jobs is None or processed < max_jobs:
        job = queue.claim_next()
        if job is None:
            break
        processed += 1
        try:
            suite_run_id = executor(job)
        except Exception as error:
            queue.fail(job.id, error=str(error))
            failures.append((job.id, str(error)))
            continue
        queue.complete(job.id, suite_run_id=suite_run_id)
        succeeded += 1
    return WorkerResult(
        processed=processed,
        succeeded=succeeded,
        failed=len(failures),
        failures=tuple(failures),
    )
