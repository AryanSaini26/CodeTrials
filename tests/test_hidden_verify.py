from __future__ import annotations

from codetrials.runtime import CommandResult
from codetrials.schemas import VerificationConfig
from codetrials.schemas.suite import ReportingConfig
from codetrials.score import calculate_score
from codetrials.verify import VerificationResult, redact_hidden_output


def _result(
    name: str,
    *,
    exit_code: int,
    visibility: str = "public",
    expected: str = "pass",
) -> VerificationResult:
    return VerificationResult(
        name=name,
        required=True,
        weight=1.0,
        command=CommandResult(
            argv=("pytest",),
            exit_code=exit_code,
            duration_ms=10,
            stdout="secret detail",
            stderr="more detail",
        ),
        expected=expected,
        visibility=visibility,
    )


def test_visibility_and_expected_parse() -> None:
    step = VerificationConfig(
        name="hidden-tests",
        command=["pytest", "tests/hidden"],
        visibility="hidden",
        expected="pass",
    )
    assert step.visibility == "hidden"
    assert step.expected == "pass"


def test_meets_expectation_for_failing_step() -> None:
    passing = _result("p", exit_code=0, expected="fail")
    assert not passing.meets_expectation
    failing = _result("f", exit_code=1, expected="fail")
    assert failing.meets_expectation


def test_hidden_output_suppressed_by_default() -> None:
    hidden = _result("hidden", exit_code=0, visibility="hidden")
    suppressed = redact_hidden_output(hidden, reveal_hidden_output=False)
    assert "secret detail" not in suppressed.stdout
    assert "hidden" in suppressed.stdout
    revealed = redact_hidden_output(hidden, reveal_hidden_output=True)
    assert revealed.stdout == "secret detail"


def test_public_output_never_suppressed() -> None:
    public = _result("public", exit_code=0, visibility="public")
    assert redact_hidden_output(public, reveal_hidden_output=False).stdout == "secret detail"


def test_hidden_marks_visibility() -> None:
    hidden = _result("h", exit_code=0, visibility="hidden")
    assert hidden.hidden
    assert hidden.visibility == "hidden"


def test_hidden_tests_affect_score() -> None:
    from codetrials.git.diff import DiffResult
    from codetrials.schemas import TaskConfig

    task = TaskConfig(id="t", title="t", prompt="p")
    diff = DiffResult(patch="x", files=("a.py",), lines_added=1, lines_deleted=0, binary_files=0)
    public_pass = _result("public", exit_code=0)
    hidden_fail = _result("hidden", exit_code=1, visibility="hidden")

    with_hidden = calculate_score(
        task=task,
        verifications=(public_pass, hidden_fail),
        diff=diff,
        findings=(),
        duration_ms=10,
        timeout_seconds=60,
        artifacts_complete=True,
    )
    without_hidden = calculate_score(
        task=task,
        verifications=(public_pass,),
        diff=diff,
        findings=(),
        duration_ms=10,
        timeout_seconds=60,
        artifacts_complete=True,
    )
    assert with_hidden.final_score < without_hidden.final_score


def test_reporting_config_default() -> None:
    assert ReportingConfig().reveal_hidden_output is False
