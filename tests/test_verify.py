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

