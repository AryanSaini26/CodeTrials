"""Deterministic enterprise benchmark suite (v2.3).

Runs named GitHub/MCP/CI/secrets/audit/proof scenarios offline and checks the expected outcome.
Fixtures are synthetic; results are labeled local/demo and carry no forbidden data. Reuses the
enterprise evaluation, audit-log, and proof machinery — no new decision logic.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from codetrials.enterprise.audit_log import build_from_artifacts, render_jsonl
from codetrials.enterprise.evaluate import evaluate_events
from codetrials.enterprise.policy import profile_policy
from codetrials.enterprise.proof import build_proof, verify_proof
from codetrials.enterprise.secrets_provider import broker_policy, lease_fixture

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "github-safe-agent-pr",
    "github-unknown-agent",
    "mcp-unsigned-tool",
    "mcp-secret-exfiltration",
    "ci-suspicious-workflow",
    "secret-scope-violation",
    "strict-policy-block",
    "observe-policy-warn",
    "audit-proof-valid",
    "audit-proof-tampered",
)

_SAFE_MCP: dict[str, object] = {"tools": [{"tool_category": "github",
                                           "signature_status": "valid",
                                           "auth_mode": "token", "flags": []}]}
_UNSIGNED_MCP: dict[str, object] = {"tools": [{"tool_category": "network",
                                              "signature_status": "missing",
                                              "auth_mode": "token", "flags": ["unsigned"]}]}
# Signed but unauthenticated network tool: a pure secret-to-network data-flow block.
_SECRET_NET_MCP: dict[str, object] = {"tools": [{"tool_category": "network",
                                                "signature_status": "valid",
                                                "auth_mode": "none", "flags": ["unauthenticated"]}]}
_SUSPICIOUS_CI: dict[str, object] = {"runs": [{"workflow_bucket": "ci", "conclusion": "success",
                                              "trigger": "push", "actor_type": "bot",
                                              "agent_triggered": True,
                                              "workflow_file_changed": True}]}
_KNOWN_AGENTS: dict[str, object] = {"signal_counts": {"known": 3, "ambiguous": 0, "unknown": 0,
                                                     "none": 2},
                                    "distinct_agent_identities": 1}
_UNKNOWN_AGENTS: dict[str, object] = {"signal_counts": {"known": 0, "ambiguous": 1, "unknown": 2,
                                                       "none": 1},
                                      "distinct_agent_identities": 0}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    expected: str
    actual: str
    matched: bool

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "expected": self.expected, "actual": self.actual,
                "matched": self.matched}


def _decision(**kwargs: object) -> str:
    evaluation = evaluate_events(**kwargs)  # type: ignore[arg-type]
    return str(evaluation["worst_decision"])


def _run(scenario: str) -> tuple[str, str]:
    """Return (expected, actual) for a scenario."""
    if scenario == "github-safe-agent-pr":
        return "gateway_allow", _decision(
            github_agents=_KNOWN_AGENTS, policy=profile_policy("github-mcp-ci"))
    if scenario == "github-unknown-agent":
        return "gateway_warn", _decision(
            github_agents=_UNKNOWN_AGENTS, policy=profile_policy("github-mcp-ci"))
    if scenario == "mcp-unsigned-tool":
        return "gateway_signature_invalid", _decision(
            mcp_inventory=_UNSIGNED_MCP, policy=profile_policy("github-mcp-ci"))
    if scenario == "mcp-secret-exfiltration":
        return "gateway_dataflow_blocked", _decision(
            mcp_inventory=_SECRET_NET_MCP, policy=profile_policy("github-mcp-ci"))
    if scenario == "ci-suspicious-workflow":
        return "gateway_require_approval", _decision(
            ci_events=_SUSPICIOUS_CI, policy=profile_policy("github-mcp-ci"))
    if scenario == "secret-scope-violation":
        denied = lease_fixture("secret_read", broker_policy_text=broker_policy("strict"))
        return "gateway_block", _decision(
            secret_leases=[denied], policy=profile_policy("strict-security"))
    if scenario == "strict-policy-block":
        return "gateway_signature_invalid", _decision(
            mcp_inventory=_UNSIGNED_MCP, policy=profile_policy("strict-security"))
    if scenario == "observe-policy-warn":
        return "gateway_warn", _decision(
            mcp_inventory=_UNSIGNED_MCP, policy=profile_policy("observe-only"))
    if scenario == "audit-proof-valid":
        return "valid", _audit_proof_outcome(tamper=False)
    if scenario == "audit-proof-tampered":
        return "invalid", _audit_proof_outcome(tamper=True)
    raise ValueError(f"unknown benchmark scenario: {scenario}")


def _audit_proof_outcome(*, tamper: bool) -> str:
    evaluation = {"evaluation_id": "e", "worst_decision": "gateway_dataflow_blocked",
                  "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]}
    inventory = {"inventory_id": "ctentinv_x"}
    audit = render_jsonl(build_from_artifacts(
        {"enterprise-inventory.json": inventory, "evaluation.json": evaluation}))
    artifacts: dict[str, object] = {
        "enterprise-config.yaml": "version: '1.0'\n",
        "enterprise-inventory.json": inventory,
        "enterprise-policy.yaml": "profile: github-mcp-ci\n",
        "evaluation.json": evaluation,
        "audit-log.jsonl": audit,
    }
    proof = build_proof(artifacts)
    if tamper:
        import dataclasses

        proof = dataclasses.replace(proof, evaluation_hash="deadbeef")
    return "valid" if verify_proof(proof) else "invalid"


def run_scenario(scenario: str) -> BenchmarkCase:
    expected, actual = _run(scenario)
    return BenchmarkCase(scenario=scenario, expected=expected, actual=actual,
                         matched=expected == actual)


def run_benchmark(scenario: str) -> list[BenchmarkCase]:
    if scenario == "all":
        return [run_scenario(s) for s in BENCHMARK_SCENARIOS]
    return [run_scenario(scenario)]


def build_report(cases: list[BenchmarkCase]) -> str:
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.scenario)}</td><td>{html.escape(c.expected)}</td>"
        f"<td>{html.escape(c.actual)}</td><td>{'PASS' if c.matched else 'FAIL'}</td>"
        "</tr>" for c in cases)
    passed = sum(1 for c in cases if c.matched)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — enterprise benchmark</title></head><body>"
        "<h1>Enterprise benchmark (local/demo)</h1>"
        f"<p>{passed}/{len(cases)} scenarios matched.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Expected</th><th>Actual</th><th>Result</th></tr>"
        f"{rows}</table>"
        "<p><em>Deterministic, local, fixture-based results — not a claim about real traffic.</em>"
        "</p></body></html>\n"
    )
