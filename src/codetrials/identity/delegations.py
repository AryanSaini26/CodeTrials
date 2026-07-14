"""Source-free delegation chain graph (Phase 6).

Models delegation chains — who or what delegated authority to an agent — as source-free hashes and
buckets. Recursive and overbroad delegation risks are represented as buckets. The DOT export uses
hashes/categories only. No real delegator names, task text, repo names, URLs, or secrets.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj, sha
from codetrials.identity.reasons import DELEGATION_TYPE_CATEGORIES, DELEGATOR_CATEGORIES

SCHEMA_VERSION = "1.0"

_TASK_SCOPE = ("narrow", "moderate", "broad", "unbounded", "unknown")
_DEPTH = ("single", "shallow", "deep", "unknown")
_APPROVAL = ("approved", "pending", "missing", "revoked", "unknown")
_RECURSIVE = ("none", "low", "medium", "high", "unknown")


def _enum(value: object, allowed: tuple[str, ...]) -> str:
    text = str(value)
    return text if text in allowed else "unknown"


def _depth_bucket(value: object) -> str:
    if isinstance(value, int):
        if value <= 1:
            return "single"
        if value <= 3:
            return "shallow"
        return "deep"
    return _enum(value, _DEPTH)


def _recursive_bucket(data: dict[str, object]) -> str:
    delegation_type = str(data.get("delegation_type", "unknown"))
    depth = data.get("depth")
    if delegation_type == "recursive":
        return "high"
    if isinstance(depth, int) and depth >= 4:
        return "high"
    if isinstance(depth, int) and depth >= 2:
        return "medium"
    explicit = str(data.get("recursive_delegation", "unknown"))
    return explicit if explicit in _RECURSIVE else "none"


def _delegation_entry(raw: object) -> dict[str, object]:
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    delegation_key = str(data.get("delegation_id", hash_obj(data)))
    delegate_key = str(data.get("delegate_agent", data.get("agent_id", "unknown")))
    entry: dict[str, object] = {
        "delegation_hash": sha("delegation:" + delegation_key),
        "delegator_category": _enum(data.get("delegator", "unknown"), DELEGATOR_CATEGORIES),
        "delegate_agent_hash": sha("agent:" + delegate_key),
        "task_scope_bucket": _enum(data.get("task_scope", "unknown"), _TASK_SCOPE),
        "delegation_depth_bucket": _depth_bucket(data.get("depth", data.get("delegation_depth"))),
        "delegation_type_category": _enum(
            data.get("delegation_type", "unknown"), DELEGATION_TYPE_CATEGORIES),
        "approval_status_bucket": _enum(data.get("approval", "unknown"), _APPROVAL),
        "recursive_delegation_bucket": _recursive_bucket(data),
        "reason_codes": [],
    }
    parent = data.get("parent_agent")
    if parent is not None:
        entry["parent_agent_hash"] = sha("agent:" + str(parent))
    reasons: list[str] = ["DELEGATION_CHAIN_READY"]
    if entry["recursive_delegation_bucket"] in ("medium", "high"):
        reasons.append("IDENTITY_RECURSIVE_DELEGATION_RISK")
    if entry["task_scope_bucket"] in ("broad", "unbounded"):
        reasons.append("IDENTITY_DELEGATION_OVERBROAD")
    entry["reason_codes"] = reasons
    entry["artifact_hash"] = hash_obj(entry)
    return entry


def ingest_fixture(raw: object) -> dict[str, object]:
    delegations_raw: list[object]
    if isinstance(raw, dict) and "delegations" in raw:
        value = cast("dict[str, object]", raw).get("delegations")
        delegations_raw = list(cast("list[object]", value)) if isinstance(value, list) else []
    elif isinstance(raw, list):
        delegations_raw = list(cast("list[object]", raw))
    else:
        delegations_raw = [raw] if raw else []

    entries = [_delegation_entry(item) for item in delegations_raw]
    recursive = sum(1 for e in entries if e["recursive_delegation_bucket"] in ("medium", "high"))
    overbroad = sum(1 for e in entries if e["task_scope_bucket"] in ("broad", "unbounded"))
    return {
        "schema_version": SCHEMA_VERSION,
        "delegation_count": len(entries),
        "recursive_risk_count": recursive,
        "overbroad_count": overbroad,
        "delegations": entries,
        "state": "identity_warn",
        "reason_code": "DELEGATION_CHAIN_READY",
    }


def validate_chain(chain: object) -> dict[str, object]:
    if not isinstance(chain, dict):
        return {"valid": False, "forbidden": [], "state": "identity_invalid",
                "reason_code": "DELEGATION_CHAIN_INVALID"}
    data = cast("dict[str, object]", chain)
    structural = isinstance(data.get("delegations"), list)
    forbidden = find_forbidden_keys(data)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "state": "identity_warn" if ok else "identity_invalid",
        "reason_code": (
            "DELEGATION_CHAIN_READY" if ok else (
                "IDENTITY_PRIVACY_VIOLATION" if forbidden else "DELEGATION_CHAIN_INVALID")),
    }


def to_dot(chain: object) -> str:
    """Export the delegation chain as a source-free Graphviz DOT (hashes/categories only)."""
    data = cast("dict[str, object]", chain) if isinstance(chain, dict) else {}
    lines = ["digraph delegation_chain {", "  rankdir=LR;", '  node [shape=box];']
    for entry in cast("list[object]", data.get("delegations", [])):
        if not isinstance(entry, dict):
            continue
        e = cast("dict[str, object]", entry)
        delegator = str(e.get("delegator_category", "unknown"))
        agent = str(e.get("delegate_agent_hash", ""))[:12]
        approval = str(e.get("approval_status_bucket", "unknown"))
        lines.append(f'  "{delegator}" -> "{agent}" [label="{approval}"];')
        parent = e.get("parent_agent_hash")
        if parent:
            lines.append(f'  "{str(parent)[:12]}" -> "{agent}";')
    lines.append("}")
    return "\n".join(lines) + "\n"


def explain_chain(chain: object) -> str:
    if not isinstance(chain, dict):
        return "Delegation chain: unknown."
    data = cast("dict[str, object]", chain)
    return (
        f"Delegation chain: {data.get('delegation_count', 0)} delegation(s), "
        f"{data.get('recursive_risk_count', 0)} recursive-risk, "
        f"{data.get('overbroad_count', 0)} overbroad. "
        "Hashes and buckets only — no delegator names, task text, repo names, or URLs."
    )
