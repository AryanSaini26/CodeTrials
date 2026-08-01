"""Stable, machine-readable v5.1 Memory Integrity reason codes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MemoryReason:
    code: str
    category: str
    summary: str


_ROWS: tuple[tuple[str, str, str], ...] = (
    ("MEMORY_WORKSPACE_NOT_INITIALIZED", "workspace", "The managed workspace is absent."),
    ("MEMORY_PATH_ESCAPE", "workspace", "A path escapes the managed workspace."),
    ("MEMORY_SYMLINK_REJECTED", "workspace", "A managed path contains a symlink."),
    ("MEMORY_CLEAN_CONFIRMATION_REQUIRED", "workspace", "Deletion requires confirmation."),
    ("MEMORY_CLEAN_COMPLETED", "workspace", "The managed workspace was completely deleted."),
    ("MEMORY_PRIVATE_FIELD_REJECTED", "privacy", "A public artifact contains a private field."),
    ("MEMORY_SECRET_REJECTED", "privacy", "A public artifact contains secret-like data."),
    ("MEMORY_OBJECT_INVALID", "object", "The Memory Object does not satisfy schema v1."),
    ("MEMORY_ORIGIN_UNBOUND", "origin", "The object has no verified origin binding."),
    ("MEMORY_ORIGIN_UNKNOWN", "origin", "The origin category is unknown."),
    ("MEMORY_PROVENANCE_INCOMPLETE", "provenance", "Required provenance is incomplete."),
    ("MEMORY_DERIVATION_INVALID", "provenance", "A derivation edge is invalid."),
    ("MEMORY_LEDGER_INVALID", "provenance", "The event ledger does not verify."),
    ("MEMORY_SIGNATURE_INVALID", "integrity", "A required signature does not verify."),
    ("MEMORY_AUTHORITY_UNKNOWN", "authority", "Authority is unknown and fails closed."),
    ("MEMORY_AUTHORITY_LAUNDERING", "authority", "A derivation attempted authority elevation."),
    ("MEMORY_INFLUENCE_INSUFFICIENT", "authority", "Influence is below the required floor."),
    (
        "MEMORY_CORROBORATION_INSUFFICIENT",
        "authority",
        "Independent corroboration is insufficient.",
    ),
    ("MEMORY_SYBIL_CORROBORATION", "authority", "Corroboration sources share an origin group."),
    ("MEMORY_STALE", "temporal", "The memory is stale for this use."),
    ("MEMORY_NOT_YET_VALID", "temporal", "The memory is not yet valid."),
    ("MEMORY_EXPIRED", "temporal", "The memory validity interval has ended."),
    ("MEMORY_SUPERSEDED", "temporal", "A newer valid memory supersedes this object."),
    (
        "MEMORY_CONTRADICTION_UNRESOLVED",
        "temporal",
        "An authoritative contradiction is unresolved.",
    ),
    ("MEMORY_CAUSAL_CONFLICT", "causal", "Concurrent memory updates conflict."),
    ("MEMORY_CAUSAL_HISTORY_INCOMPLETE", "causal", "Required causal history is missing."),
    ("MEMORY_MERGE_REVIEW_REQUIRED", "causal", "A merge requires explicit review."),
    ("MEMORY_WRITE_DENIED", "write", "The write guard denied admission."),
    ("MEMORY_WRITE_QUARANTINED", "write", "The write was admitted only to quarantine."),
    ("MEMORY_SCOPE_MISMATCH", "policy", "Memory scope does not match the request."),
    ("MEMORY_PURPOSE_MISMATCH", "policy", "Memory purpose does not permit this use."),
    ("MEMORY_SENSITIVITY_MISMATCH", "policy", "Sensitivity policy denies this use."),
    ("MEMORY_TENANT_MISMATCH", "policy", "Tenant isolation denies this use."),
    ("MEMORY_RETRIEVAL_DENIED", "retrieval", "The retrieval guard denied the candidate."),
    ("MEMORY_CONTEXT_PACK_INVALID", "context", "The Context Pack does not verify."),
    ("MEMORY_CONTEXT_AUTHORITY_FLOOR", "context", "Context fails the required authority floor."),
    ("MEMORY_TRANSACTION_ABORTED", "transaction", "The memory transaction was aborted."),
    ("MEMORY_TRANSACTION_PARTIAL", "transaction", "Backend guarantees cannot prove atomic commit."),
    ("MEMORY_REPLICATION_CONFLICT", "sharing", "Replicas contain unresolved concurrent updates."),
    (
        "MEMORY_POISONING_SUSPECTED",
        "monitoring",
        "A poisoning signal requires quarantine or review.",
    ),
    (
        "MEMORY_EXTRACTION_SUSPECTED",
        "monitoring",
        "An extraction signal requires denial or review.",
    ),
    ("MEMORY_QUARANTINED", "repair", "The object and affected descendants were quarantined."),
    ("MEMORY_REPAIR_REQUIRED", "repair", "A selective repair is required."),
    ("MEMORY_PLAN_INVALIDATED", "influence", "An influenced plan was invalidated."),
    ("MEMORY_DELETION_INCOMPLETE", "forgetting", "Configured deletion could not be verified."),
    ("MEMORY_BACKEND_UNAVAILABLE", "backend", "The configured backend is unavailable."),
    ("MEMORY_BACKEND_UNSUPPORTED", "backend", "The backend lacks a required capability."),
    ("MEMORY_VERIFICATION_TIMEOUT", "verification", "Verification exceeded its time limit."),
    ("MEMORY_HUMAN_REVIEW_REQUIRED", "review", "Deterministic policy requires human review."),
)

REASONS = tuple(MemoryReason(*row) for row in _ROWS)


def all_reason_codes() -> tuple[str, ...]:
    return tuple(item.code for item in REASONS)


def reason_registry() -> tuple[dict[str, str], ...]:
    return tuple(
        {"code": item.code, "category": item.category, "summary": item.summary}
        for item in REASONS
    )
