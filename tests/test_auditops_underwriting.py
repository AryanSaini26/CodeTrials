from __future__ import annotations

import pytest

from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.underwriting import (
    build_agent_exposure_profile,
    build_control_effectiveness_export,
    build_incident_near_miss_export,
    build_insurance_boundary_document,
    build_underwriting_evidence_package,
    verify_underwriting_evidence_package,
)


def test_insurance_boundary_is_explicit_and_source_free() -> None:
    boundary = build_insurance_boundary_document()

    assert any("does not price risk" in statement for statement in boundary.statements)
    assert any("verified technical facts" in statement for statement in boundary.statements)
    assert boundary.boundary_hash
    assert_auditops_public_artifact(boundary.to_public_dict(), source="boundary.json")


def test_exposure_and_control_effectiveness_exports_are_source_free() -> None:
    exposure = build_agent_exposure_profile(
        autonomy="bounded",
        authority="human_approved",
        data_sensitivity="hashed_only",
        tool_reach="limited",
    )
    control = build_control_effectiveness_export(
        tested_control="ctl-secrets",
        latest_result="passed_with_observations",
        evidence_freshness="current",
        open_finding=True,
        exception_present=False,
        limitation_categories=["fixture_limit"],
        material_change=True,
    )

    assert exposure.production_access == "none"
    assert control.open_finding is True
    assert control.material_change is True
    assert_auditops_public_artifact(control.to_public_dict(), source="control.json")


def test_incident_export_requires_approved_loss_estimate_category() -> None:
    with pytest.raises(ValueError, match="requires explicit approval"):
        build_incident_near_miss_export(
            incident_id="incident-fixture",
            event_category="near_miss",
            impact_category="no_customer_impact",
            near_miss=True,
            forensic_reference_hash="hash-forensic",
            loss_estimate_category="range_declared",
            loss_estimate_approved=False,
        )

    incident = build_incident_near_miss_export(
        incident_id="incident-fixture",
        event_category="near_miss",
        impact_category="no_customer_impact",
        near_miss=True,
        forensic_reference_hash="hash-forensic",
    )
    assert incident.loss_estimate_category is None
    assert incident.near_miss is True


def test_signed_underwriting_evidence_package_is_technical_facts_only() -> None:
    boundary = build_insurance_boundary_document()
    exposure = build_agent_exposure_profile()
    control = build_control_effectiveness_export(tested_control="ctl-secrets")
    incident = build_incident_near_miss_export(
        incident_id="incident-fixture",
        event_category="near_miss",
        impact_category="no_customer_impact",
        near_miss=True,
        forensic_reference_hash="hash-forensic",
    )

    package = build_underwriting_evidence_package(
        boundary=boundary,
        exposure_profile=exposure,
        controls=[control],
        incidents=[incident],
        technical_testing_record_hash="hash-record",
    )
    tampered = package.to_public_dict()
    tampered["technical_testing_record_hash"] = "tampered"

    assert package.decision_boundary == "technical facts only; no insurance decision"
    assert verify_underwriting_evidence_package(package) is True
    assert verify_underwriting_evidence_package(tampered) is False
    assert_auditops_public_artifact(package.to_public_dict(), source="underwriting.json")
