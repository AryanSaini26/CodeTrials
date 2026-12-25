"""Hard product and execution boundaries for transaction features."""

from __future__ import annotations

EXTERNAL_MUTATIONS_DEFAULT = False
IRREVERSIBLE_FIXTURE_ACTIONS_SIMULATED = True
EXACTLY_ONCE_IS_PER_EFFECT = True
GLOBAL_ACID_CLAIM_ALLOWED = False

BOUNDARIES: tuple[str, ...] = (
    "external_mutation_disabled_by_default",
    "approved_plan_immutable",
    "uncertain_effect_reconciled_before_retry",
    "irreversible_effect_never_auto_compensated",
    "deterministic_replay_never_calls_llm",
    "exceptions_and_uncertainty_never_become_success",
    "public_artifacts_source_free",
    "exactly_once_claims_apply_per_effect_only",
)
