"""Deterministic enterprise demo fixtures (v2.3).

Builds a complete, self-contained demo bundle for a scenario: synthetic GitHub agent activity, MCP
inventory, CI events, a fixture secrets provider, the resulting evaluation, an audit log, and a
signed proof — all offline, no external API. Public-safe by construction. Used by the demo pack and
pilot package to show the full loop end to end.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.audit_log import build_from_artifacts, render_jsonl
from codetrials.enterprise.common import find_forbidden_keys, make_id
from codetrials.enterprise.evaluate import evaluate_events
from codetrials.enterprise.policy import profile_policy, render_policy
from codetrials.enterprise.proof import build_proof, verify_proof
from codetrials.enterprise.secrets_provider import fixture_provider

DEMO_SCENARIOS: tuple[str, ...] = (
    "ai-agent-github-mcp-risk",
    "strict-policy-rollout",
)

_GITHUB_ACTIVITY: dict[str, object] = {
    "detection_id": "ctghdet_demo",
    "signal_counts": {"known": 2, "ambiguous": 1, "unknown": 0, "none": 3},
    "distinct_agent_identities": 2,
}
_RISKY_MCP: dict[str, object] = {
    "server_count": 2, "tool_count": 2,
    "risk_summary": {"medium": 1, "high": 1},
    "flag_summary": {"unsigned": 1, "unauthenticated": 1},
    "tools": [
        {"tool_category": "github", "signature_status": "valid", "auth_mode": "token", "flags": []},
        {"tool_category": "network", "signature_status": "valid", "auth_mode": "none",
         "flags": ["unauthenticated"]},
    ],
}
_CI_EVENTS: dict[str, object] = {
    "run_count": 2,
    "runs": [
        {"workflow_bucket": "ci", "conclusion": "success", "trigger": "pull_request",
         "actor_type": "bot", "agent_triggered": True, "workflow_file_changed": False},
        {"workflow_bucket": "deployment", "conclusion": "success", "trigger": "workflow_dispatch",
         "actor_type": "bot", "agent_triggered": True, "workflow_file_changed": False},
    ],
}


def _profile_for(scenario: str) -> str:
    return "strict-security" if scenario == "strict-policy-rollout" else "github-mcp-ci"


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a complete, deterministic demo fixture bundle for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")
    policy = profile_policy(_profile_for(scenario))
    evaluation = evaluate_events(
        github_agents=_GITHUB_ACTIVITY, mcp_inventory=_RISKY_MCP, ci_events=_CI_EVENTS,
        policy=policy)
    inventory = {
        "inventory_id": make_id("ctentinv", [scenario]),
        "coverage": "complete",
        "risk_bucket": "high",
        "assets": {"agent_identities": 2, "tools": 2, "mcp_servers": 2, "repos": 1,
                   "ci_workflows": 2, "secret_scopes": 6},
    }
    artifacts: dict[str, object] = {
        "enterprise-config.yaml": "version: '1.0'\n",
        "enterprise-inventory.json": inventory,
        "enterprise-policy.yaml": render_policy(policy),
        "evaluation.json": evaluation,
    }
    audit = render_jsonl(build_from_artifacts(artifacts))
    artifacts["audit-log.jsonl"] = audit
    proof = build_proof(artifacts)
    return {
        "fixture_id": make_id("ctentdemo", [scenario]),
        "scenario": scenario,
        "github_agent_activity": _GITHUB_ACTIVITY,
        "mcp_inventory": _RISKY_MCP,
        "ci_events": _CI_EVENTS,
        "secrets_provider": fixture_provider(),
        "enterprise_inventory": inventory,
        "evaluation": evaluation,
        "audit_log": audit,
        "expected_decision": evaluation["worst_decision"],
        "proof": proof.to_dict(),
        "proof_valid": verify_proof(proof),
    }


def demo_fixture_is_safe(fixture: dict[str, object]) -> bool:
    keys_to_check = ("github_agent_activity", "mcp_inventory", "ci_events", "secrets_provider",
                     "enterprise_inventory", "evaluation", "proof")
    return all(find_forbidden_keys(cast("dict[str, object]", fixture.get(key, {}))) == []
               for key in keys_to_check)
