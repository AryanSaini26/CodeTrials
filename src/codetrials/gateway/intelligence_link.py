"""Gateway Intelligence integration (Phase 24).

Contributes gateway outcomes to the Intelligence Network as aggregate-only buckets — never raw tool
input/output, traces, prompts, diffs, logs, paths, repo names, names, emails, or secrets. Also
builds gateway advisories and policy packs from the aggregated buckets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "agent_category_bucket",
    "tool_category_bucket",
    "server_category_bucket",
    "permission_bucket",
    "credential_scope_bucket",
    "data_label_bucket",
    "policy_decision_bucket",
    "gateway_decision_bucket",
    "quarantine_bucket",
    "kill_bucket",
    "approval_bucket",
    "incident_feedback_bucket",
    "risk_bucket",
)

_ALLOWED_STRING_VALUES: frozenset[str] = frozenset({
    "none", "unknown", "low", "medium", "high", "critical",
    "coding", "security", "release", "incident", "custom",
    "git", "github", "ci", "shell", "network", "database", "secrets", "cloud", "deployment", "mcp",
    "public", "repo_internal", "source_sensitive", "secret_like", "credential_like",
    "customer_sensitive", "production_sensitive", "payment_sensitive", "auth_sensitive",
    "incident_sensitive", "unknown_sensitive",
    "gateway_allow", "gateway_allow_with_redaction", "gateway_warn", "gateway_require_approval",
    "gateway_block", "gateway_quarantine_tool", "gateway_kill_session", "gateway_revoke_credential",
    "gateway_insufficient_context", "gateway_policy_missing", "gateway_attestation_required",
    "gateway_signature_invalid", "gateway_dataflow_blocked",
    "yes", "no",
})


def gateway_contribution_buckets(repo_root: Path) -> dict[str, object]:
    """Aggregate stored gateway artifacts into public-safe bucket tallies."""
    from codetrials.gateway.store import load_latest

    def _load(name: str) -> dict[str, object]:
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    agent = _load("agents.json")
    tool = _load("tools.json")
    call_decision = _load("call-decision.json")
    dataflow = _load("dataflow.json")
    quarantine = _load("quarantine.json")
    kill_event = _load("kill-event.json")

    return {
        "agent_category_bucket": str(agent.get("agent_category", "unknown")),
        "tool_category_bucket": str(tool.get("tool_category", "unknown")),
        "permission_bucket": str(call_decision.get("permission_category", "unknown")),
        "data_label_bucket": str(call_decision.get("input_label", "unknown_sensitive")),
        "gateway_decision_bucket": str(call_decision.get("decision", "unknown")),
        "dataflow_decision_bucket": str(dataflow.get("decision", "unknown")),
        "quarantine_bucket": "yes" if quarantine else "no",
        "kill_bucket": "yes" if kill_event else "no",
        "risk_bucket": str(call_decision.get("risk_bucket", "unknown")),
    }


def contribution_is_aggregate_only(buckets: dict[str, object]) -> bool:
    """True iff every leaf is an allowed bucket string or a non-negative integer count."""
    for value in buckets.values():
        if isinstance(value, dict):
            for count in cast("dict[str, object]", value).values():
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    return False
        elif isinstance(value, str):
            if value not in _ALLOWED_STRING_VALUES:
                return False
        else:
            return False
    return True


def build_gateway_advisories(buckets: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    if str(buckets.get("gateway_decision_bucket")) in {
            "gateway_dataflow_blocked", "gateway_block"}:
        advisories.append({
            "advisory_id": "gateway-blocked-flow",
            "category": "access_control",
            "severity": "high",
            "summary": "Tool calls in this class are frequently blocked; tighten data-flow rules "
                       "and require attestation before broadening access.",
        })
    if str(buckets.get("quarantine_bucket")) == "yes":
        advisories.append({
            "advisory_id": "gateway-tool-quarantine",
            "category": "supply_chain",
            "severity": "high",
            "summary": "Tools in this class were quarantined; require capability attestation and "
                       "metadata scanning before registration.",
        })
    if str(buckets.get("permission_bucket")) == "secret_read":
        advisories.append({
            "advisory_id": "gateway-secret-access",
            "category": "secrets",
            "severity": "critical",
            "summary": "Secret access recurs; require explicit approval and short-lived scoped "
                       "credentials.",
        })
    return advisories


def gateway_policy_pack(name: str = "gateway-policy") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_gateway_{name}",
        "type": "gateway",
        "name": name,
        "rules": [
            {"when": "data_label_bucket in (secret_like, credential_like)",
             "decision": "gateway_dataflow_blocked"},
            {"when": "gateway_decision_bucket=gateway_block", "decision": "gateway_block"},
            {"when": "quarantine_bucket=yes", "decision": "gateway_quarantine_tool"},
            {"when": "permission_bucket=secret_read", "decision": "gateway_require_approval"},
        ],
        "note": "Aggregate-derived gateway policy pack; buckets and decisions only.",
    }
