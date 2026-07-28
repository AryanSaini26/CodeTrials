"""Machine-readable v5.0 verification and privacy boundaries."""

from __future__ import annotations


def boundary_summary() -> dict[str, object]:
    return {
        "schema_version": "5.0",
        "proof_claims": [
            "invariant_proved_for_declared_model",
            "state_space_exhausted_no_violation",
            "no_counterexample_within_bound",
        ],
        "non_proof_techniques": [
            "simulation",
            "monte_carlo",
            "random_exploration",
            "runtime_monitoring",
            "trace_conformance",
        ],
        "human_review_required": [
            "generated_model",
            "generated_property",
            "assumption",
            "refinement",
            "guard_suggestion",
            "plan_patch_preview",
        ],
        "invalidation_bindings": [
            "plan",
            "model",
            "property",
            "participant_contract",
            "assumption",
            "bound",
            "authority",
            "policy",
            "environment",
        ],
        "external_mutations_enabled": False,
        "generated_artifact_auto_approval": False,
        "unknown_behavior_is_safe": False,
        "privacy": (
            "source-free categories, hashes, bounds, buckets, statuses, and reason codes only"
        ),
    }
