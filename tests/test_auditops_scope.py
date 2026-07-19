from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.capabilities import (
    CapabilityScope,
    assess_scope,
    evaluate_applicability,
    load_capability_scope,
    signed_scope_record,
)
from codetrials.auditops.engagements import create_engagement
from codetrials.auditops.frameworks import public_readiness_profile
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.cli import app


def test_engagement_record_is_source_free_and_hash_stable() -> None:
    first = create_engagement()
    second = create_engagement()

    assert first.status == "draft"
    assert first.engagement_hash() == second.engagement_hash()
    assert "issue_certifications" not in json.dumps(first.to_public_dict())
    assert_auditops_public_artifact(first.to_public_dict(), source="engagement.json")


def test_capability_scope_fixture_is_signed_versioned_and_source_free() -> None:
    fixture = Path("fixtures/auditops/capabilities/coding-agent.json")
    scope = load_capability_scope(fixture)
    record = signed_scope_record(scope)

    assert record["scope_hash"] == scope.scope_hash()
    assert record["scope_version"] == scope.scope_version
    assert record["signature_status"] == "fixture_dev_signed"
    assert record["signature_valid"] is True
    assert_auditops_public_artifact(record, source="capability-scope.json")


def test_scope_assessment_detects_missing_boundaries_and_unbounded_subagents() -> None:
    scope = CapabilityScope(
        scope_id="scope-risky-001",
        data_sensitivity="unknown",
        production_access=True,
        production_boundary_declared=False,
        financial_authority=True,
        human_oversight="none",
        sub_agent_creation=True,
        authority_boundary_declared=False,
        unknown_tool_categories=["opaque-tool"],
    )

    assessment = assess_scope(scope)

    assert assessment.completeness_status == "reviewer_required"
    assert assessment.risk_bucket == "critical"
    assert "AUDITOPS_INVALID_SCOPE" in assessment.reason_codes
    assert "AUDITOPS_REVIEWER_MISSING" in assessment.reason_codes


def test_public_readiness_profile_reuses_trustops_requirements() -> None:
    profile = public_readiness_profile()
    categories = {control.requirement_category for control in profile.controls}

    assert profile.framework_id == "agent-readiness-public"
    assert "secrets" in categories
    assert "mcp" in categories
    assert "generated_code" in categories
    assert profile.profile_hash


def test_applicability_evaluator_maps_capabilities_to_controls() -> None:
    scope = load_capability_scope(Path("fixtures/auditops/capabilities/coding-agent.json"))
    report = evaluate_applicability(scope)
    by_category = {control.requirement_category: control for control in report.controls}

    assert report.scope_hash == scope.scope_hash()
    assert by_category["secrets"].status == "applicable"
    assert by_category["mcp"].status == "applicable"
    assert by_category["a2a"].status == "not_applicable"
    assert by_category["generated_code"].status == "applicable"


def test_auditops_scope_cli_north_star_sequence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    fixture = Path("fixtures/auditops/capabilities/coding-agent.json").resolve()
    runner = CliRunner()

    engagement = runner.invoke(app, ["auditops", "engagement", "create"])
    assert engagement.exit_code == 0, engagement.output

    scope = runner.invoke(app, ["auditops", "capabilities", "scope", "--from", str(fixture)])
    assert scope.exit_code == 0, scope.output

    applicability = runner.invoke(app, ["auditops", "applicability", "evaluate"])
    assert applicability.exit_code == 0, applicability.output

    root = tmp_path / ".codetrials" / "auditops" / "latest"
    assert (root / "engagement.json").is_file()
    scope_payload = json.loads((root / "capability-scope.json").read_text(encoding="utf-8"))
    controls_payload = json.loads((root / "applicable-controls.json").read_text(encoding="utf-8"))
    assert scope_payload["signature_valid"] is True
    assert controls_payload["framework_id"] == "agent-readiness-public"


def test_auditops_cli_rejects_output_outside_managed_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "auditops",
            "engagement",
            "create",
            "--out",
            str(tmp_path / "outside.json"),
        ],
    )

    assert result.exit_code == 1
    assert "must stay under .codetrials/auditops" in result.output
