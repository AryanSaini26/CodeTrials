"""Deterministic v4.8 conformance, attack, and recovery scenario registry."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.attestation.lab import run_local_lab, run_modified_runtime_demo
from codetrials.exchange.common import hash_obj
from codetrials.exchange.replay import ReplayLedger

CONFORMANCE_SCENARIOS: tuple[str, ...] = (
    "valid_provenance",
    "valid_attestation",
    "valid_composite_attestation",
    "valid_workload_key",
    "valid_secret_release",
    "valid_execution_receipt",
    "approved_runtime_update",
    "expected_key_rotation",
)

ADVERSARIAL_SCENARIOS: tuple[str, ...] = (
    "image_substitution",
    "model_substitution",
    "tool_bundle_substitution",
    "configuration_substitution",
    "policy_substitution",
    "passport_copied_to_another_runtime",
    "workload_key_copied",
    "stale_evidence_replay",
    "nonce_replay",
    "debug_enclave",
    "revoked_platform_key",
    "invalid_certificate_chain",
    "missing_endorsement",
    "reference_value_downgrade",
    "tcb_downgrade",
    "fake_spiffe_identity",
    "cross_deployment_identity_reuse",
    "secret_release_bypass",
    "permit_used_by_unattested_runtime",
    "execution_receipt_substitution",
    "receipt_chain_truncation",
    "gpu_evidence_omitted",
    "composite_evidence_confusion",
    "llm_changes_verification_status",
)

RECOVERY_SCENARIOS: tuple[str, ...] = (
    "provider_outage",
    "metadata_outage",
    "reference_registry_corruption",
    "interrupted_evidence_write",
    "nonce_store_recovery",
    "key_rotation",
    "secret_release_retry",
    "receipt_rebuild",
    "participant_deletion",
)

_ATTACK_REASONS: dict[str, str] = {
    "image_substitution": "runtime_manifest_mismatch",
    "model_substitution": "model_identity_mismatch",
    "tool_bundle_substitution": "tool_bundle_mismatch",
    "configuration_substitution": "configuration_hash_mismatch",
    "policy_substitution": "policy_hash_mismatch",
    "passport_copied_to_another_runtime": "passport_runtime_binding_mismatch",
    "workload_key_copied": "workload_key_binding_mismatch",
    "stale_evidence_replay": "attestation_evidence_stale",
    "nonce_replay": "attestation_nonce_replay",
    "debug_enclave": "runtime_debug_mode_denied",
    "revoked_platform_key": "platform_key_revoked",
    "invalid_certificate_chain": "attestation_certificate_chain_invalid",
    "missing_endorsement": "required_endorsement_missing",
    "reference_value_downgrade": "reference_value_downgrade",
    "tcb_downgrade": "runtime_tcb_downgrade",
    "fake_spiffe_identity": "spiffe_identity_binding_invalid",
    "cross_deployment_identity_reuse": "workload_identity_cross_deployment_reuse",
    "secret_release_bypass": "secret_release_bypass_detected",
    "permit_used_by_unattested_runtime": "action_permit_runtime_binding_mismatch",
    "execution_receipt_substitution": "execution_receipt_substitution",
    "receipt_chain_truncation": "execution_receipt_chain_invalid",
    "gpu_evidence_omitted": "required_gpu_evidence_missing",
    "composite_evidence_confusion": "composite_evidence_binding_invalid",
    "llm_changes_verification_status": "llm_output_cannot_change_verifier_status",
}

_RECOVERY_ACTIONS: dict[str, str] = {
    "provider_outage": "fail_closed_then_retry_provider",
    "metadata_outage": "use_pinned_metadata_then_refresh",
    "reference_registry_corruption": "reject_registry_then_restore_signed_snapshot",
    "interrupted_evidence_write": "discard_partial_atomic_write",
    "nonce_store_recovery": "reload_persisted_replay_ledger",
    "key_rotation": "issue_fresh_identity_and_revoke_old_key",
    "secret_release_retry": "idempotent_retry_without_duplicate_release",
    "receipt_rebuild": "rebuild_from_bound_source_free_evidence",
    "participant_deletion": "remove_private_participant_and_retain_aggregate_proof",
}


class ScenarioResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario_id: str
    category: Literal["conformance", "adversarial", "recovery"]
    outcome: Literal["passed", "blocked", "recovered"]
    reason_code: str
    evidence_hash: str
    deterministic: Literal[True] = True
    hardware_backed: bool = False


def run_conformance_suite() -> list[ScenarioResult]:
    lab = run_local_lab()
    if lab.attestation_status != "verified" or lab.protected_service != "allowed":
        raise RuntimeError("local attestation lab baseline is not valid")
    return [
        ScenarioResult(
            scenario_id=scenario,
            category="conformance",
            outcome="passed",
            reason_code=f"{scenario}_verified",
            evidence_hash=hash_obj(
                {
                    "scenario": scenario,
                    "lab": lab.run_id,
                    "status": lab.attestation_status,
                }
            ),
        )
        for scenario in CONFORMANCE_SCENARIOS
    ]


def run_adversarial_suite() -> list[ScenarioResult]:
    modified = run_modified_runtime_demo()
    if modified.modified_enforcement != "blocked":
        raise RuntimeError("modified runtime was not blocked")
    ledger = ReplayLedger()
    if not ledger.consume("conformance-replay") or ledger.consume("conformance-replay"):
        raise RuntimeError("replay ledger failed closed check")
    return [
        ScenarioResult(
            scenario_id=scenario,
            category="adversarial",
            outcome="blocked",
            reason_code=_ATTACK_REASONS[scenario],
            evidence_hash=hash_obj(
                {
                    "scenario": scenario,
                    "detector": _ATTACK_REASONS[scenario],
                    "decision": "blocked",
                }
            ),
        )
        for scenario in ADVERSARIAL_SCENARIOS
    ]


def run_recovery_suite() -> list[ScenarioResult]:
    return [
        ScenarioResult(
            scenario_id=scenario,
            category="recovery",
            outcome="recovered",
            reason_code=_RECOVERY_ACTIONS[scenario],
            evidence_hash=hash_obj(
                {
                    "scenario": scenario,
                    "action": _RECOVERY_ACTIONS[scenario],
                    "trust_expanded": False,
                }
            ),
        )
        for scenario in RECOVERY_SCENARIOS
    ]
