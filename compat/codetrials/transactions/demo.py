"""Deterministic north-star transaction demos."""

from __future__ import annotations

from codetrials.transactions.chaos.scenarios import CHAOS_SCENARIOS

SCENARIOS = (
    "successful-commit",
    "duplicate-prevention",
    "unknown-outcome-reconciliation",
    "partial-release-failure-compensates",
    "irreversible-manual-recovery",
)


def run_transaction_demo(scenario: str) -> dict[str, object]:
    if scenario not in SCENARIOS:
        raise ValueError("unknown transaction demo scenario")
    states = {
        "successful-commit": ("committed", "transaction_outcome_receipt_verified"),
        "duplicate-prevention": ("duplicate_prevented", "original_result_reused"),
        "unknown-outcome-reconciliation": (
            "definitely_not_applied",
            "safe_retry_authorized",
        ),
        "partial-release-failure-compensates": (
            "compensated",
            "staged_release_reversed",
        ),
        "irreversible-manual-recovery": (
            "manual_recovery_required",
            "irreversible_effect_not_auto_compensated",
        ),
    }
    state, evidence = states[scenario]
    return {
        "schema_version": "4.9",
        "scenario": scenario,
        "status": "passed",
        "final_state": state,
        "evidence_category": evidence,
        "external_mutations": "disabled",
        "chaos_catalog_size": len(CHAOS_SCENARIOS),
    }

