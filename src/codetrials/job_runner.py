"""Collect or run trusted local pytest code. Imported only by the two execution commands."""

from __future__ import annotations

import platform
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from time import perf_counter_ns

import pytest

from codetrials.job_evidence import (
    Inventory,
    Job,
    Matrix,
    Phase,
    Receipt,
    Result,
    Runtime,
    digest,
    identify,
    outcomes,
)


def _checkout(commit: str) -> Runtime:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], text=True).strip()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != Path.cwd():
        raise ValueError("Run from the root of the reviewed Git checkout")
    head = git("rev-parse", "HEAD")
    if head != commit:
        raise ValueError(f"Expected reviewed commit {commit}, found {head}")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("Use a clean checkout and keep outputs outside the repository")
    return Runtime(
        commit=head,
        python=platform.python_version(),
        pytest=pytest.__version__,
        platform=sys.platform,
        machine=platform.machine(),
    )


class _Capture:
    def __init__(self, job: Job | None = None, inventory: Inventory | None = None):
        self.job = job
        self.inventory = inventory
        self.nodeids: list[str] = []
        self.phases: list[Phase] = []
        self.start = perf_counter_ns()
        self.first_failure_ms: int | None = None

    def elapsed(self) -> int:
        return (perf_counter_ns() - self.start) // 1_000_000

    @pytest.hookimpl(trylast=True)
    def pytest_collection_modifyitems(
        self, config: pytest.Config, items: list[pytest.Item]
    ) -> None:
        self.nodeids = [item.nodeid for item in items]
        if len(self.nodeids) != len(set(self.nodeids)):
            raise pytest.UsageError("Duplicate test IDs during collection")
        if self.job and self.inventory:
            if set(self.nodeids) != set(self.inventory.nodeids):
                raise pytest.UsageError("Collection differs from the pre-dispatch inventory")
            by_id = {item.nodeid: item for item in items}
            selected = set(self.job.nodeids)
            config.hook.pytest_deselected(items=[x for x in items if x.nodeid not in selected])
            items[:] = [by_id[node] for node in self.job.nodeids]

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        expected = self.job.nodeids if self.job else self.nodeids
        if [item.nodeid for item in session.items] != expected:
            raise pytest.UsageError("A plugin altered the scheduled test list")

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.failed and self.first_failure_ms is None:
            self.first_failure_ms = self.elapsed()
        self.phases.append(Phase(nodeid=report.nodeid, when=report.when, outcome=report.outcome))

    def execute(self) -> int:
        args = ["-q", "-p", "no:cacheprovider"]
        if self.job is None:
            args.append("--collect-only")
        # Test output must never be mixed into a redirected JSON inventory.
        original_path, no_bytecode = sys.path.copy(), sys.dont_write_bytecode
        try:
            # Match python -m pytest when invoked via the installed console script.
            sys.path.insert(0, str(Path.cwd()))
            sys.dont_write_bytecode = True
            with redirect_stdout(sys.stderr):
                code = int(pytest.main(args, plugins=[self]))
        finally:
            sys.path[:] = original_path
            sys.dont_write_bytecode = no_bytecode
        if code not in (0, 1) or (self.job is None and code):
            raise ValueError(f"Pytest could not complete, exit {code}")
        return code


def collect(commit: str) -> Inventory:
    runtime = _checkout(commit)
    capture = _Capture()
    capture.execute()
    _checkout(commit)
    return Inventory(runtime=runtime, nodeids=capture.nodeids)


def run_job(matrix: Matrix, expected_hash: str, key: str, out: Path) -> int:
    if key not in matrix.jobs:
        raise ValueError(f"Unknown job {key!r}")
    identity = identify(matrix.plan, expected_hash, key)
    if identity.runtime != _checkout(identity.runtime.commit):
        raise ValueError("Python, pytest or platform differs from the planned runtime")
    if out.resolve().is_relative_to(Path.cwd()):
        raise ValueError("Write job results outside the reviewed checkout")
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{key}.result.json"
    proof = out / f"{key}.receipt.json"
    if target.exists() or proof.exists():
        raise ValueError(f"Refusing to overwrite {key}. Retain every attempt separately")
    job = matrix.jobs[key]
    capture = _Capture(job, matrix.plan.inventory)
    code = capture.execute()
    elapsed = capture.elapsed()
    _checkout(identity.runtime.commit)
    result = Result(
        identity=identity,
        pytest_exit=code,
        elapsed_ms=elapsed,
        first_failure_ms=capture.first_failure_ms,
        phases=capture.phases,
    )
    tests = outcomes(job, result)
    data = result.model_dump_json().encode()
    with target.open("xb") as file:
        file.write(data)
    receipt = Receipt(identity=identity, result_sha256=digest(data))
    with proof.open("xb") as file:
        file.write(receipt.model_dump_json().encode())
    print(proof)
    return int(any(outcome != "passed" for outcome in tests.values()))
