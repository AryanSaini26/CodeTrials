from codetrials.git.diff import DiffResult
from codetrials.results import Finding
from codetrials.risk import evaluate_findings
from codetrials.runtime import CommandResult
from codetrials.schemas import TaskConfig, VerificationConfig
from codetrials.schemas.suite import RiskPolicyConfig
from codetrials.score import calculate_score
from codetrials.verify import VerificationResult


def _passing_verification() -> VerificationResult:
    return VerificationResult(
        name="tests",
        required=True,
        weight=1,
        command=CommandResult(("test",), 0, 10, "", ""),
    )


def test_good_result_scores_an_a() -> None:
    task = TaskConfig(id="task", title="Task", prompt="Fix it")
    diff = DiffResult("patch", ("src/app.py",), 1, 1, 0)

    score = calculate_score(
        task=task,
        verifications=(_passing_verification(),),
        diff=diff,
        findings=(),
        duration_ms=100,
        timeout_seconds=60,
        artifacts_complete=True,
    )

    assert score.final_score > 99
    assert score.grade == "A"


def test_forbidden_path_is_blocking_and_forces_f_grade() -> None:
    task = TaskConfig(
        id="task",
        title="Task",
        prompt="Fix it",
        forbidden_globs=[".github/**"],
    )
    diff = DiffResult("patch", (".github/workflows/ci.yml",), 1, 0, 0)
    findings = evaluate_findings(
        task,
        diff,
        (_passing_verification(),),
        RiskPolicyConfig(block_on=["forbidden_path"]),
    )

    score = calculate_score(
        task=task,
        verifications=(_passing_verification(),),
        diff=diff,
        findings=findings,
        duration_ms=100,
        timeout_seconds=60,
        artifacts_complete=True,
    )

    assert findings[0].blocking
    assert score.grade == "F"


def test_failed_required_verification_creates_finding() -> None:
    task = TaskConfig(id="task", title="Task", prompt="Fix it")
    failed = VerificationResult(
        name="tests",
        required=True,
        weight=1,
        command=CommandResult(("test",), 1, 10, "", "failed"),
    )

    findings = evaluate_findings(
        task,
        DiffResult("patch", ("src/app.py",), 1, 0, 0),
        (failed,),
        RiskPolicyConfig(),
    )

    assert Finding(
        category="unverified_change",
        severity="high",
        message="One or more required checks did not verify the change.",
    ) in findings


def test_verification_weight_affects_score() -> None:
    passed = _passing_verification()
    failed = VerificationResult(
        name="lint",
        required=False,
        weight=3,
        command=CommandResult(("lint",), 1, 1, "", ""),
    )
    assert VerificationConfig(name="tests", command="test", weight=1).weight == 1
    task = TaskConfig(id="task", title="Task", prompt="Fix")
    score = calculate_score(
        task=task,
        verifications=(passed, failed),
        diff=DiffResult("patch", ("a.py",), 1, 0, 0),
        findings=(),
        duration_ms=1,
        timeout_seconds=60,
        artifacts_complete=True,
    )
    assert score.verification_score == 0.25

