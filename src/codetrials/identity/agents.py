"""Source-free agent identity registry (Phase 4).

Ingests an AI-coding-agent registry into a source-free form: hashes identities, maps to categories,
and buckets scopes/recency. Never stores real names, usernames, emails, provider account IDs, org or
repo names, URLs, or secrets — those are dropped, and any forbidden key fails validation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, make_id, sha
from codetrials.identity.reasons import (
    AGENT_CATEGORIES,
    OWNER_CATEGORIES,
    PROVIDER_CATEGORIES,
    RUNTIME_CATEGORIES,
    SCOPE_BUCKETS,
)

SCHEMA_VERSION = "1.0"

AGENT_FIELDS: tuple[str, ...] = (
    "agent_identity_hash",
    "agent_category",
    "provider_category",
    "runtime_category",
    "owner_category",
    "human_supervision_bucket",
    "persistence_bucket",
    "credential_scope_bucket",
    "last_seen_bucket",
    "attestation_status_bucket",
    "linked_session_hashes",
    "linked_artifact_hashes",
    "reason_codes",
)

_ENUMS: dict[str, tuple[str, ...]] = {
    "agent_category": AGENT_CATEGORIES,
    "provider_category": PROVIDER_CATEGORIES,
    "runtime_category": RUNTIME_CATEGORIES,
    "owner_category": OWNER_CATEGORIES,
    "credential_scope_bucket": SCOPE_BUCKETS,
}
_SUPERVISION = ("supervised", "semi_supervised", "autonomous", "unknown")
_PERSISTENCE = ("ephemeral", "session", "persistent", "unknown")
_LAST_SEEN = ("fresh", "recent", "stale", "never", "unknown")
_ATTESTATION = ("attested", "self_declared", "unattested", "unknown")


def _enum(value: object, field: str) -> str:
    text = str(value)
    return text if text in _ENUMS[field] else "unknown"


def _bucket(value: object, allowed: tuple[str, ...]) -> str:
    text = str(value)
    return text if text in allowed else "unknown"


def _hashes(value: object, prefix: str) -> list[str]:
    if isinstance(value, list):
        return sorted(sha(f"{prefix}:{item}") for item in cast("list[object]", value))
    return []


def _agent_entry(raw: object) -> dict[str, object]:
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    identity_key = str(data.get("agent_id", data.get("identity", hash_obj(data))))
    entry: dict[str, object] = {
        "agent_identity_hash": sha("agent:" + identity_key),
        "agent_category": _enum(data.get("agent_category", "unknown"), "agent_category"),
        "provider_category": _enum(data.get("provider", "unknown"), "provider_category"),
        "runtime_category": _enum(data.get("runtime", "unknown"), "runtime_category"),
        "owner_category": _enum(data.get("owner", "unknown"), "owner_category"),
        "human_supervision_bucket": _bucket(data.get("supervision", "unknown"), _SUPERVISION),
        "persistence_bucket": _bucket(data.get("persistence", "unknown"), _PERSISTENCE),
        "credential_scope_bucket": _enum(
            data.get("credential_scope", "unknown"), "credential_scope_bucket"),
        "last_seen_bucket": _bucket(data.get("last_seen", "unknown"), _LAST_SEEN),
        "attestation_status_bucket": _bucket(data.get("attestation", "unknown"), _ATTESTATION),
        "linked_session_hashes": _hashes(data.get("sessions"), "session"),
        "linked_artifact_hashes": _hashes(data.get("artifacts"), "artifact"),
        "reason_codes": ["IDENTITY_REGISTRY_READY"],
    }
    entry["artifact_hash"] = hash_obj(entry)
    return entry


def ingest_fixture(raw: object, *, now: datetime | None = None) -> dict[str, object]:
    """Ingest an agent registry fixture into source-free form."""
    agents_raw: list[object]
    if isinstance(raw, dict) and "agents" in raw:
        value = cast("dict[str, object]", raw).get("agents")
        agents_raw = list(cast("list[object]", value)) if isinstance(value, list) else []
    elif isinstance(raw, list):
        agents_raw = list(cast("list[object]", raw))
    else:
        agents_raw = [raw] if raw else []

    label = "local_demo"
    if isinstance(raw, dict):
        label = str(cast("dict[str, object]", raw).get("label", "local_demo"))

    entries = [_agent_entry(item) for item in agents_raw]
    # Deduplicate by identity hash.
    seen: set[str] = set()
    unique: list[dict[str, object]] = []
    duplicates = 0
    for entry in entries:
        key = str(entry["agent_identity_hash"])
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        unique.append(entry)
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": (now or datetime.now(UTC)).isoformat(),
        "label": label,
        "registry_id": make_id("ctidreg", hash_obj(unique)),
        "agent_count": len(unique),
        "duplicate_count": duplicates,
        "agents": unique,
        "state": "identity_warn",
        "reason_code": "IDENTITY_REGISTRY_READY",
    }


def normalize(registry: object) -> dict[str, object]:
    """Normalize an ingested registry (idempotent projection + category counts)."""
    data = cast("dict[str, object]", registry) if isinstance(registry, dict) else {}
    agents = cast("list[object]", data.get("agents", []))
    by_category: dict[str, int] = {}
    for agent in agents:
        if isinstance(agent, dict):
            cat = str(cast("dict[str, object]", agent).get("agent_category", "unknown"))
            by_category[cat] = by_category.get(cat, 0) + 1
    result = dict(data)
    result["by_agent_category"] = dict(sorted(by_category.items()))
    result["normalized"] = True
    result["reason_code"] = "IDENTITY_REGISTRY_READY"
    return result


def validate_registry(registry: object) -> dict[str, object]:
    if not isinstance(registry, dict):
        return {"valid": False, "forbidden": [], "state": "identity_invalid",
                "reason_code": "IDENTITY_REGISTRY_INVALID"}
    data = cast("dict[str, object]", registry)
    agents = data.get("agents")
    structural = isinstance(agents, list)
    forbidden = find_forbidden_keys(data)
    invalid_agents: list[int] = []
    if structural:
        for index, agent in enumerate(cast("list[object]", agents)):
            if isinstance(agent, dict):
                agent_data = cast("dict[str, object]", agent)
                for field, values in _ENUMS.items():
                    if field in agent_data and agent_data[field] not in values:
                        invalid_agents.append(index)
                        break
    ok = structural and not forbidden and not invalid_agents
    return {
        "valid": ok,
        "forbidden": forbidden,
        "invalid_agents": sorted(set(invalid_agents)),
        "agent_count": len(cast("list[object]", agents)) if structural else 0,
        "state": "identity_warn" if ok else "identity_invalid",
        "reason_code": (
            "IDENTITY_REGISTRY_READY" if ok else (
                "IDENTITY_PRIVACY_VIOLATION" if forbidden else "IDENTITY_REGISTRY_INVALID")),
    }


def explain_registry(registry: object) -> str:
    if not isinstance(registry, dict):
        return "Agent registry: unknown."
    data = cast("dict[str, object]", registry)
    return (
        f"Agent registry: {data.get('agent_count', 0)} source-free agent(s), "
        f"{data.get('duplicate_count', 0)} duplicate(s) dropped. "
        "Hashes, categories, and buckets only — no real names, usernames, emails, repo names, "
        "URLs, or secrets."
    )
