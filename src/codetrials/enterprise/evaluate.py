"""Enterprise event evaluation (v2.3).

Evaluates real-shaped GitHub / MCP / CI / secrets events through the Gateway vocabulary and an
enterprise policy profile, producing a single public-safe evaluation with a worst decision, per-
source sub-evaluations, and reason codes. Reuses the Gateway decision ranking and reason codes and
applies the policy ``mode`` (observe downgrades blocks to warnings). No source, logs, private data.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.common import find_forbidden_keys, make_id
from codetrials.enterprise.policy import apply_mode, gateway_policy_for
from codetrials.gateway.reasons import worst_decision


def _mcp_tool_decision(tool: dict[str, object]) -> dict[str, object]:
    decisions: list[str] = ["gateway_allow"]
    reasons: list[str] = []
    signature = str(tool.get("signature_status", "unknown"))
    auth = str(tool.get("auth_mode", "unknown"))
    category = str(tool.get("tool_category", "unknown"))
    flags = [str(f) for f in cast("list[object]", tool.get("flags", []))]

    if signature in {"missing", "invalid"}:
        decisions.append("gateway_signature_invalid")
        reasons.append("GATEWAY_TOOL_SIGNATURE_INVALID")
    if auth == "none":
        decisions.append("gateway_require_approval")
        reasons.append("GATEWAY_UNSAFE_PERMISSION")
    if "tool_poisoning_risk" in flags:
        decisions.append("gateway_quarantine_tool")
        reasons.append("GATEWAY_MCP_TOOL_POISONING_RISK")
    # An unsigned/unauthenticated network-capable tool is an exfiltration path — block data flow.
    if category in {"network", "cloud", "deployment", "unknown"} and (
            signature != "valid" or auth == "none"):
        decisions.append("gateway_dataflow_blocked")
        reasons.append("GATEWAY_SECRET_TO_NETWORK_BLOCKED")

    return {
        "decision": worst_decision(tuple(decisions)),
        "reason_codes": list(dict.fromkeys(reasons)),
        "tool_category": category,
    }


def _evaluate_mcp(mcp: dict[str, object]) -> dict[str, object]:
    tools = [cast("dict[str, object]", t) for t in cast("list[object]", mcp.get("tools", []))
             if isinstance(t, dict)]
    tool_decisions = [_mcp_tool_decision(t) for t in tools]
    decisions = tuple(str(d["decision"]) for d in tool_decisions)
    reasons: list[str] = []
    for tool_decision in tool_decisions:
        reasons.extend(str(r) for r in cast("list[object]", tool_decision["reason_codes"]))
    return {
        "source": "mcp",
        "worst_decision": worst_decision(decisions) if decisions else "gateway_allow",
        "reason_codes": list(dict.fromkeys(reasons)),
        "tool_count": len(tools),
    }


def _evaluate_ci(ci: dict[str, object]) -> dict[str, object]:
    from codetrials.enterprise.ci import evaluate_runs

    evaluation = evaluate_runs(ci)
    reasons: list[str] = []
    for item in cast("list[object]", evaluation.get("evaluations", [])):
        if isinstance(item, dict):
            reasons.extend(str(r) for r in cast(
                "list[object]", cast("dict[str, object]", item).get("reason_codes", [])))
    return {
        "source": "ci",
        "worst_decision": str(evaluation.get("worst_decision", "gateway_allow")),
        "reason_codes": list(dict.fromkeys(reasons)),
        "run_count": evaluation.get("run_count", 0),
    }


def _evaluate_github(github_agents: dict[str, object]) -> dict[str, object]:
    signal_counts = cast("dict[str, object]", github_agents.get("signal_counts", {}) or {})
    decisions: list[str] = ["gateway_allow"]
    reasons: list[str] = []
    unknown = signal_counts.get("unknown")
    ambiguous = signal_counts.get("ambiguous")
    if (isinstance(unknown, int) and unknown) or (isinstance(ambiguous, int) and ambiguous):
        decisions.append("gateway_warn")
        reasons.append("GATEWAY_AGENT_UNKNOWN")
    return {
        "source": "github",
        "worst_decision": worst_decision(tuple(decisions)),
        "reason_codes": list(dict.fromkeys(reasons)),
    }


def _evaluate_secrets(leases: list[dict[str, object]]) -> dict[str, object]:
    decisions: list[str] = ["gateway_allow"]
    reasons: list[str] = []
    for lease in leases:
        if str(lease.get("status")) == "credential_denied":
            decisions.append("gateway_block")
            reasons.extend(str(r) for r in cast("list[object]", lease.get("reason_codes", [])))
    return {
        "source": "secrets",
        "worst_decision": worst_decision(tuple(decisions)),
        "reason_codes": list(dict.fromkeys(reasons)),
    }


def evaluate_events(
    *,
    github_agents: dict[str, object] | None = None,
    mcp_inventory: dict[str, object] | None = None,
    ci_events: dict[str, object] | None = None,
    secret_leases: list[dict[str, object]] | None = None,
    policy: dict[str, object] | None = None,
) -> dict[str, object]:
    """Evaluate GitHub/MCP/CI/secrets events through the enterprise policy. Public-safe."""
    mode = str((policy or {}).get("mode", "enforce"))
    # gateway_policy_for is available for downstream call-level evaluation; the event evaluators use
    # rule-based Gateway decisions and the policy mode.
    gateway_policy_for(policy or {})

    sub_evaluations: list[dict[str, object]] = []
    if github_agents is not None:
        sub_evaluations.append(_evaluate_github(github_agents))
    if mcp_inventory is not None:
        sub_evaluations.append(_evaluate_mcp(mcp_inventory))
    if ci_events is not None:
        sub_evaluations.append(_evaluate_ci(ci_events))
    if secret_leases:
        sub_evaluations.append(_evaluate_secrets(secret_leases))

    raw_decisions = tuple(str(s["worst_decision"]) for s in sub_evaluations)
    raw_worst = worst_decision(raw_decisions) if raw_decisions else "gateway_allow"
    effective = apply_mode(raw_worst, mode)

    reason_codes: list[str] = []
    for sub in sub_evaluations:
        reason_codes.extend(str(r) for r in cast("list[object]", sub["reason_codes"]))

    from codetrials.enterprise.reasons import eval_state_for_decision

    return {
        "evaluation_id": make_id("ctenteval", [raw_decisions, mode]),
        "mode": mode,
        "worst_decision": effective,
        "raw_worst_decision": raw_worst,
        "enterprise_state": eval_state_for_decision(effective),
        "reason_codes": list(dict.fromkeys(reason_codes)),
        "sub_evaluations": sub_evaluations,
    }


def explain_evaluation(evaluation: dict[str, object]) -> str:
    subs = cast("list[object]", evaluation.get("sub_evaluations", []))
    parts: list[str] = []
    for sub_obj in subs:
        sub = cast("dict[str, object]", sub_obj)
        parts.append(f"{sub.get('source')}={sub.get('worst_decision')}")
    return (
        f"Evaluation {evaluation.get('evaluation_id')} ({evaluation.get('mode')} mode): "
        f"worst decision {evaluation.get('worst_decision')} "
        f"[state {evaluation.get('enterprise_state')}]. Sources: {', '.join(parts) or 'none'}."
    )


def evaluation_is_safe(evaluation: dict[str, object]) -> bool:
    return find_forbidden_keys(evaluation) == []
