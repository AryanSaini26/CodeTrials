"""v4.8 scope boundary and feature gate.

Runtime attestation is an evidence and admission extension.  It is deliberately
not a TEE implementation, certificate authority, secret manager, or a claim
that an attested workload is free of vulnerabilities or unsafe model behavior.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

ATTESTATION_BOUNDARY: dict[str, object] = {
    "schema_version": "4.8",
    "product_question": (
        "Can the tested agent workload be bound to the workload requesting a protected action?"
    ),
    "may_do": [
        "verify_declared_provenance_and_runtime_measurements_against_configured_references",
        "bind_existing_passports_and_action_permits_to_a_verified_workload_identity",
        "evaluate_dry_run_secret_release_and_emit_source_free_execution_receipts",
        "detect_runtime_drift_and_request_existing_signal_and_permit_re_evaluation",
    ],
    "must_not_do": [
        "implement_or_claim_custom_hardware_or_confidential_computing_security",
        "issue_a_new_identity_standard_or_certificate_authority",
        "create_a_new_policy_engine_replay_ledger_or_secret_manager",
        "admit_an_action_when_attestation_verification_errors_or_evidence_is_unknown",
        "claim_absence_of_vulnerabilities_correct_business_logic_or_safe_model_output",
        "store_source_prompts_completions_logs_secrets_or_identifying_infrastructure_material",
    ],
    "trust_statement": (
        "Attestation verifies declared measurements and provenance under a configured trust "
        "policy; it does not establish security outside that declared boundary."
    ),
    "privacy": (
        "source-free runtime-attestation boundary; hashes, categories, and reason codes only"
    ),
}


class AttestationFeatureMapping(BaseModel):
    """Evidence that a proposed v4.8 capability belongs in the runtime pilot."""

    model_config = ConfigDict(extra="forbid")

    feature_id: str
    runtime_identity: bool = False
    provenance: bool = False
    attestation: bool = False
    reference_values: bool = False
    secret_release: bool = False
    execution_receipts: bool = False
    continuous_reattestation: bool = False
    pilot_blocker: str | None = None
    approval_status: Literal["unreviewed", "approved", "rejected"] = "unreviewed"

    @field_validator("feature_id")
    @classmethod
    def compact_public_id(cls, value: str) -> str:
        if not value or any(character.isspace() for character in value):
            raise ValueError("feature_id must be compact source-free text")
        return value


def evaluate_attestation_feature_mapping(mapping: AttestationFeatureMapping) -> dict[str, object]:
    """Fail closed unless a feature maps to runtime assurance and a real pilot blocker.

    A feature can cover one or several runtime-assurance dimensions, but cannot
    enter v4.8 solely because it is commercially adjacent or technically novel.
    """

    dimensions = {
        "runtime_identity": mapping.runtime_identity,
        "provenance": mapping.provenance,
        "attestation": mapping.attestation,
        "reference_values": mapping.reference_values,
        "secret_release": mapping.secret_release,
        "execution_receipts": mapping.execution_receipts,
        "continuous_reattestation": mapping.continuous_reattestation,
    }
    mapped_dimensions = sorted(name for name, enabled in dimensions.items() if enabled)
    allowed = (
        bool(mapped_dimensions)
        and bool(mapping.pilot_blocker)
        and mapping.approval_status == "approved"
    )
    return {
        "schema_version": "4.8",
        "feature_id": mapping.feature_id,
        "decision": "feature_allowed" if allowed else "deferred_by_scope",
        "mapped_dimensions": mapped_dimensions,
        "pilot_blocker": mapping.pilot_blocker or "unmapped",
        "approval_status": mapping.approval_status,
        "reason_codes": (
            ["ATTESTATION_FEATURE_ALLOWED"]
            if allowed
            else ["ATTESTATION_FEATURE_DEFERRED_BY_SCOPE"]
        ),
        "privacy": "source-free v4.8 feature gate; categories and reason codes only",
    }
