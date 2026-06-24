from __future__ import annotations

from pathlib import Path

from codetrials.queue import Job, JobQueue, process_jobs


def test_add_and_list(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    queue.add("suite-a.yaml", agents=("claude",), attempts=2)
    queue.add("suite-b.yaml")
    jobs = queue.list_jobs()
    assert len(jobs) == 2
    assert jobs[0].agents == ("claude",)
    assert jobs[0].attempts == 2
    assert jobs[1].agents == ()
    assert all(job.status == "queued" for job in jobs)


def test_claim_is_fifo_and_atomic(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    queue.add("first.yaml")
    queue.add("second.yaml")
    first = queue.claim_next()
    assert first is not None
    assert first.suite_path == "first.yaml"
    assert first.status == "running"
    assert first.started_at is not None
    second = queue.claim_next()
    assert second is not None and second.suite_path == "second.yaml"
    assert queue.claim_next() is None


def test_complete_and_fail(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    job = queue.add("a.yaml")
    claimed = queue.claim_next()
    assert claimed is not None
    queue.complete(claimed.id, suite_run_id="suite-123")
    done = queue.get(job.id)
    assert done is not None
    assert done.status == "done"
    assert done.suite_run_id == "suite-123"

    failing = queue.add("b.yaml")
    claimed_b = queue.claim_next()
    assert claimed_b is not None
    queue.fail(claimed_b.id, error="boom")
    failed = queue.get(failing.id)
    assert failed is not None
    assert failed.status == "failed"
    assert failed.error == "boom"


def test_process_jobs_runs_executor(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    queue.add("a.yaml")
    queue.add("b.yaml")
    queue.add("c.yaml")
    seen: list[str] = []

    def executor(job: Job) -> str:
        seen.append(job.suite_path)
        if job.suite_path == "b.yaml":
            raise RuntimeError("nope")
        return f"suite-{job.suite_path}"

    result = process_jobs(queue, executor)
    assert result.processed == 3
    assert result.succeeded == 2
    assert result.failed == 1
    assert result.failures[0][1] == "nope"
    assert seen == ["a.yaml", "b.yaml", "c.yaml"]


def test_process_jobs_respects_max(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    for index in range(5):
        queue.add(f"{index}.yaml")
    result = process_jobs(queue, lambda job: "suite", max_jobs=2)
    assert result.processed == 2
    assert len(queue.list_jobs(status="queued")) == 3


def test_clear(tmp_path: Path) -> None:
    queue = JobQueue(tmp_path)
    queue.add("a.yaml")
    queue.add("b.yaml")
    claimed = queue.claim_next()
    assert claimed is not None
    queue.complete(claimed.id, suite_run_id="x")
    assert queue.clear(status="done") == 1
    assert queue.clear() == 1
    assert queue.list_jobs() == ()
