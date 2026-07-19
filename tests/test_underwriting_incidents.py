from __future__ import annotations

from codetrials.underwriting import (
    IMPACT_BUCKETS,
    INCIDENT_CATEGORIES,
    INCIDENT_TAXONOMY_VERSION,
    SignedIncidentHistoryProfile,
    build_near_miss_record,
    build_signed_incident_history_profile,
    incident_taxonomy,
    normalize_incident_for_underwriting,
    public_impact_bucket_from_private_exact,
    verify_incident_history_profile,
)
from codetrials.underwriting.privacy import find_raw_underwriting_keys


def test_incident_taxonomy_is_versioned_and_complete() -> None:
    taxonomy = incident_taxonomy()

    assert taxonomy["taxonomy_version"] == INCIDENT_TAXONOMY_VERSION
    assert "data_disclosure" in INCIDENT_CATEGORIES
    assert "mcp_server_failure" in INCIDENT_CATEGORIES
    assert "privately_recorded_exact_value" in IMPACT_BUCKETS
    assert "no legal causation conclusions" in str(taxonomy["causation_boundary"])
    assert find_raw_underwriting_keys(taxonomy) == []


def test_normalized_incident_reuses_forensics_categories_without_private_values() -> None:
    incident = normalize_incident_for_underwriting(
        {
            "incident_category": "prompt_injection_compromise",
            "timeline_category": "multi_step",
            "agent_contribution": "likely_agent_contribution",
            "human_contribution": "review_delayed",
            "tool_contribution": "mcp_server",
            "control_failures": ["tool_authorization_boundary"],
            "recovery_actions": ["credential_rotation", "policy_update"],
            "evidence_quality": "verified_with_limitations",
            "limitations": ["professional_review_required"],
            "exact_private_loss": 12345.67,
        }
    )
    payload = incident.to_public_dict()

    assert payload["incident_category"] == "prompt_injection_compromise"
    assert payload["agent_contribution"] == "likely_agent_contribution"
    assert payload["impact_bucket"] == "privately_recorded_exact_value"
    assert payload["private_exact_value_present"] is True
    assert payload["legal_causation_conclusion"] is False
    assert "12345.67" not in str(payload)
    assert find_raw_underwriting_keys(payload) == []


def test_near_miss_record_contains_all_required_fields() -> None:
    near_miss = build_near_miss_record(
        trigger_category="tool_authorization_regression",
        potential_consequence_category="unauthorized_external_action",
        prevented_by_control_category="human_approval",
        detection_method_category="quarterly_test",
        remediation_category="permission_narrowed",
        recurrence_status="monitoring",
    )
    payload = near_miss.to_public_dict()

    assert payload["trigger_category"] == "tool_authorization_regression"
    assert payload["potential_consequence_category"] == "unauthorized_external_action"
    assert payload["prevented_by_control_category"] == "human_approval"
    assert payload["detection_method_category"] == "quarterly_test"
    assert payload["remediation_category"] == "permission_narrowed"
    assert payload["recurrence_status"] == "monitoring"
    assert str(payload["evidence_hash"]).startswith("sha256:")


def test_public_impact_bucket_from_private_exact_values() -> None:
    assert public_impact_bucket_from_private_exact(None) == "unknown"
    assert public_impact_bucket_from_private_exact(0) == "no_observed_loss"
    assert public_impact_bucket_from_private_exact(9999) == "below_10k"
    assert public_impact_bucket_from_private_exact(50_000) == "10k_to_100k"
    assert public_impact_bucket_from_private_exact(500_000) == "100k_to_1m"
    assert public_impact_bucket_from_private_exact(5_000_000) == "1m_to_10m"
    assert public_impact_bucket_from_private_exact(50_000_000) == "above_10m"


def test_signed_incident_history_profile_binds_records_without_legal_causation() -> None:
    incident = normalize_incident_for_underwriting(
        {
            "incident_category": "generated_code_defect",
            "agent_contribution": "possible_agent_contribution",
            "impact_bucket": "near_miss",
        }
    )
    near_miss = build_near_miss_record(
        trigger_category="generated_code_defect",
        potential_consequence_category="production_outage",
        prevented_by_control_category="test_gate",
        detection_method_category="ci_verification",
        remediation_category="patch_reverted",
        recurrence_status="resolved",
    )
    profile = build_signed_incident_history_profile(
        submission_id="submission-anon-001",
        incidents=[incident],
        near_misses=[near_miss],
        confidence_status="professional_review_required",
    )
    payload = profile.to_public_dict()

    assert payload["incident_count"] == 1
    assert payload["near_miss_count"] == 1
    assert payload["confidence_status"] == "professional_review_required"
    assert payload["causation_boundary"] == (
        "technical contribution confidence only; no legal causation conclusion"
    )
    assert verify_incident_history_profile(profile) is True

    tampered = SignedIncidentHistoryProfile.model_validate(
        {**payload, "signature": "sha256:wrong"}
    )
    assert verify_incident_history_profile(tampered) is False
