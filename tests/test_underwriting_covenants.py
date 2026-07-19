from __future__ import annotations

from codetrials.underwriting import (
    adapt_contract_objectives_to_conditions,
    assert_underwriting_public_artifact,
    build_covenant_change_receipt,
    covenant_impact_recommendation,
    define_default_risk_control_conditions,
    evaluate_covenants,
    normalize_covenant_signal,
    verify_covenant_change_receipt,
)


def test_default_risk_control_conditions_cover_phase_8_catalog() -> None:
    conditions = define_default_risk_control_conditions()

    categories = {condition.condition_category for condition in conditions}
    assert categories == {
        "maintain_human_approval",
        "maintain_action_permit_enforcement",
        "maintain_evidence_freshness",
        "retest_quarterly",
        "retain_incident_logs",
        "restrict_data_categories",
        "maintain_key_rotation",
        "notify_authority_expansion",
        "notify_critical_dependency_change",
        "remediate_open_high_findings",
    }
    for condition in conditions:
        assert condition.required_evidence_categories
        assert_underwriting_public_artifact(condition.to_public_dict(), source="condition-test")


def test_contract_objectives_project_to_source_free_conditions() -> None:
    projections = adapt_contract_objectives_to_conditions(
        [
            {
                "objective_id": "objective-001",
                "condition_category": "maintain_key_rotation",
                "source_contract_hash": "sha256:contract-demo",
            },
            {
                "objective_id": "objective-002",
                "condition_category": "unknown-condition",
            },
        ]
    )

    assert len(projections) == 2
    assert projections[0].source_contract_hash == "sha256:contract-demo"
    assert projections[0].condition["condition_category"] == "maintain_key_rotation"
    assert projections[1].condition["condition_category"] == "maintain_evidence_freshness"
    assert_underwriting_public_artifact(projections[0].to_public_dict(), source="projection-test")


def test_v44_signals_normalize_and_drive_covenant_statuses() -> None:
    conditions = define_default_risk_control_conditions()
    signals = [
        normalize_covenant_signal(
            {
                "signal_id": "signal-human-approval",
                "signal_type": "objective_state",
                "signal_status": "ok",
                "affected_condition_categories": ["maintain_human_approval"],
                "source_hash": "sha256:signal-human",
            }
        ),
        normalize_covenant_signal(
            {
                "signal_id": "signal-key",
                "signal_type": "key_compromise",
                "signal_status": "critical",
                "source_hash": "sha256:signal-key",
            }
        ),
        normalize_covenant_signal(
            {
                "signal_id": "signal-testing",
                "signal_type": "testing_result",
                "signal_status": "warning",
                "affected_condition_categories": ["remediate_open_high_findings"],
                "source_hash": "sha256:signal-testing",
            }
        ),
        normalize_covenant_signal(
            {
                "signal_id": "signal-freshness",
                "signal_type": "evidence_freshness",
                "signal_status": "expired",
                "source_hash": "sha256:signal-freshness",
            }
        ),
    ]

    evaluation = evaluate_covenants(conditions=conditions, signals=signals)

    statuses = {
        item["condition_category"]: item["status"]
        for item in evaluation.statuses
        if isinstance(item["condition_category"], str)
    }
    assert statuses["maintain_human_approval"] == "satisfied"
    assert statuses["maintain_key_rotation"] == "breached"
    assert statuses["remediate_open_high_findings"] == "remediation_in_progress"
    assert statuses["maintain_evidence_freshness"] == "expired"
    assert evaluation.overall_status == "breached"
    assert "require_remediation" in evaluation.recommendations
    assert_underwriting_public_artifact(evaluation.to_public_dict(), source="evaluation-test")


def test_covenant_impact_recommendations_are_allowed() -> None:
    assert covenant_impact_recommendation("satisfied") == "no_change"
    assert covenant_impact_recommendation("at_risk") == "request_updated_evidence"
    assert covenant_impact_recommendation("breached") == "require_remediation"
    assert covenant_impact_recommendation("expired") == "renewal_review_required"
    assert covenant_impact_recommendation("exception_active") == "refer_to_underwriter"
    assert covenant_impact_recommendation("evidence_missing") == "request_updated_evidence"


def test_covenant_change_receipt_binds_event_condition_evidence_and_human_action() -> None:
    condition = define_default_risk_control_conditions()[0]
    receipt = build_covenant_change_receipt(
        event_id="event-authority-expanded",
        condition=condition,
        evidence_hashes=["sha256:evidence-a", "not-a-public-hash"],
        recommendation="refer_to_underwriter",
        human_action_category="review_queue_updated",
    )

    assert receipt.evidence_hashes == ["sha256:evidence-a"]
    assert receipt.no_policy_action_claim is True
    assert verify_covenant_change_receipt(receipt)
    assert not verify_covenant_change_receipt(receipt.model_copy(update={"signature": "sha256:x"}))
    assert_underwriting_public_artifact(receipt.to_public_dict(), source="receipt-test")
