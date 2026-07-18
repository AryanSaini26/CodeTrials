# pyright: reportUnknownMemberType=false
"""v4.4.1 readiness and commercial-validation hard stop."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.proof_sprint import (
    CommercialValidationFailureInput,
    commercial_state_order,
    commercial_validation_failure_reasons,
    commercial_validation_failure_template,
    evaluate_commercial_validation_failure,
)
from codetrials.release.v4_4_1 import (
    HUMAN_SECTIONS,
    TECHNICAL_SECTIONS,
    observed_commercial,
    overall_status,
    v4_4_1_readiness,
    v4_4_1_readiness_summary,
    write_readiness_reports,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def test_commercial_validation_failure_gate_requires_enough_interviews() -> None:
    template = commercial_validation_failure_template()
    assert template["qualified_interviews"] == 40
    assert tuple(cast("list[str]", template["reason_codes"])) == (
        commercial_validation_failure_reasons()
    )
    assert "commercial_validation_failed" in commercial_state_order()

    early = evaluate_commercial_validation_failure(
        CommercialValidationFailureInput(
            qualified_interviews=20,
            no_credible_payer_exists=True,
            no_paid_pilot_signature=True,
        )
    )
    assert early["failed"] is False
    assert early["decision"] == "continue_commercial_validation"

    failed = evaluate_commercial_validation_failure(
        CommercialValidationFailureInput(
            qualified_interviews=40,
            no_credible_payer_exists=True,
            no_paid_pilot_signature=True,
            pain_low_priority=True,
        )
    )
    assert failed["failed"] is True
    assert failed["decision"] == "commercial_validation_failed"
    assert failed["hard_stop"] is True


def test_commercial_validation_failure_rejects_private_fields() -> None:
    with pytest.raises(ValueError):
        CommercialValidationFailureInput.model_validate(
            {
                "qualified_interviews": 40,
                "no_credible_payer_exists": True,
                "email": "person@example.invalid",
            }
        ).to_public_dict()


def test_v441_readiness_reports_human_work_as_warnings() -> None:
    root = _repo_root()
    checks = v4_4_1_readiness(root)
    summary = v4_4_1_readiness_summary(checks)
    assert summary["fail"] == 0
    assert summary["warn"] >= len(HUMAN_SECTIONS)
    assert len([check for check in checks if check.name.startswith("technical:")]) >= len(
        TECHNICAL_SECTIONS
    )
    assert overall_status(checks, observed=None) == "technically_ready_human_work_required"


def test_v441_observed_commercial_statuses(tmp_path: Path) -> None:
    repo = create_repository(tmp_path / "repo")
    observed_dir = repo / ".codetrials" / "commercial" / "latest"
    observed_dir.mkdir(parents=True)
    observed_path = observed_dir / "observed-commercial.json"
    observed_path.write_text(
        json.dumps({"commercial_validation_failed": True}, indent=2),
        encoding="utf-8",
    )
    observed = observed_commercial(repo)
    assert observed is not None
    assert overall_status([], observed=observed) == "commercial_validation_failed"


def test_v441_readiness_writes_reports_and_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    root = _repo_root()
    checks = v4_4_1_readiness(root)
    directory = write_readiness_reports(root, checks)
    assert (directory / "v4.4.1-commercial-proof-readiness.json").is_file()
    assert (directory / "v4.4.1-commercial-proof-readiness.md").is_file()
    assert (directory / "v4.4.1-commercial-proof-readiness.html").is_file()

    monkeypatch.chdir(root)
    result = runner.invoke(app, ["v4.4.1", "readiness"])
    assert result.exit_code == 0, result.output
    assert "technically_ready_human_work_required" in result.output
    assert "first fifty-account target list" in result.output

    template = runner.invoke(app, ["commercial", "proof-sprint", "validation-failure-template"])
    assert template.exit_code == 0, template.output
    assert "forty_qualified_interviews_without_credible_payer" in template.output
