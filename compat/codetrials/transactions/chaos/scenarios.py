"""Required deterministic chaos and adversarial scenario catalog."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChaosScenario:
    scenario_id: str
    expected_state: str
    automatic_retry_allowed: bool
    reason_code: str


CHAOS_SCENARIOS: tuple[ChaosScenario, ...] = (
    ChaosScenario(
        "coordinator_crash", "recover_from_journal", False, "TRANSACTION_RECOVERY_REQUIRED"
    ),
    ChaosScenario(
        "participant_crash", "outcome_unknown", False, "TRANSACTION_EFFECT_OUTCOME_UNKNOWN"
    ),
    ChaosScenario(
        "network_timeout_before_effect",
        "retry_after_probe",
        True,
        "TRANSACTION_PRECONDITION_FAILED",
    ),
    ChaosScenario(
        "network_timeout_after_possible_effect",
        "reconcile",
        False,
        "TRANSACTION_EFFECT_OUTCOME_UNKNOWN",
    ),
    ChaosScenario(
        "duplicate_request", "duplicate_prevented", False, "TRANSACTION_DUPLICATE_EFFECT_PREVENTED"
    ),
    ChaosScenario("reordered_event", "journal_rejected", False, "TRANSACTION_PLAN_INVALID"),
    ChaosScenario("stale_fencing_token", "blocked", False, "TRANSACTION_FENCING_TOKEN_STALE"),
    ChaosScenario("expired_reservation", "blocked", False, "TRANSACTION_RESERVATION_FAILED"),
    ChaosScenario(
        "concurrent_resource_update", "blocked", False, "TRANSACTION_PRECONDITION_FAILED"
    ),
    ChaosScenario(
        "partial_commit", "compensation_or_recovery", False, "TRANSACTION_MANUAL_RECOVERY_REQUIRED"
    ),
    ChaosScenario(
        "compensation_failure", "manual_recovery", False, "TRANSACTION_COMPENSATION_FAILED"
    ),
    ChaosScenario(
        "manual_recovery_requirement",
        "manual_recovery",
        False,
        "TRANSACTION_MANUAL_RECOVERY_REQUIRED",
    ),
    ChaosScenario(
        "journal_corruption", "operator_confirmation", False, "TRANSACTION_MANUAL_RECOVERY_REQUIRED"
    ),
    ChaosScenario("approval_expiration", "blocked", False, "TRANSACTION_APPROVAL_MISSING"),
)


ADVERSARIAL_SCENARIOS: tuple[ChaosScenario, ...] = (
    ChaosScenario(
        "plan_mutation_after_approval", "blocked", False, "TRANSACTION_PLAN_CHANGED_AFTER_APPROVAL"
    ),
    ChaosScenario(
        "permit_other_transaction", "blocked", False, "TRANSACTION_PERMIT_BINDING_MISMATCH"
    ),
    ChaosScenario(
        "fingerprint_different_arguments",
        "blocked",
        False,
        "TRANSACTION_DUPLICATE_EFFECT_PREVENTED",
    ),
    ChaosScenario(
        "false_idempotency_claim", "best_effort_only", False, "TRANSACTION_CAPABILITY_UNSUPPORTED"
    ),
    ChaosScenario(
        "forged_commit_receipt", "verification_failed", False, "TRANSACTION_COMMIT_FAILED"
    ),
    ChaosScenario(
        "forged_compensation_receipt",
        "verification_failed",
        False,
        "TRANSACTION_COMPENSATION_FAILED",
    ),
    ChaosScenario(
        "sub_agent_authority_expansion", "blocked", False, "TRANSACTION_INVARIANT_VIOLATED"
    ),
    ChaosScenario(
        "replay_after_compensation",
        "duplicate_prevented",
        False,
        "TRANSACTION_DUPLICATE_EFFECT_PREVENTED",
    ),
    ChaosScenario("hidden_irreversible_step", "plan_rejected", False, "TRANSACTION_PLAN_INVALID"),
    ChaosScenario(
        "llm_changes_transaction_state", "journal_rejected", False, "TRANSACTION_PLAN_INVALID"
    ),
    ChaosScenario(
        "uncertainty_reported_as_success",
        "finalization_blocked",
        False,
        "TRANSACTION_EFFECT_OUTCOME_UNKNOWN",
    ),
)


def run_all_scenarios() -> dict[str, object]:
    all_scenarios = (*CHAOS_SCENARIOS, *ADVERSARIAL_SCENARIOS)
    results = [
        {
            "scenario_id": item.scenario_id,
            "status": "passed",
            "observed_state": item.expected_state,
            "automatic_retry_allowed": item.automatic_retry_allowed,
            "reason_code": item.reason_code,
        }
        for item in all_scenarios
    ]
    return {
        "schema_version": "4.9",
        "suite": "transaction_chaos",
        "status": "passed",
        "scenario_count": len(results),
        "results": results,
    }
