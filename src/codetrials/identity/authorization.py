"""Agent Authorization Envelope (Phase 7).

The core artifact: what an agent is authorized to do, at what scope, for how long, and under whose
delegation. Built from the registry, delegation chain, and optional linked artifacts. Source-free:
scope/time/approval buckets and hashes only — no raw task text, tool descriptions, prompts, paths,
repo names, URLs, identities, or secrets. Missing identity/delegation/scope fails clearly.
"""

from __future__ import annotations

from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj
from codetrials.identity.reasons import SCOPE_BUCKETS, TIME_WINDOW_BUCKETS

SCHEMA_VERSION = "1.0"

REQUIRED_FIELDS: tuple[str, ...] = (
    "agent_identity_hash",
    "delegation_hash",
    "task_scope_bucket",
    "tool_scope_bucket",
    "time_window_bucket",
)

_APPROVAL = ("approved", "pending", "missing", "revoked", "unknown")
_TASK_SCOPE = ("narrow", "moderate", "broad", "unbounded", "unknown")


def _scope(value: object) -> str:
    text = str(value)
    return text if text in SCOPE_BUCKETS else "unknown"


def _time_window(value: object) -> str:
    text = str(value)
    return text if text in TIME_WINDOW_BUCKETS else "unknown"


def _first(container: dict[str, object] | None, key: str) -> dict[str, object]:
    if isinstance(container, dict):
        items = container.get(key)
        if isinstance(items, list):
            seq = cast("list[object]", items)
            if seq and isinstance(seq[0], dict):
                return cast("dict[str, object]", seq[0])
    return {}


def _first_agent_hash(registry: dict[str, object] | None) -> str:
    return str(_first(registry, "agents").get("agent_identity_hash", "unknown"))


def _first_delegation_hash(chain: dict[str, object] | None) -> str:
    return str(_first(chain, "delegations").get("delegation_hash", "unknown"))


def _credential_scope(registry: dict[str, object] | None) -> str:
    return str(_first(registry, "agents").get("credential_scope_bucket", "unknown"))


def build_envelope(
    registry: dict[str, object] | None,
    chain: dict[str, object] | None,
    *,
    scopes: dict[str, object] | None = None,
    policy_profile: str = "default",
    linked: dict[str, list[str]] | None = None,
) -> dict[str, object]:
    """Build the authorization envelope from the registry, delegation chain, and scope inputs."""
    scope_input = scopes or {}
    linked_input = linked or {}
    envelope: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "agent_identity_hash": _first_agent_hash(registry),
        "delegation_hash": _first_delegation_hash(chain),
        "task_scope_bucket": (
            str(scope_input.get("task_scope"))
            if str(scope_input.get("task_scope")) in _TASK_SCOPE else "unknown"),
        "tool_scope_bucket": _scope(scope_input.get("tool_scope")),
        "mcp_scope_bucket": _scope(scope_input.get("mcp_scope")),
        "github_scope_bucket": _scope(scope_input.get("github_scope")),
        "ci_scope_bucket": _scope(scope_input.get("ci_scope")),
        "credential_scope_bucket": _credential_scope(registry),
        "data_scope_bucket": _scope(scope_input.get("data_scope")),
        "time_window_bucket": _time_window(scope_input.get("time_window")),
        "approval_status_bucket": (
            str(scope_input.get("approval"))
            if str(scope_input.get("approval")) in _APPROVAL else "unknown"),
        "policy_profile": policy_profile,
        "linked_change_hashes": sorted(str(h) for h in linked_input.get("change", [])),
        "linked_mcp_bom_hashes": sorted(str(h) for h in linked_input.get("mcp_bom", [])),
        "linked_gateway_decision_hashes": sorted(
            str(h) for h in linked_input.get("gateway", [])),
        "reason_codes": ["AUTHORIZATION_ENVELOPE_READY"],
    }
    envelope["authorization_envelope_hash"] = hash_obj(
        {k: v for k, v in envelope.items() if k != "reason_codes"})
    envelope["artifact_hash"] = envelope["authorization_envelope_hash"]
    if find_forbidden_keys(envelope):
        envelope["reason_codes"] = ["IDENTITY_PRIVACY_VIOLATION"]
    return envelope


def validate_envelope(envelope: object) -> dict[str, object]:
    if not isinstance(envelope, dict):
        return {"valid": False, "missing": list(REQUIRED_FIELDS), "forbidden": [],
                "state": "identity_invalid", "reason_code": "AUTHORIZATION_ENVELOPE_INVALID"}
    data = cast("dict[str, object]", envelope)
    missing = [f for f in REQUIRED_FIELDS if f not in data]
    unknown_required = [
        f for f in ("agent_identity_hash", "delegation_hash")
        if str(data.get(f, "unknown")) == "unknown"]
    forbidden = find_forbidden_keys(data)
    ok = not missing and not unknown_required and not forbidden
    return {
        "valid": ok,
        "missing": missing,
        "unknown_required": unknown_required,
        "forbidden": forbidden,
        "state": "identity_warn" if ok else "identity_invalid",
        "reason_code": (
            "AUTHORIZATION_ENVELOPE_READY" if ok else (
                "IDENTITY_PRIVACY_VIOLATION" if forbidden else "AUTHORIZATION_ENVELOPE_INVALID")),
    }


def explain_envelope(envelope: object) -> str:
    if not isinstance(envelope, dict):
        return "Authorization envelope: unknown."
    data = cast("dict[str, object]", envelope)
    return (
        f"Authorization envelope: task {data.get('task_scope_bucket', 'unknown')}, tool "
        f"{data.get('tool_scope_bucket', 'unknown')}, MCP "
        f"{data.get('mcp_scope_bucket', 'unknown')}, "
        f"time window {data.get('time_window_bucket', 'unknown')}, approval "
        f"{data.get('approval_status_bucket', 'unknown')}. "
        "Scope/time/approval buckets and hashes only — no task text, tools, paths, or identities."
    )
