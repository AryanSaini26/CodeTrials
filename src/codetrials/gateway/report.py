"""Gateway report (Phase 22).

Renders a polished report (HTML or Markdown) for security, platform, and engineering reviewers:
agent identities, tool inventory, attestation, permissions, policy, credential leases, call
decisions, data-flow analysis, approvals, quarantine/kill, incident feedback, limitations, and proof
verification. Buckets, categories, decisions, and hashes only.
"""

from __future__ import annotations

import html

from codetrials.gateway.pipeline import GatewayArtifacts
from codetrials.gateway.proof import GatewayProof, verify_gateway_proof

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "agent_identities",
    "tool_inventory",
    "mcp_server_inventory",
    "capability_attestation",
    "permission_analysis",
    "policy_summary",
    "credential_leases",
    "tool_call_decisions",
    "dataflow_analysis",
    "approval_summary",
    "quarantine_summary",
    "kill_switch_summary",
    "incident_feedback",
    "limitations",
    "proof_verification",
)

_LIMITATIONS = (
    "The Gateway is a policy/decision, fixture-credential, and evidence layer — not an identity "
    "provider, secrets manager, or full API gateway.",
    "Credentials are fixture leases: scope categories, TTL buckets, and hashes. Secret values are "
    "never generated, stored, or emitted.",
    "The proxy runs in fixture mode only; real tool access is never auto-granted, and quarantine/"
    "kill are confirm-gated.",
    "Every value is a category, bucket, label, decision, or hash — no source, prompts, secrets, or "
    "individual metrics. Demo data is synthetic and local.",
)


def _scope(artifacts: GatewayArtifacts) -> str:
    from typing import cast

    scope = artifacts.credential_plan.get("scope_categories", [])
    if not isinstance(scope, list):
        return ""
    return ", ".join(str(s) for s in cast("list[object]", scope))


def _proof_status(proof: GatewayProof | None) -> str:
    if proof is None:
        return "no proof generated"
    return "VALID" if verify_gateway_proof(proof) else "INVALID"


def _executive_summary(artifacts: GatewayArtifacts, proof: GatewayProof | None) -> str:
    return (
        f"Gateway decision: {artifacts.decision}. Agent trust "
        f"{artifacts.agent.get('trust_level')}; tool category "
        f"{artifacts.tool.get('tool_category')}; call permission "
        f"{artifacts.call_decision.get('permission_category')}; input label "
        f"{artifacts.call_decision.get('input_label')}. Proof: {_proof_status(proof)}."
    )


def build_report_markdown(
    artifacts: GatewayArtifacts, proof: GatewayProof | None = None
) -> str:
    lines = [
        "# CodeTrials Agent Access Gateway report", "", "## Executive summary", "",
        _executive_summary(artifacts, proof), "",
        "## Agent identity", "",
        f"- Provider: {artifacts.agent.get('provider')}",
        f"- Trust level: {artifacts.agent.get('trust_level')}",
        f"- Status: {artifacts.agent.get('status')}",
        "", "## Tool", "",
        f"- Category: {artifacts.tool.get('tool_category')}",
        f"- Auth mode: {artifacts.tool.get('auth_mode')}",
        f"- Signature: {artifacts.tool.get('signature_status')}",
        f"- Attestation verified: {artifacts.attestation_verification.get('verified')}",
        "", "## Call decision", "",
        f"- Permission: {artifacts.call_decision.get('permission_category')}",
        f"- Input label: {artifacts.call_decision.get('input_label')}",
        f"- Decision: {artifacts.call_decision.get('decision')}",
        f"- Risk: {artifacts.call_decision.get('risk_bucket')}",
        "", "## Data-flow analysis", "",
        f"- Decision: {artifacts.dataflow.get('decision', 'n/a')}",
        "", "## Credential lease", "",
        f"- Scope: {_scope(artifacts)}",
        f"- TTL: {artifacts.credential_plan.get('ttl_bucket')}",
        "", "## Enforcement", "",
        f"- Quarantine: {bool(artifacts.quarantine)}",
        f"- Kill event: {bool(artifacts.kill_event)}",
        f"- Incident risk increase: {artifacts.incident_feedback.get('risk_increase_bucket')}",
        "", "## Limitations", "",
    ]
    lines += [f"- {item}" for item in _LIMITATIONS]
    lines += ["", "## Proof verification", "", f"- Status: {_proof_status(proof)}",
              f"- Proof id: {proof.proof_id if proof else 'n/a'}", "",
              "Public-safe report generated from local, aggregate artifacts. No production data."]
    return "\n".join(lines) + "\n"


def build_report_html(
    artifacts: GatewayArtifacts, proof: GatewayProof | None = None
) -> str:
    def esc(value: object) -> str:
        return html.escape(str(value))

    limits = "".join(f"<li>{esc(item)}</li>" for item in _LIMITATIONS)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Agent Access Gateway report</title></head><body>"
        "<h1>CodeTrials Agent Access Gateway report</h1>"
        f"<h2>Executive summary</h2><p>{esc(_executive_summary(artifacts, proof))}</p>"
        "<h2>Decision</h2><table border='1' cellpadding='6'><tr><th>Field</th><th>Value</th></tr>"
        f"<tr><td>Agent trust</td><td>{esc(artifacts.agent.get('trust_level'))}</td></tr>"
        f"<tr><td>Tool category</td><td>{esc(artifacts.tool.get('tool_category'))}</td></tr>"
        f"<tr><td>Permission</td><td>{esc(artifacts.call_decision.get('permission_category'))}"
        "</td></tr>"
        f"<tr><td>Input label</td><td>{esc(artifacts.call_decision.get('input_label'))}</td></tr>"
        f"<tr><td>Gateway decision</td><td>{esc(artifacts.decision)}</td></tr>"
        f"<tr><td>Dataflow decision</td><td>{esc(artifacts.dataflow.get('decision', 'n/a'))}"
        "</td></tr>"
        f"<tr><td>Quarantine</td><td>{esc(bool(artifacts.quarantine))}</td></tr>"
        f"<tr><td>Kill event</td><td>{esc(bool(artifacts.kill_event))}</td></tr></table>"
        f"<h2>Limitations</h2><ul>{limits}</ul>"
        f"<h2>Proof verification</h2><p>Status: <strong>{esc(_proof_status(proof))}</strong></p>"
        "<p><em>Public-safe report from local artifacts. No secret values are ever shown.</em></p>"
        "</body></html>\n"
    )
