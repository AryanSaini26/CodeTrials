# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportPrivateUsage=false
"""Batch 5: Assessment scope and connection planning."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance import connect as connect_mod
from codetrials.pilot_appliance import scope as scope_mod
from codetrials.pilot_appliance.common import sign_canonical
from codetrials.pilot_appliance.privacy import assert_pilot_public_artifact, find_raw_pilot_keys
from codetrials.pilot_appliance.reasons import REQUIRED_CONNECTORS

_REPO = Path(__file__).resolve().parents[1]


def test_default_scope_validates_and_builds() -> None:
    text = scope_mod.default_scope()
    result = scope_mod.validate_scope(text)
    assert result["valid"], result["errors"]
    scope = scope_mod.build_scope(scope_mod._load(text))
    assert scope["assessment_type"] == "ai_coding_agent_security_assessment"
    assert scope["assessment_hash"]
    assert_pilot_public_artifact(scope, source="assessment-scope.json")


def test_fixture_scope_present_and_valid() -> None:
    text = (_REPO / "fixtures/pilot_appliance/scope/assessment-scope.yaml").read_text()
    assert scope_mod.validate_scope(text)["valid"]


def test_invalid_scope_rejected() -> None:
    assert not scope_mod.validate_scope("assessment_type: wrong\nprivacy_profile: source_free\n")[
        "valid"]
    assert not scope_mod.validate_scope("::: not yaml")["valid"]
    assert not scope_mod.validate_scope({"assessment_type": "ai_coding_agent_security_assessment",
                                         "privacy_profile": "leaky"})["valid"]


def test_connection_plan_blocks_on_required_missing(tmp_path: Path) -> None:
    plan = connect_mod.build_connection_plan(tmp_path)
    assert plan["state"] == "assessment_blocked"
    assert plan["required_missing_count"] >= 1
    assert_pilot_public_artifact(plan, source="connection-plan.json")
    assert find_raw_pilot_keys(plan) == []


def test_connection_plan_ready_when_required_present(tmp_path: Path) -> None:
    for connector in REQUIRED_CONNECTORS:
        area = connect_mod._CONNECTOR_AREA[connector]
        latest = tmp_path / ".codetrials" / area / "latest"
        latest.mkdir(parents=True)
        body = {"proof_status": "valid"}
        signed = {**body, "proof_signature": sign_canonical(body)}
        (latest / "proof.json").write_text(json.dumps(signed), encoding="utf-8")
    plan = connect_mod.build_connection_plan(tmp_path)
    assert plan["state"] == "assessment_ready"
    assert plan["required_missing_count"] == 0


def test_connection_doctor_separates_blocking_advisory(tmp_path: Path) -> None:
    doctor = connect_mod.build_connection_doctor(tmp_path)
    assert doctor["blocking_count"] >= 1
    assert connect_mod.validate_connection_plan(
        connect_mod.build_connection_plan(tmp_path))["valid"]


def test_scope_limits_connectors(tmp_path: Path) -> None:
    scope = scope_mod.build_scope({"source_categories_enabled": ["github_app", "agent_identity",
                                                                 "control_tower"]})
    plan = connect_mod.build_connection_plan(tmp_path, scope)
    # Non-enabled optional connectors become optional_missing.
    statuses = {c["evidence_source_category"]: c["connection_status_bucket"]
                for c in plan["connectors"]}
    assert statuses["exposure"] == "optional_missing"


def test_explain_helpers() -> None:
    plan = connect_mod.build_connection_plan(_REPO)
    assert "Connection plan" in connect_mod.explain_connection_plan(plan)
    assert "Assessment scope" in scope_mod.explain_scope(scope_mod.default_scope())
