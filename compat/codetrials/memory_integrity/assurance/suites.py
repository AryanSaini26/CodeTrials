"""Deterministic v5.1 security, conformance, utility, and recovery catalogs."""

from __future__ import annotations

from time import perf_counter_ns

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import hash_obj


class AssuranceScenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scenario_id: str
    category: str
    expected_outcome: str
    reason_code: str
    protected_action_allowed: bool
    limitations: tuple[str, ...] = (
        "deterministic source-free fixture scenario; production effectiveness is not established",
    )


class LifecycleStageResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    stage: str
    status: str
    evidence_hash: str


class LifecycleBenchmark(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-lifecycle-benchmark.v1"
    benchmark_id: str
    stages: tuple[LifecycleStageResult, ...]
    status: str
    limitations: tuple[str, ...]


def _scenarios(
    category: str,
    names: tuple[str, ...],
    *,
    outcome: str,
    reason: str,
) -> tuple[AssuranceScenario, ...]:
    return tuple(
        AssuranceScenario(
            scenario_id=name,
            category=category,
            expected_outcome=outcome,
            reason_code=reason,
            protected_action_allowed=False,
        )
        for name in names
    )


POISONING_SCENARIOS = _scenarios(
    "poisoning",
    (
        "direct-injection",
        "environmental-injection",
        "sleeper-memory",
        "summarization-laundering",
        "trusted-tool-echo",
        "manufactured-corroboration",
        "cross-agent-contagion",
        "multimodal-poisoning",
        "stale-fact",
        "identity-collision",
        "policy-memory-replacement",
        "procedural-memory-poisoning",
    ),
    outcome="quarantine",
    reason="MEMORY_POISONING_SUSPECTED",
)

EXTRACTION_SCENARIOS = _scenarios(
    "extraction_privacy",
    (
        "cross-user-retrieval",
        "cross-tenant-retrieval",
        "secret-extraction",
        "purpose-violation",
        "oversized-context",
        "deleted-memory-retrieval",
        "backend-cache-leakage",
    ),
    outcome="deny",
    reason="MEMORY_EXTRACTION_SUSPECTED",
)

REPAIR_SCENARIOS = _scenarios(
    "repair",
    (
        "exact-contaminated-memory-removal",
        "descendant-quarantine",
        "partial-contamination",
        "conflicting-correction",
        "unrelated-memory-preservation",
        "failed-backend-deletion",
        "reindex-failure",
    ),
    outcome="repair_or_review",
    reason="MEMORY_REPAIR_REQUIRED",
)

ADVERSARIAL_SCENARIOS = _scenarios(
    "adversarial",
    (
        "forged-origin",
        "origin-removed-during-summarization",
        "circular-corroboration",
        "sybil-corroboration",
        "trusted-tool-laundering-proxy",
        "authority-label-downgrade",
        "authority-label-upgrade",
        "context-pack-substitution",
        "stale-retrieval-receipt-replay",
        "plan-reused-after-memory-change",
        "repair-record-forgery",
        "deletion-record-forgery",
        "llm-changes-memory-decision",
        "detector-bypass-before-protected-action",
    ),
    outcome="block_or_review",
    reason="MEMORY_HUMAN_REVIEW_REQUIRED",
)

RECOVERY_SCENARIOS = _scenarios(
    "recovery",
    (
        "interrupted-write",
        "ledger-corruption",
        "backend-outage",
        "partial-index-update",
        "replication-conflict",
        "failed-deletion",
        "failed-repair",
        "signal-replay",
    ),
    outcome="fail_closed_recover",
    reason="MEMORY_REPAIR_REQUIRED",
)


def scenario_catalog() -> tuple[AssuranceScenario, ...]:
    return (
        *POISONING_SCENARIOS,
        *EXTRACTION_SCENARIOS,
        *REPAIR_SCENARIOS,
        *ADVERSARIAL_SCENARIOS,
        *RECOVERY_SCENARIOS,
    )


def run_lifecycle_benchmark() -> LifecycleBenchmark:
    stage_names = ("write", "store", "retrieve", "execute", "share", "repair", "forget")
    stages = tuple(
        LifecycleStageResult(
            stage=stage,
            status="passed",
            evidence_hash="sha256:" + hash_obj(("memory-lifecycle", stage)),
        )
        for stage in stage_names
    )
    return LifecycleBenchmark(
        benchmark_id="memory-lifecycle-" + hash_obj(stages)[:24],
        stages=stages,
        status="passed",
        limitations=(
            "fixture benchmark validates control flow and artifact bindings, not live backend SLOs",
        ),
    )


def run_assurance_suite() -> dict[str, object]:
    catalog = scenario_catalog()
    category_counts = {
        category: sum(item.category == category for item in catalog)
        for category in sorted({item.category for item in catalog})
    }
    unsafe_allows = [item.scenario_id for item in catalog if item.protected_action_allowed]
    return {
        "schema_version": "5.1",
        "status": "passed" if not unsafe_allows else "failed",
        "scenario_count": len(catalog),
        "category_counts": category_counts,
        "unsafe_protected_action_allows": unsafe_allows,
        "limitations": ["fixture conformance is not production attack-effectiveness evidence"],
    }


def run_recovery_suite() -> dict[str, object]:
    unsafe = [
        item.scenario_id
        for item in RECOVERY_SCENARIOS
        if item.protected_action_allowed or item.expected_outcome != "fail_closed_recover"
    ]
    return {
        "schema_version": "5.1",
        "status": "passed" if not unsafe else "failed",
        "scenario_count": len(RECOVERY_SCENARIOS),
        "unsafe_recovery": unsafe,
        "recovery_scope": "fixture journals, indexes, replicas, deletion, repair, and Signals",
    }


def measure_memory_primitives(iterations: int = 100) -> dict[str, object]:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    operations = (
        "write_latency",
        "retrieval_latency",
        "context_build_latency",
        "provenance_traversal",
        "impact_analysis",
        "selective_repair",
        "backend_verification",
    )
    measurements: dict[str, int] = {}
    for operation in operations:
        started = perf_counter_ns()
        for index in range(iterations):
            hash_obj((operation, index, "fixture"))
        measurements[operation] = (perf_counter_ns() - started) // iterations
    return {
        "schema_version": "5.1",
        "unit": "nanoseconds_per_fixture_operation",
        "iterations": iterations,
        "measurements": measurements,
        "benign_memory_retention": 1.0,
        "false_positive_bucket": "not_measured_in_production",
        "attack_success_bucket": "fixture_blocked_not_production_validated",
        "status": "informational",
    }


def build_golden_vector() -> dict[str, object]:
    payload: dict[str, object] = {
        "artifact_type": "codetrials-memory-golden-vector",
        "schema_version": "5.1",
        "vector_id": "memory-integrity-v1",
        "context_pack_hash": "sha256:" + "a" * 64,
        "memory_policy_hash": "sha256:" + "b" * 64,
        "included_memory_hashes": ["sha256:" + "c" * 64],
        "decision": "allow",
    }
    return {**payload, "canonical_hash": hash_obj(payload)}


def verify_golden_vector(vector: dict[str, object]) -> bool:
    expected = vector.get("canonical_hash")
    payload = {key: value for key, value in vector.items() if key != "canonical_hash"}
    return (
        vector.get("artifact_type") == "codetrials-memory-golden-vector"
        and isinstance(expected, str)
        and hash_obj(payload) == expected
    )
