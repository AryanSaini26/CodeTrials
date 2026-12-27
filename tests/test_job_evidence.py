import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Literal

import pytest

from codetrials.job_evidence import (
    Inventory,
    Job,
    Matrix,
    Phase,
    Plan,
    Receipt,
    Result,
    Selection,
    digest,
    identify,
    outcomes,
    read_matrix,
    verify,
)
from tests.git_helpers import create_repository, git

SAMPLE = Path(__file__).resolve().parents[1] / "examples/jobs"
HEAD = "2" * 40
PIN = "c" * 64


def matrix(shards: int = 1, attempts: int = 1) -> Matrix:
    plan = Plan(
        selection=Selection.model_validate_json((SAMPLE / "selection.json").read_bytes()),
        inventory=Inventory.model_validate_json((SAMPLE / "collection.json").read_bytes()),
        run="trial",
        configuration="linux-py312",
        shards=shards,
        attempts=attempts,
    )
    return Matrix(plan=plan, jobs=plan.jobs())


def artifact(tmp: Path, trial: Matrix, key: str, *, fail: bool = False) -> Path:
    identity = identify(trial.plan, PIN, key)
    phases: list[Phase] = []
    for index, node in enumerate(trial.jobs[key].nodeids):
        phases.extend(
            [
                Phase(nodeid=node, when="setup", outcome="passed"),
                Phase(
                    nodeid=node, when="call", outcome="failed" if fail and not index else "passed"
                ),
                Phase(nodeid=node, when="teardown", outcome="passed"),
            ]
        )
    result = Result(
        identity=identity,
        pytest_exit=int(fail),
        elapsed_ms=12,
        first_failure_ms=9 if fail else None,
        phases=phases,
    )
    data = result.model_dump_json().encode()
    (tmp / f"{key}.result.json").write_bytes(data)
    path = tmp / f"{key}.receipt.json"
    path.write_text(Receipt(identity=identity, result_sha256=digest(data)).model_dump_json())
    return path


def test_changed_files_expand_and_shards_cover_every_test_once(tmp_path: Path) -> None:
    trial = matrix(2, 2)
    tests = trial.plan.inventory.nodeids
    assert len(trial.jobs) == 8
    assert trial.jobs["early-1-1"].nodeids == [tests[0], tests[2]]
    assert trial.jobs["early-2-2"].nodeids == [tests[1]]
    assert trial.jobs["full-2-1"].nodeids == [tests[1], tests[3]]
    paths = [artifact(tmp_path, trial, key) for key in trial.jobs]
    report = verify(trial, PIN, paths)
    assert report["status"] == "passed"
    assert report["observations"] == {"passed": 14}
    assert verify(trial, PIN, list(reversed(paths))) == report
    for receipts in ([], paths[:-1], [*paths, paths[0]]):
        assert verify(trial, PIN, receipts)["status"] == "invalid"


def test_no_eligible_selections_still_runs_full_suite() -> None:
    plan = matrix(shards=9).plan
    plan.selection.changed_tests.clear()
    plan.selection.selectors.clear()
    assert list(plan.jobs()) == [f"full-{i}-1" for i in range(1, 5)]


@pytest.mark.parametrize("fault", ["stale", "file", "node", "overlap", "duplicate"])
def test_reject_unmappable_selection(fault: str) -> None:
    plan = matrix().plan
    if fault == "stale":
        selection = plan.selection.model_copy(update={"head": "b" * 40})
        plan = plan.model_copy(update={"selection": selection})
    elif fault == "file":
        plan.selection.changed_tests.append("missing.py")
    elif fault == "node":
        plan.selection.selectors.append("test.py::test_gone")
    elif fault == "overlap":
        plan.selection.selectors.append(plan.inventory.nodeids[0])
    else:
        plan.inventory.nodeids.append(plan.inventory.nodeids[0])
    with pytest.raises(ValueError):
        plan.jobs()


