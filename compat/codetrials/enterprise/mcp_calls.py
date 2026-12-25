"""MCP request evaluation adapter (v2.3).

Normalizes an MCP-style tool call (from a fixture) into the Gateway call model and evaluates it with
the Gateway policy engine — reusing agent identity, tool registration, capability attestation,
context, and ``evaluate_call``. This is a thin adapter: no new decision logic. Safe calls are
allowed; secret-to-network calls are blocked; unattested tools require approval or block. Public-
safe: only categories, labels, decisions, and reason codes are emitted.
"""

from __future__ import annotations

from typing import cast

from codetrials.enterprise.common import make_id
from codetrials.gateway.agents import register_agent, verify_agent
from codetrials.gateway.attestation import attest_tool, verify_attestation
from codetrials.gateway.call import normalize_call
from codetrials.gateway.context import manual_context
from codetrials.gateway.policy import default_policy, evaluate_call
from codetrials.gateway.tools import register_tool


def evaluate_mcp_call(
    fixture: dict[str, object], *, policy: dict[str, object] | None = None
) -> dict[str, object]:
    """Evaluate an MCP-style call fixture through the Gateway. Returns a public-safe decision."""
    active_policy = policy if policy is not None else default_policy()

    agent = verify_agent(register_agent(str(fixture.get("agent", "unknown"))))

    tool_spec = cast("dict[str, object]", fixture.get("tool", {}) or {})
    tool = register_tool(tool_spec) if tool_spec else None

    # Attestation: a tool is attested only when it presents a valid signature *and* the fixture does
    # not explicitly withhold attestation.
    attestation_valid: bool | None = None
    if tool is not None:
        withheld = str(fixture.get("attestation", "")) in {"missing", "none", "withheld"}
        if withheld:
            attestation_valid = False
        else:
            attestation = attest_tool(tool)
            attestation_valid = bool(verify_attestation(attestation).get("verified"))

    context = manual_context(
        task_category=str(fixture.get("task_category", "coding")),
        risk_domain=str(fixture.get("risk_domain", "standard")),
        agent_trust_level="verified",
    )

    call = normalize_call(fixture)
    decision = evaluate_call(
        call, agent=agent, tool=tool, context=context,
        attestation_valid=attestation_valid, policy=active_policy)
    result = decision.to_dict()
    result["mcp_call_id"] = make_id("ctmcpcall", [fixture.get("agent"), call.permission_category])
    result["tool_category"] = call.tool_category
    result["attestation_valid"] = attestation_valid
    return result
