"""Validate parent-aware triage without treating a pre-existing failure as a hit."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from codetrials.job_comparison import Policy, Run, compare, main, read_run
from codetrials.job_evidence import (
    Batch,
    Inventory,
    JobReview,
    Outcome,
    Plan,
    Runtime,
    Selection,
    verify,
)
from tests.git_helpers import create_repository, git
from tests.test_job_evidence import PIN, artifact, matrix

BASE = "a" * 40
HEAD = "b" * 40
NODE = "tests/test_cart.py::test_total[2.5::tea]"
SCRIPT = Path(__file__).resolve().parents[1] / "examples/jobs/paired.py"


def run(
    values: list[Outcome],
    *,
    base: str = BASE,
    head: str = HEAD,
    changed: bool = False,
    early: list[Outcome] | None = None,
) -> Run:
    runtime = Runtime(
        commit=head, python="3.12.16", pytest="8.4.2", platform="linux", machine="x86_64"
    )
    selection = Selection.model_validate(
        {
            "schema": "stratum.test-plan.v1",
            "base": base,
            "head": head,
            "changed_tests": [NODE.partition("::")[0]] if changed else [],
            "selectors": [NODE] if early and not changed else [],
        }
    )
    plan = Plan(
        selection=selection,
        inventory=Inventory(runtime=runtime, nodeids=[NODE]),
        shards=1,
        attempts=len(values),
        run=head,
        configuration="python",
    )
    history: dict[tuple[Batch, str], dict[int, Outcome]] = {
        ("full", NODE): dict(enumerate(values, 1))
    }
    if early:
        history["early", NODE] = dict(enumerate(early, 1))
    clean = all(x == "passed" for x in [*values, *(early or [])])
    return Run(plan, PIN, JobReview({"status": "passed" if clean else "not_clean"}, history, {}))


@pytest.mark.parametrize(
    ("left", "right", "kind"),
    [
        ("passed", "passed", "kept_pass"),
        ("failed", "failed", "existing_failure"),
        ("passed", "failed", "new_failure"),
        ("passed", "error", "new_error"),
        ("failed", "passed", "resolved_failure"),
        ("error", "passed", "resolved_error"),
        ("error", "error", "existing_error"),
        ("failed", "error", "failure_kind_changed"),
        ("error", "failed", "failure_kind_changed"),
        ("skipped", "failed", "skipped"),
        ("passed", "skipped", "skipped"),
        ("failed", "skipped", "skipped"),
    ],
)
def test_classification_and_independent_gates(left: Outcome, right: Outcome, kind: str) -> None:
    base = run([left, left], head=BASE)
    head = run([right, right])
    report = compare(base, head, Policy(True, True))
    assert report["counts"] == {kind: 1}
    assert bool(report["new_failures"]) == (kind == "new_failure")
    assert bool(report["lost_clean_passes"]) == (left == "passed" and right != "passed")
    assert compare(base, head)["status"] == "reported"
    assert (compare(base, head, Policy(require_clean=True))["status"] == "blocked") == (
        right != "passed"
    )


@pytest.mark.parametrize(
    "early",
    [None, ["failed", "passed"], ["skipped", "skipped"], ["error", "error"], ["failed", "failed"]],
)
def test_only_matching_full_and_early_failures_get_credit(early: list[Outcome] | None) -> None:
    report = compare(run(["passed", "passed"], head=BASE), run(["failed", "failed"], early=early))
    hit = early == ["failed", "failed"]
    assert report["early"] == {
        "existing_failures_seen": [],
        "caught_new_failures": [NODE] if hit else [],
        "missed_new_failures": [] if hit else [NODE],
        "not_selected_new_failures": [NODE] if not early else [],
    }


def test_mixed_history_cannot_create_or_erase_a_regression() -> None:
    mixed = run(["failed", "passed"])
    report = compare(run(["passed", "passed"], head=BASE), mixed, Policy(fail_on_loss=True))
    assert report["status"] == "blocked"
    assert report["counts"] == {"mixed": 1}
    assert report["candidate_recovered"] == [NODE] and not report["new_failures"]
    ambiguous = compare(
        run(["failed", "passed"], head=BASE),
        run(["failed", "failed"]),
        Policy(fail_on_unattributed=True),
    )
    assert ambiguous["counts"] == {"mixed": 1} and not ambiguous["new_failures"]
    assert ambiguous["blocked_by"] == ["unattributed_failure"]
    assert ambiguous["unattributed_failures"] == [NODE]


@pytest.mark.parametrize(
    ("left", "right", "blocked"),
    [
        ("passed", "failed", False),
        ("failed", "failed", False),
        ("skipped", "failed", True),
        ("error", "failed", True),
        ("passed", "error", False),
    ],
)
def test_unattributed_gate(left: Outcome, right: Outcome, blocked: bool) -> None:
    report = compare(run([left], head=BASE), run([right]), Policy(fail_on_unattributed=True))
    assert report.get("unattributed_failures", []) == ([NODE] if blocked else [])
    assert (report["status"] == "blocked") == blocked


def test_recovery_needs_all_attempts(tmp_path: Path) -> None:
    trial = matrix(attempts=3)
    paths = [
        artifact(tmp_path, trial, key, fail=key == "full-1-1")
        for key in trial.jobs
        if key != "full-1-3"
    ]
    partial = verify(trial, PIN, paths)
    assert partial["status"] == "invalid" and not partial["recovered"]


def test_new_and_removed_ids_are_not_fixes_or_regressions() -> None:
    base = run(["passed"], head=BASE)
    head = run(["failed"])
    replacement = NODE + "-other"
    head.plan.inventory.nodeids[0] = replacement
    head.review.history["full", replacement] = head.review.history.pop(("full", NODE))
    report = compare(base, head, Policy(fail_on_regression=True, require_same_tests=True))
    assert report["counts"] == {"added": 1, "removed": 1}
    assert report["lost_clean_passes"] == [NODE]
    assert report["blocked_by"] == ["test_set_changed"]
    assert report["unattributed_failures"] == [replacement]


def test_stratum_and_git_can_each_identify_changed_tests(tmp_path: Path) -> None:
    repo = create_repository(tmp_path / "repo")
    tests = repo / "tests"
    tests.mkdir()
    test_file = tests / "test_cart.py"
    revisions: list[str] = []
    for expected in (1, 2):
        test_file.write_text(f"def test_total(): assert total() == {expected}\n")
        git(repo, "add", ".")
        git(repo, "commit", "-m", "Update expected value")
        revisions.append(git(repo, "rev-parse", "HEAD").stdout.strip())
    before = run(["passed"], head=revisions[0])
    for declared in (False, True):
        after = run(["failed"], base=revisions[0], head=revisions[1], changed=declared)
        report = compare(before, after, repo=None if declared else repo)
        assert report["counts"] == {"changed_test": 1}
        assert report["lost_clean_passes"] == [NODE] and not report["new_failures"]
        assert report["unattributed_failures"] == [NODE]


@pytest.mark.parametrize(
    "field", ["base", "runtime", "configuration", "attempts", "shards", "run", "same"]
)
def test_incompatible_collection_rejected(field: str) -> None:
    before = run(["passed"], head=BASE)
    after = run(["failed"])
    updated = after.plan
    if field == "base":
        updated = run(["failed"], base="f" * 40).plan
    elif field == "runtime":
        runtime = updated.inventory.runtime.model_copy(update={"python": "3.13"})
        updated = updated.model_copy(
            update={"inventory": Inventory(runtime=runtime, nodeids=[NODE])}
        )
    elif field == "same":
        updated = before.plan
    else:
        updated = updated.model_copy(update={field: 2 if field in ("attempts", "shards") else BASE})
    with pytest.raises(ValueError):
        compare(before, Run(updated, PIN, after.review))


def test_paired_checkout_rechecks_artifacts_before_any_verdict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "demo"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True
    )
    assert result.returncode == 1, result.stderr
    report = json.loads(result.stdout)
    assert report["base"]["final_passes"] == report["candidate"]["final_passes"] == 3
    assert report["candidate"]["clean_passes"] == 2 and report["base"]["clean_passes"] == 3
    assert report["early"]["existing_failures_seen"] == ["test_cart.py::test_quantity"]
    assert report["early"]["missed_new_failures"] == ["test_cart.py::test_discount"]
    assert report["candidate_recovered"] == ["test_cart.py::test_snapshot"]
    args = [
        str(root / "base"),
        str(root / "head"),
        "--base",
        report["base"]["commit"],
        "--commit",
        report["candidate"]["commit"],
    ]
    (root / "head" / "review.json").write_text('{"status":"passed"}')
    with pytest.raises(SystemExit) as blocked:
        main([*args, "--fail-on-regression"])
    assert blocked.value.code == 1
    assert capsys.readouterr().out == result.stdout
    main([*args, "--repo", str(root / "repo")])
    verified = json.loads(capsys.readouterr().out)
    assert (
        verified["counts"] == report["counts"]
        and verified["test_file_evidence"] == "selection_and_git"
    )
    assert verified["status"] == "reported"
    orphan = root / "base" / "stale.result.json"
    orphan.write_text("{}")
    with pytest.raises(ValueError, match="Unexpected results"):
        read_run(root / "base", report["base"]["commit"])
    orphan.unlink()
    for side in ("base", "head"):
        path = root / side / "full-1-1.result.json"
        data = path.read_bytes()
        path.write_bytes(data + b"\n")
        with pytest.raises(SystemExit) as invalid:
            main(args)
        assert invalid.value.code == 2
        detail = json.loads(capsys.readouterr().out)
        assert detail["status"] == "invalid" and "counts" not in detail
        path.write_bytes(data)
    (root / "base" / "full-1-1.receipt.json").unlink()
    with pytest.raises(SystemExit) as incomplete:
        main(args)
    assert incomplete.value.code == 2
    assert "Missing jobs" in capsys.readouterr().out
