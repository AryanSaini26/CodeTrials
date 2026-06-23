import sys
from pathlib import Path

from codetrials.schemas import VerificationConfig
from codetrials.verify import VerificationEngine


def test_runs_required_and_optional_verifications(tmp_path: Path) -> None:
    steps = (
        VerificationConfig(
            name="pass",
            command=[sys.executable, "-c", "print('ok')"],
            required=True,
            weight=2,
        ),
        VerificationConfig(
            name="optional-failure",
            command=[sys.executable, "-c", "raise SystemExit(3)"],
            required=False,
        ),
    )

    results = VerificationEngine().run(steps, cwd=tmp_path, default_timeout_seconds=5)

    assert results[0].passed
    assert not results[1].passed
    assert results[1].command.exit_code == 3


def test_runs_one_verification_step_through_instrumentation_seam(tmp_path: Path) -> None:
    step = VerificationConfig(
        name="single",
        command=[sys.executable, "-c", "print('one')"],
    )

    result = VerificationEngine().run_step(
        step,
        cwd=tmp_path,
        default_timeout_seconds=5,
    )

    assert result.name == "single"
    assert result.passed
    assert result.command.stdout == "one\n"
