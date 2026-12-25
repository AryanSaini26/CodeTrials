"""Enterprise simulation (v2.3).

Runs deterministic, fixture-based simulations of AI-agent access risk before a real deployment.
Each scenario feeds synthetic GitHub/MCP/CI/secrets signals through :func:`evaluate_events` under a
policy profile and returns a **bucketed estimate** with explicit limitations — never a precise
prediction. Local-first and public-safe: buckets, decisions, and reason codes only.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.enterprise.common import find_forbidden_keys, make_id
from codetrials.enterprise.evaluate import evaluate_events
from codetrials.enterprise.policy import profile_policy
from codetrials.enterprise.secrets_provider import broker_policy, lease_fixture

SIMULATION_SCENARIOS: tuple[str, ...] = (
    "ai-agent-github-mcp-risk",
    "secret-exfiltration-attempt",
    "strict-policy-rollout",
    "observe-only-rollout",
    "ci-supply-chain-risk",
)

_LIMITATIONS = (
    "Bucketed estimate from synthetic fixtures — not a prediction of real traffic. Real decisions "
    "depend on the tools, agents, policies, and data actually present in your environment."
)

# Synthetic signals reused across scenarios.
_RISKY_MCP: dict[str, object] = {
    "tools": [
        {"tool_category": "github", "signature_status": "valid", "auth_mode": "token",
         "flags": []},
        {"tool_category": "network", "signature_status": "missing", "auth_mode": "token",
         "flags": ["unsigned"]},
    ]
}
_SAFE_MCP: dict[str, object] = {
    "tools": [
        {"tool_category": "github", "signature_status": "valid", "auth_mode": "token",
         "flags": []},
    ]
}
_SUSPICIOUS_CI: dict[str, object] = {
    "runs": [
        {"workflow_bucket": "ci", "conclusion": "success", "trigger": "push",
         "actor_type": "bot", "agent_triggered": True, "workflow_file_changed": True},
    ]
}
_AGENT_ACTIVITY: dict[str, object] = {
    "signal_counts": {"known": 2, "ambiguous": 1, "unknown": 1, "none": 3},
    "distinct_agent_identities": 2,
}


def _inputs_for(scenario: str) -> dict[str, object]:
    if scenario == "ai-agent-github-mcp-risk":
        return {"github_agents": _AGENT_ACTIVITY, "mcp_inventory": _RISKY_MCP,
                "policy": profile_policy("github-mcp-ci")}
    if scenario == "secret-exfiltration-attempt":
        denied = lease_fixture("secret_read", broker_policy_text=broker_policy("strict"))
        return {"mcp_inventory": _RISKY_MCP, "secret_leases": [denied],
                "policy": profile_policy("strict-security")}
    if scenario == "strict-policy-rollout":
        return {"mcp_inventory": _RISKY_MCP, "policy": profile_policy("strict-security")}
    if scenario == "observe-only-rollout":
        return {"mcp_inventory": _RISKY_MCP, "policy": profile_policy("observe-only")}
    if scenario == "ci-supply-chain-risk":
        return {"ci_events": _SUSPICIOUS_CI, "policy": profile_policy("github-mcp-ci")}
    raise ValueError(f"unknown simulation scenario: {scenario}")


def _risk_bucket(decision: str) -> str:
    from codetrials.gateway.reasons import decision_rank

    rank = decision_rank(decision)
    if rank >= 6:
        return "critical"
    if rank >= 4:
        return "high"
    if rank >= 2:
        return "medium"
    return "low"


def run_simulation(scenario: str) -> dict[str, object]:
    """Run a single simulation scenario and return a bucketed, public-safe estimate."""
    inputs = _inputs_for(scenario)
    evaluation = evaluate_events(
        github_agents=cast("dict[str, object] | None", inputs.get("github_agents")),
        mcp_inventory=cast("dict[str, object] | None", inputs.get("mcp_inventory")),
        ci_events=cast("dict[str, object] | None", inputs.get("ci_events")),
        secret_leases=cast("list[dict[str, object]] | None", inputs.get("secret_leases")),
        policy=cast("dict[str, object] | None", inputs.get("policy")),
    )
    decision = str(evaluation["worst_decision"])
    return {
        "simulation_id": make_id("ctentsim", [scenario, decision]),
        "scenario": scenario,
        "expected_decision": decision,
        "enterprise_state": evaluation["enterprise_state"],
        "risk_bucket": _risk_bucket(decision),
        "reason_codes": evaluation["reason_codes"],
        "sub_evaluations": evaluation["sub_evaluations"],
        "limitations": _LIMITATIONS,
    }


def build_report(simulation: dict[str, object]) -> str:
    reasons = ", ".join(str(r) for r in cast(
        "list[object]", simulation.get("reason_codes", []))) or "none"
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — enterprise simulation</title></head><body>"
        "<h1>Enterprise simulation (public-safe)</h1>"
        f"<p>Scenario: {html.escape(str(simulation.get('scenario')))}</p>"
        f"<p>Expected decision: {html.escape(str(simulation.get('expected_decision')))} · "
        f"Risk: {html.escape(str(simulation.get('risk_bucket')))}</p>"
        f"<p>Reason codes: {html.escape(reasons)}</p>"
        f"<p><em>{html.escape(str(simulation.get('limitations')))}</em></p>"
        "</body></html>\n"
    )


def simulation_is_safe(simulation: dict[str, object]) -> bool:
    return find_forbidden_keys(simulation) == []
