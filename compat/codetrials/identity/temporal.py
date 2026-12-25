"""Source-free temporal validity analysis (Phase 9).

Checks whether an agent authorization is still valid in time: expired authorizations, stale agent
identities, orphaned agents (no valid delegator), and persistent-but-unbounded windows. Derived from
buckets on the registry, delegation chain, and envelope — no timestamps, dates, or identifiers.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

_VALIDITY = ("valid", "expired", "orphaned", "persistent", "unknown")


def _first(container: dict[str, object] | None, key: str) -> dict[str, object]:
    if isinstance(container, dict):
        items = container.get(key)
        if isinstance(items, list):
            seq = cast("list[object]", items)
            if seq and isinstance(seq[0], dict):
                return cast("dict[str, object]", seq[0])
    return {}


def check_validity(
    envelope: object,
    registry: dict[str, object] | None = None,
    chain: dict[str, object] | None = None,
) -> dict[str, object]:
    """Check temporal validity of an authorization from source-free buckets."""
    env = cast("dict[str, object]", envelope) if isinstance(envelope, dict) else {}
    agent = _first(registry, "agents")
    delegation = _first(chain, "delegations")

    reasons: list[str] = ["IDENTITY_TEMPORAL_VALIDITY_READY"]
    validity = "valid"

    time_window = str(env.get("time_window_bucket", "unknown"))
    approval = str(env.get("approval_status_bucket", "unknown"))
    last_seen = str(agent.get("last_seen_bucket", "unknown"))
    persistence = str(agent.get("persistence_bucket", "unknown"))
    delegator = str(delegation.get("delegator_category", "unknown"))
    delegation_approval = str(delegation.get("approval_status_bucket", "unknown"))

    if approval == "revoked":
        validity = "expired"
        reasons.append("IDENTITY_AUTH_EXPIRED")
    if last_seen in ("stale", "never"):
        validity = "expired" if validity == "expired" else "orphaned"
        reasons.append("IDENTITY_AGENT_STALE")
    if delegator in ("unknown", "") or delegation_approval in ("missing", "revoked"):
        validity = "orphaned"
        reasons.append("IDENTITY_AGENT_ORPHANED")
    if persistence == "persistent" and time_window == "unbounded":
        validity = "persistent" if validity == "valid" else validity
        reasons.append("IDENTITY_AUTH_EXPIRED")

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "validity_bucket": validity if validity in _VALIDITY else "unknown",
        "expired": "IDENTITY_AUTH_EXPIRED" in reasons,
        "stale": "IDENTITY_AGENT_STALE" in reasons,
        "orphaned": "IDENTITY_AGENT_ORPHANED" in reasons,
        "reason_codes": sorted(set(reasons)),
        "state": "identity_warn" if validity == "valid" else "identity_block",
        "reason_code": "IDENTITY_TEMPORAL_VALIDITY_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return result


def explain_validity(report: object) -> str:
    if not isinstance(report, dict):
        return "Temporal validity: unknown."
    data = cast("dict[str, object]", report)
    return (
        f"Temporal validity: {data.get('validity_bucket', 'unknown')} "
        f"(expired={data.get('expired', False)}, stale={data.get('stale', False)}, "
        f"orphaned={data.get('orphaned', False)}). "
        "Validity buckets only — no timestamps, dates, or identifiers."
    )