def test_retry_cannot_hide_initial_failure(tmp_path: Path) -> None:
    trial = matrix(attempts=2)
    paths = [artifact(tmp_path, trial, key, fail=key == "early-1-1") for key in trial.jobs]
    report = verify(trial, PIN, paths)
    assert report["status"] == "not_clean"
    assert report["observations"] == {"passed": 13, "failed": 1}
    assert report["recovered"] == [
        {
            "batch": "early",
            "nodeid": trial.plan.inventory.nodeids[0],
            "attempts": {1: "failed", 2: "passed"},
        }
    ]
    assert verify(trial, PIN, paths[1:])["status"] == "invalid"
    partial = verify(trial, PIN, paths[:-1])
    assert partial["status"] == "invalid" and partial["observations"] == {"passed": 9, "failed": 1}


@pytest.mark.parametrize(
    "fault",
    [
        "run",
        "configuration",
        "commit",
        "matrix",
        "swap",
        "missing",
        "bytes",
        "partition",
        "phase",
        "exit",
        "time",
    ],
)
def test_invalid_evidence_even_with_all_receipts(tmp_path: Path, fault: str) -> None:
    trial = matrix()
    paths = [artifact(tmp_path, trial, key) for key in trial.jobs]
    path = tmp_path / "early-1-1.result.json"
    result = json.loads(path.read_bytes())
    receipt = json.loads(paths[0].read_bytes())
    if fault in ("run", "configuration"):
        receipt["identity"][fault] = "other"
    elif fault == "commit":
        receipt["identity"]["runtime"]["commit"] = "f" * 40
    elif fault == "matrix":
        receipt["identity"]["expected_sha256"] = "f" * 64
    elif fault == "bytes":
        path.write_bytes(path.read_bytes() + b" ")
    elif fault == "missing":
        path.unlink()
    else:
        if fault == "swap":
            result = json.loads((tmp_path / "full-1-1.result.json").read_bytes())
        if fault == "partition":
            result["phases"] = result["phases"][3:]
        if fault == "phase":
            result["phases"].append(result["phases"][0])
        if fault == "exit":
            result["pytest_exit"] = 1
        if fault == "time":
            result["first_failure_ms"] = 3
        path.write_text(json.dumps(result))
        receipt["result_sha256"] = digest(path.read_bytes())
    paths[0].write_text(json.dumps(receipt))
    report = verify(trial, PIN, paths)
    assert report["status"] == "invalid" and report["verified_jobs"] == 1


@pytest.mark.parametrize("status", ["skipped", "failed"])
def test_setup_never_becomes_a_pass(status: Literal["skipped", "failed"]) -> None:
    trial = matrix()
    job = Job(batch="early", shard=1, attempt=1, nodeids=["a"])
    result = Result(
        identity=identify(trial.plan, PIN, job.key),
        pytest_exit=int(status == "failed"),
        elapsed_ms=10,
        first_failure_ms=2 if status == "failed" else None,
        phases=[
            Phase(nodeid="a", when="setup", outcome=status),
            Phase(nodeid="a", when="teardown", outcome="passed"),
        ],
    )
    assert outcomes(job, result) == {"a": "error" if status == "failed" else "skipped"}


def test_expected_matrix_is_reconstructed(tmp_path: Path) -> None:
    path = tmp_path / "matrix.json"
    trial = matrix()
    path.write_text(trial.model_dump_json(by_alias=True))
    with pytest.raises(ValueError, match="different reviewed commit"):
        read_matrix(path, "f" * 40)
    del trial.jobs["full-1-1"]
    path.write_text(trial.model_dump_json(by_alias=True))
    with pytest.raises(ValueError, match="Job matrix"):
        read_matrix(path, HEAD)


