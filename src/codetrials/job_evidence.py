"""Freeze a test matrix before dispatch and reconcile independent pytest job artifacts."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

type Revision = Annotated[str, Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")]
type Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
type Label = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")]
type Batch = Literal["early", "full"]
type Outcome = Literal["passed", "failed", "error", "skipped"]


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Selection(Record):
    format: Literal["stratum.test-plan.v1"] = Field(alias="schema")
    base: Revision
    head: Revision
    changed_tests: list[str]
    selectors: list[str]


class Runtime(Record):
    commit: Revision
    python: str
    pytest: str
    platform: str
    machine: str


class Inventory(Record):
    runtime: Runtime
    nodeids: list[str] = Field(min_length=1)


class Job(Record):
    batch: Batch
    shard: int
    attempt: int
    nodeids: list[str]

    @property
    def key(self) -> str:
        return f"{self.batch}-{self.shard}-{self.attempt}"


class Plan(Record):
    version: Literal["codetrials.jobs.v1"] = "codetrials.jobs.v1"
    run: Label
    configuration: Label
    shards: int = Field(ge=1, le=256)
    attempts: int = Field(ge=1, le=20)
    selection: Selection
    inventory: Inventory

    def jobs(self) -> dict[str, Job]:
        selection, tests = self.selection, self.inventory.nodeids
        if selection.head != self.inventory.runtime.commit:
            raise ValueError("Selection and collection commits differ")
        files: dict[str, list[str]] = defaultdict(list)
        for test in tests:
            path, sep, name = test.partition("::")
            if not sep or not path or not name:
                raise ValueError(f"Expected a complete pytest node ID, got {test!r}")
            files[path].append(test)
        known = set(tests)
        if len(known) != len(tests):
            raise ValueError("Duplicate pytest ID in collection")
        early: list[str] = []
        for path in selection.changed_tests:
            if path not in files:
                raise ValueError(f"No collected cases for changed file {path!r}")
            early.extend(files[path])
        early.extend(selection.selectors)
        if len(set(early)) != len(early):
            raise ValueError("Duplicate selected test or overlap with a changed file")
        if missing := set(early) - known:
            raise ValueError(f"Uncollected selectors {sorted(missing)}")

        jobs: dict[str, Job] = {}
        batches: dict[Batch, list[str]] = {"early": early, "full": tests}
        for batch, ids in batches.items():
            for shard in range(min(self.shards, len(ids))):
                for attempt in range(1, self.attempts + 1):
                    job = Job(
                        batch=batch,
                        shard=shard + 1,
                        attempt=attempt,
                        nodeids=ids[shard :: self.shards],
                    )
                    jobs[job.key] = job
        return jobs


class Matrix(Record):
    plan: Plan
    jobs: dict[str, Job]


class Phase(Record):
    nodeid: str
    when: Literal["setup", "call", "teardown"]
    outcome: Literal["passed", "failed", "skipped"]


class Identity(Record):
    expected_sha256: Digest
    run: Label
    configuration: Label
    job: Label
    runtime: Runtime


class Result(Record):
    identity: Identity
    pytest_exit: int
    elapsed_ms: int = Field(ge=0)
    first_failure_ms: int | None
    phases: list[Phase]


class Receipt(Record):
    identity: Identity
    result_sha256: Digest


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse[T: Record](model: type[T], data: bytes) -> T:
    """A duplicated key must not silently replace a declared job or observed result."""

    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("Duplicate JSON field")
        return values

    return model.model_validate(json.loads(data, object_pairs_hook=unique))


def read_matrix(path: Path, commit: str | None = None) -> tuple[Matrix, str]:
    data = path.read_bytes()
    matrix = parse(Matrix, data)
    if commit is not None and commit != matrix.plan.selection.head:
        raise ValueError("Expected matrix is for a different reviewed commit")
    if matrix.jobs != matrix.plan.jobs():
        raise ValueError("Job matrix does not match the frozen collection and selection")
    return matrix, digest(data)


def identify(plan: Plan, expected_hash: str, key: str) -> Identity:
    return Identity(
        expected_sha256=expected_hash,
        run=plan.run,
        configuration=plan.configuration,
        job=key,
        runtime=plan.inventory.runtime,
    )


def _outcome(phases: list[Phase]) -> Outcome:
    expected = ["setup", "teardown"]
    if phases[0].outcome == "passed":
        expected.insert(1, "call")
    if [phase.when for phase in phases] != expected:
        raise ValueError(f"Incomplete or repeated phases for {phases[0].nodeid}")
    if any(p.when != "call" and p.outcome == "failed" for p in phases):
        return "error"
    if any(p.outcome == "failed" for p in phases):
        return "failed"
    if any(p.outcome == "skipped" for p in phases):
        return "skipped"
    return "passed"


def outcomes(job: Job, result: Result) -> dict[str, Outcome]:
    phases: dict[str, list[Phase]] = defaultdict(list)
    for phase in result.phases:
        phases[phase.nodeid].append(phase)
    expected = set(job.nodeids)
    if phases.keys() != expected:
        missing, extra = sorted(expected - phases.keys()), sorted(phases.keys() - expected)
        raise ValueError(f"Wrong partition. Missing {missing}, unexpected {extra}")
    if list(phases) != job.nodeids:
        raise ValueError("Tests ran out of the planned order")
    tests: dict[str, Outcome] = {node: _outcome(phases[node]) for node in job.nodeids}
    failed = any(status in ("failed", "error") for status in tests.values())
    if result.pytest_exit != int(failed):
        raise ValueError("Pytest exit disagrees with recorded phases")
    first = result.first_failure_ms
    if failed != (first is not None) or (first is not None and not 0 <= first <= result.elapsed_ms):
        raise ValueError("Inconsistent first failure time")
    return tests


@dataclass(frozen=True)
class JobReview:
    report: dict[str, object]
    history: dict[tuple[Batch, str], dict[int, Outcome]]
    result_hashes: dict[str, str]
    early_job_ms: int = 0


def verify(matrix: Matrix, expected_hash: str, receipts: list[Path]) -> dict[str, object]:
    return inspect_jobs(matrix, expected_hash, receipts).report


def inspect_jobs(matrix: Matrix, expected_hash: str, receipts: list[Path]) -> JobReview:
    """Check exact bytes, then reconcile every partition and every attempt independently."""
    problems: list[str] = []
    seen: set[str] = set()
    verified: dict[str, dict[str, object]] = {}
    result_hashes: dict[str, str] = {}
    early_job_ms = 0
    totals: Counter[Outcome] = Counter()
    history: dict[tuple[Batch, str], dict[int, Outcome]] = defaultdict(dict)
    for path in sorted(receipts):
        try:
            receipt = parse(Receipt, path.read_bytes())
            key = receipt.identity.job
            if key not in matrix.jobs:
                raise ValueError(f"Unexpected job {key}")
            if key in seen:
                raise ValueError(f"Duplicate job {key}")
            seen.add(key)
            if receipt.identity != identify(matrix.plan, expected_hash, key):
                raise ValueError(f"Wrong run, matrix, configuration or checkout for {key}")
            data = path.with_name(f"{key}.result.json").read_bytes()
            if digest(data) != receipt.result_sha256:
                raise ValueError(f"Result digest mismatch for {key}")
            result = parse(Result, data)
            if result.identity != receipt.identity:
                raise ValueError(f"Result identity mismatch for {key}")
            job = matrix.jobs[key]
            tests = outcomes(job, result)
            result_hashes[key] = receipt.result_sha256
            if job.batch == "early":
                early_job_ms += result.elapsed_ms
            totals.update(tests.values())
            for node, outcome in tests.items():
                history[job.batch, node][job.attempt] = outcome
            verified[key] = {
                "result_sha256": receipt.result_sha256,
                "elapsed_ms": result.elapsed_ms,
                "first_failure_ms": result.first_failure_ms,
                "tests": tests,
            }
        except (OSError, ValueError) as exc:
            problems.append(f"{path.name}: {exc}")
    if missing := sorted(matrix.jobs.keys() - seen):
        problems.append(f"Missing jobs {missing}")
    recovered = [
        {"batch": batch, "nodeid": node, "attempts": dict(sorted(attempts.items()))}
        for (batch, node), attempts in sorted(history.items())
        if len(attempts) == matrix.plan.attempts
        and any(status in ("failed", "error") for status in attempts.values())
        and attempts[matrix.plan.attempts] == "passed"
    ]
    # Only a complete run supports claims about failures missed by the early batch.
    comparison: dict[str, object] | None = None
    if not problems:
        failing = {
            (batch, node)
            for (batch, node), attempts in history.items()
            if any(status in ("failed", "error") for status in attempts.values())
        }
        early = {node for batch, node in failing if batch == "early"}
        full = {node for batch, node in failing if batch == "full"}
        selected = {node for batch, node in history if batch == "early"}
        comparison = {
            "selected_tests": len(selected),
            "full_tests": len(matrix.plan.inventory.nodeids),
            "early_failures": sorted(early),
            "full_failures": sorted(full),
            "missed_by_early": sorted(full - early),
            "not_selected_failures": sorted(full - selected),
            "failed_every_full_attempt": sorted(
                node
                for node in full
                if matrix.plan.attempts > 1
                and all(status in ("failed", "error") for status in history["full", node].values())
            ),
        }
    clean = totals.total() == totals["passed"]
    report: dict[str, object] = {
        "status": "invalid" if problems else ("passed" if clean else "not_clean"),
        "run": matrix.plan.run,
        "configuration": matrix.plan.configuration,
        "commit": matrix.plan.selection.head,
        "expected_sha256": expected_hash,
        "expected_jobs": len(matrix.jobs),
        "verified_jobs": len(verified),
        "observations": dict(sorted(totals.items())),
        "recovered": recovered,
        "comparison": comparison,
        "problems": problems,
        "jobs": dict(sorted(verified.items())),
    }
    return JobReview(report, dict(history), result_hashes, early_job_ms)
