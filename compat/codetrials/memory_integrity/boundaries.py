"""Machine-readable v5.1 memory-security honesty boundaries."""

from __future__ import annotations


def boundary_summary() -> dict[str, object]:
    return {
        "schema_version": "5.1",
        "establishes": [
            "recorded_integrity",
            "configured_origin_authenticity",
            "declared_provenance",
            "configured_authority",
            "temporal_validity",
            "recorded_action_influence",
        ],
        "does_not_establish": [
            "universal_truth",
            "semantic_correctness",
            "honesty_of_authentic_source",
            "complete_external_history",
            "deletion_of_unmanaged_copies",
        ],
        "deterministic_rules": [
            "similarity_is_not_authority",
            "summarization_cannot_elevate_authority",
            "repetition_is_not_independent_corroboration",
            "unknown_authority_fails_closed",
            "llm_cannot_override_verdict",
        ],
        "external_mutations_enabled": False,
        "production_writes_enabled": False,
        "raw_content_persistence_enabled": False,
        "privacy": (
            "public artifacts contain source-free hashes, categories, labels, states, and reasons"
        ),
    }