def test_end_to_end_with_real_git_checkout_and_pytest(tmp_path: Path) -> None:
    repo = create_repository(tmp_path / "project")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    (repo / "test_math.py").write_text(
        "import pytest\n@pytest.mark.parametrize('n',[0,1])\n"
        "def test_positive(n):\n    assert n > 0, 'details omitted from evidence'\n"
    )
    git(repo, "add", "test_math.py")
    git(repo, "commit", "-m", "Add two cases")
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    selection = tmp_path / "selection.json"
    selection.write_text(
        json.dumps(
            {
                "schema": "stratum.test-plan.v1",
                "base": base,
                "head": head,
                "changed_tests": [],
                "selectors": ["test_math.py::test_positive[0]"],
            }
        )
    )
    out = tmp_path / "results"

    def invoke(*args: str, code: int) -> str:
        p = subprocess.run(
            [sys.executable, *args],
            cwd=repo,
            env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
            text=True,
            capture_output=True,
        )
        assert p.returncode == code, p.stdout + p.stderr
        return p.stdout

    response = invoke(
        str(SAMPLE / "run.py"),
        str(selection),
        str(out),
        "--commit",
        head,
        "--run",
        "example",
        "--configuration",
        "py312",
        code=1,
    )
    report = json.loads(response)
    assert report["status"] == "not_clean" and report["observations"] == {"passed": 1, "failed": 2}
    assert "details omitted" not in response + (out / "early-1-1.result.json").read_text()
    cli = ["-m", "codetrials.entry"]
    result = invoke(
        *cli,
        "verify-jobs",
        str(out / "expected.json"),
        str(out / "full-1-1.receipt.json"),
        "--commit",
        head,
        code=2,
    )
    assert "Missing jobs" in result and "early-1-1" in result
    invoke(*cli, "run-job", str(out / "expected.json"), "full-1-1", "--out", str(out), code=2)
    invoke(*cli, "collect-tests", "--commit", base, code=2)
    (repo / "test_math.py").write_text("def test_other(): pass")
    invoke(*cli, "collect-tests", "--commit", head, code=2)


def test_duplicate_matrix_key_and_changed_test_order(tmp_path: Path) -> None:
    trial = matrix()
    path = tmp_path / "matrix.json"
    data = trial.model_dump_json(by_alias=True)
    path.write_text(data.replace('"jobs":', '"jobs":{}, "jobs":'))
    with pytest.raises(ValueError, match="Duplicate JSON"):
        read_matrix(path, HEAD)
    artifact(tmp_path, trial, "early-1-1")
    result = Result.model_validate_json((tmp_path / "early-1-1.result.json").read_bytes())
    result.phases[:] = result.phases[3:] + result.phases[:3]
    with pytest.raises(ValueError, match="planned order"):
        outcomes(trial.jobs["early-1-1"], result)


def test_distinguish_omitted_failure_from_failing_only_in_full(tmp_path: Path) -> None:
    trial = matrix(attempts=2)
    paths = [artifact(tmp_path, trial, key, fail=key.startswith("full")) for key in trial.jobs]
    report = verify(trial, PIN, paths)
    node = trial.plan.inventory.nodeids[0]
    assert report["comparison"] == {
        "selected_tests": 3,
        "full_tests": 4,
        "early_failures": [],
        "full_failures": [node],
        "missed_by_early": [node],
        "not_selected_failures": [],
        "failed_every_full_attempt": [node],
    }
    assert verify(trial, PIN, paths[:-1])["comparison"] is None


def test_per_test_coverage_survives_sqlite_spies(tmp_path: Path) -> None:
    """Coverage writes teardown contexts through its own SQLite connection."""
    from coverage import CoverageData

    config = tmp_path / "coverage.ini"
    config.write_text(f"[run]\ncontext = {HEAD}\n")
    target = tmp_path / ".coverage"
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COV_CORE_", "COVERAGE_", "PYTEST_"))
    }
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "pytest_cov.plugin",
            "--cov=codetrials.db",
            "--cov-context=test",
            "--cov-report=",
            f"--cov-config={config}",
            "tests/test_connection_lifetime.py",
        ],
        cwd=SAMPLE.parents[1],
        env={**env, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "COVERAGE_FILE": str(target)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    data = CoverageData(basename=str(target))
    data.read()
    for case in (
        "internal_connections_close_without_gc",
        "analysis_and_auxiliary_stores_close_handles",
    ):
        assert (
            f"{HEAD}|tests/test_connection_lifetime.py::test_{case}|run" in data.measured_contexts()
        )
