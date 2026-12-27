"""A tie in recall can conceal a newly missed failure."""

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.job_comparison import Run
from codetrials.job_evidence import Outcome
from codetrials.selector_review import Policy, evaluate, main
from tests.test_job_comparison import BASE, NODE, run

SCRIPT = Path(__file__).resolve().parents[1] / "examples/jobs/review_selectors.py"


def named(source: Run, **updates: object) -> Run:
    return replace(source, plan=source.plan.model_copy(update={"run": "trial", **updates}))


@pytest.mark.parametrize(
    ("control", "trial", "kind"),
    [
        (True, False, "lost"),
        (False, True, "gained"),
        (True, True, "both"),
        (False, False, "neither"),
    ],
)
def test_hits_are_paired_by_test(control: bool, trial: bool, kind: str) -> None:
    base = run(["passed", "passed"], head=BASE)
    left = run(["failed", "failed"], early=["failed", "failed"] if control else None)
    right = named(run(["failed", "failed"], early=["failed", "failed"] if trial else None))
    report = evaluate(base, left, right, Policy(fail_on_loss=True, require_signal=True))
    assert report["comparison"] == {
        "eligible_failures": 1,
        "gained": [NODE] if kind == "gained" else [],
        "lost": [NODE] if kind == "lost" else [],
        "both": [NODE] if kind == "both" else [],
        "neither": [NODE] if kind == "neither" else [],
        "unstable": [],
        "excluded": {},
    }
    assert report["blocked_by"] == (["lost_detection"] if kind == "lost" else [])


@pytest.mark.parametrize(
    ("parent", "left", "right", "reason", "unstable"),
    [
        (["failed", "failed"], "failed", "failed", "baseline_failed", False),
        (["failed", "passed"], "failed", "failed", "baseline_mixed", True),
        (["passed", "passed"], "error", "error", "candidate_error", False),
        (["skipped", "skipped"], "failed", "failed", "baseline_skipped", False),
        (["passed", "passed"], "skipped", "skipped", "candidate_skipped", False),
        (["passed", "passed"], "failed", "passed", "full_disagreement", True),
        (["passed", "passed"], "passed", "passed", "candidate_passed", False),
    ],
)
def test_no_credit_without_a_stable_transition(
    parent: list[Outcome], left: Outcome, right: Outcome, reason: str, unstable: bool
) -> None:
    report = evaluate(
        run(parent, head=BASE),
        run([left, left]),
        named(run([right, right])),
        Policy(require_signal=True, require_stable=True),
    )
    data = json.loads(json.dumps(report))
    assert data["control"]["recall"] is None and data["trial"]["recall"] is None
    assert data["comparison"]["excluded"] == {reason: 1}
    assert data["comparison"]["unstable"] == ([NODE] if unstable else [])
    assert data["blocked_by"] == (
        ["inconsistent_outcomes", "no_comparable_failures"]
        if unstable
        else ["no_comparable_failures"]
    )


def test_matching_retries_still_need_review() -> None:
    base = run(["passed", "passed"], head=BASE)
    head = run(["failed", "passed"], early=["failed", "passed"])
    report = evaluate(base, head, named(head), Policy(require_stable=True))
    assert report["blocked_by"] == ["inconsistent_outcomes"]
    assert json.loads(json.dumps(report))["comparison"]["excluded"] == {"candidate_mixed": 1}


def test_inconsistent_early_failure_is_a_miss_and_gates_accumulate() -> None:
    base = run(["passed", "passed"], head=BASE)
    left = run(["failed", "failed"], early=["failed", "failed"])
    right = named(run(["failed", "failed"], early=["failed", "passed"]))
    assert evaluate(base, left, right)["status"] == "reported"
    report = evaluate(base, left, right, Policy(True, True, True, 0))
    assert report["blocked_by"] == ["lost_detection", "inconsistent_outcomes", "early_test_budget"]
    data = json.loads(json.dumps(report))
    assert data["trial"]["selected_tests"] == 1 and data["trial"]["early_executions"] == 2
    assert data["findings"][0]["issues"] == ["trial_early_disagreement"]
    assert data["findings"][0]["trial_early"] == ["failed", "passed"]


def test_edits_and_changed_collections_are_excluded() -> None:
    base = run(["passed", "passed"], head=BASE)
    head = run(["failed", "failed"], changed=True, early=["failed", "failed"])
    report = evaluate(base, head, named(head), Policy(max_early_tests=0))
    assert report["blocked_by"] == ["early_test_budget"]
    assert json.loads(json.dumps(report))["comparison"]["excluded"] == {"edited": 1}
    base.plan.inventory.nodeids[0] = "old.py::test_x"
    base.review.history["full", "old.py::test_x"] = base.review.history.pop(("full", NODE))
    review = evaluate(base, head, named(head), Policy(require_signal=True))
    data = json.loads(json.dumps(review))
    assert data["comparison"]["excluded"] == {"added": 1, "removed": 1}
    assert data["blocked_by"] == ["no_comparable_failures"]


def test_incompatible_selectors_rejected() -> None:
    base = run(["passed", "passed"], head=BASE)
    left = run(["failed", "failed"])
    for right in (
        left,
        named(left, shards=2),
        named(left, attempts=3),
        named(left, configuration="other"),
        named(run(["failed", "failed"], changed=True)),
        named(run(["failed", "failed"], head="c" * 40)),
        named(run(["failed", "failed"], base="c" * 40)),
        named(left, inventory=left.plan.inventory.model_copy(update={"nodeids": ["different"]})),
    ):
        with pytest.raises(ValueError):
            evaluate(base, left, right)
    with pytest.raises(ValueError, match="budget"):
        evaluate(base, left, named(left), Policy(max_early_tests=-1))
    one = run(["failed"])
    with pytest.raises(ValueError, match="two attempts"):
        evaluate(run(["passed"], head=BASE), one, named(one))


def test_tied_recall_cannot_hide_lost_detection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "quote"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True
    )
    assert result.returncode == 1, result.stderr
    report = json.loads(result.stdout)
    score = report["comparison"]
    assert report["blocked_by"] == ["lost_detection"]
    assert report["control"]["recall"] == report["trial"]["recall"] == 2 / 3
    assert score["gained"] == ["test_quote.py::test_tax"]
    assert score["lost"] == ["test_quote.py::test_discount"]
    assert score["both"] == ["test_quote.py::test_shipping"]
    for side in ("trial", "control"):
        jobs = (root / side).glob("early-*.result.json")
        assert report[side]["early_job_ms"] == sum(
            json.loads(path.read_bytes())["elapsed_ms"] for path in jobs
        )
    args = [
        str(root / "base"),
        str(root / "control"),
        str(root / "trial"),
        "--base",
        report["baseline"]["commit"],
        "--commit",
        report["trial"]["commit"],
        "--max-early-tests",
        "2",
        "--require-stable",
        "--require-signal",
    ]
    (root / "trial" / "review.json").write_text("{}")
    main(args)
    replay = json.loads(capsys.readouterr().out)
    assert replay["status"] == "reported" and replay["comparison"] == score
    assert replay["test_file_evidence"] == "selection"
    assert report["test_file_evidence"] == "selection_and_git"
    for side in ("base", "control", "trial"):
        path = root / side / "full-1-1.receipt.json"
        receipt = path.read_bytes()
        path.unlink()
        with pytest.raises(SystemExit) as invalid:
            main(args)
        assert invalid.value.code == 2
        problem = json.loads(capsys.readouterr().out)
        assert problem["status"] == "invalid" and "comparison" not in problem
        path.write_bytes(receipt)
