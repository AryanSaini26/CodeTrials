"""Buyer-ready enterprise report (v2.3).

Renders an executive/security report from the stored enterprise artifacts into HTML or Markdown.
Sixteen sections cover integration status, inventory, per-source risk, policy evaluation, blocked
and approval-required actions, audit summary, recommendations, deployment options, limitations, and
proof verification. Public-safe: buckets, counts, decisions, reason codes, hashes, signatures only.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.enterprise.common import find_forbidden_keys

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "integration_status",
    "agent_inventory",
    "tool_inventory",
    "github_activity",
    "mcp_risk",
    "ci_risk",
    "secret_broker_summary",
    "policy_evaluation",
    "blocked_actions",
    "approval_required_actions",
    "audit_summary",
    "recommended_next_steps",
    "deployment_options",
    "limitations",
    "proof_verification",
)

_LIMITATIONS = (
    "Local-first, fixture-based evaluation. Findings reflect the artifacts present in this "
    "deployment, not a guarantee of full security coverage or compliance certification."
)
_DEPLOYMENT_OPTIONS = ("docker-compose (single host)", "helm (Kubernetes)", "local self-hosted CLI")


def _d(value: object) -> dict[str, object]:
    return cast("dict[str, object]", value) if isinstance(value, dict) else {}


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def build_report_data(artifacts: dict[str, object]) -> dict[str, object]:
    """Compute the public-safe section data for the report from stored artifacts."""
    inventory = _d(artifacts.get("enterprise-inventory.json"))
    evaluation = _d(artifacts.get("evaluation.json"))
    mcp = _d(artifacts.get("mcp-inventory.json"))
    ci = _d(artifacts.get("ci-events.json"))
    secrets = _d(artifacts.get("secrets-provider.json"))
    agent_activity = _d(artifacts.get("github-agent-activity.json"))
    proof = _d(artifacts.get("enterprise-proof.json"))
    assets = _d(inventory.get("assets"))

    worst = str(evaluation.get("worst_decision", "gateway_allow"))
    reasons = [str(r) for r in cast("list[object]", evaluation.get("reason_codes", []))]
    blocked = [r for r in reasons if "BLOCK" in r or "NETWORK" in r or "SIGNATURE" in r]
    approvals = [r for r in reasons if "APPROVAL" in r or "UNSAFE" in r]

    proof_status = "not_generated"
    if proof:
        from codetrials.enterprise.proof import proof_from_dict, verify_proof

        proof_status = "valid" if verify_proof(proof_from_dict(proof)) else "invalid"

    recommendations = _recommendations(worst, mcp, ci)

    return {
        "executive_summary": {
            "worst_decision": worst,
            "coverage": inventory.get("coverage", "empty"),
            "overall_risk": inventory.get("risk_bucket", "unknown"),
        },
        "integration_status": {
            "present": inventory.get("integrations_present", []),
        },
        "agent_inventory": {
            "agent_identities": _int(assets.get("agent_identities")),
            "signal_counts": agent_activity.get("signal_counts", {}),
        },
        "tool_inventory": {
            "tools": _int(assets.get("tools")),
            "mcp_servers": _int(assets.get("mcp_servers")),
        },
        "github_activity": {
            "repos": _int(assets.get("repos")),
        },
        "mcp_risk": {
            "risk_summary": mcp.get("risk_summary", {}),
            "flag_summary": mcp.get("flag_summary", {}),
        },
        "ci_risk": {
            "run_count": _int(ci.get("run_count")),
        },
        "secret_broker_summary": {
            "scopes": len(cast("list[object]", secrets.get("scopes", []) or [])),
            "stores_secret_values": secrets.get("stores_secret_values", False),
        },
        "policy_evaluation": {
            "worst_decision": worst,
            "reason_codes": reasons,
        },
        "blocked_actions": {"reason_codes": blocked, "count": len(blocked)},
        "approval_required_actions": {"reason_codes": approvals, "count": len(approvals)},
        "audit_summary": _audit_summary(artifacts.get("audit-log.jsonl")),
        "recommended_next_steps": recommendations,
        "deployment_options": list(_DEPLOYMENT_OPTIONS),
        "limitations": _LIMITATIONS,
        "proof_verification": {"status": proof_status,
                               "proof_id": proof.get("proof_id", "")},
    }


def _audit_summary(audit_log: object) -> dict[str, object]:
    if not isinstance(audit_log, str) or not audit_log.strip():
        return {"event_count": 0, "chain_valid": False}
    from codetrials.enterprise.audit_log import parse_jsonl, summarize

    summary = summarize(parse_jsonl(audit_log))
    return {"event_count": summary["event_count"], "chain_valid": summary["chain_valid"]}


def _recommendations(worst: str, mcp: dict[str, object], ci: dict[str, object]) -> list[str]:
    recs: list[str] = []
    flags = _d(mcp.get("flag_summary"))
    if _int(flags.get("unsigned")) or _int(flags.get("unauthenticated")):
        recs.append("Require capability attestation and authentication before registering MCP "
                    "tools; quarantine unsigned/unauthenticated tools.")
    if "block" in worst or "dataflow" in worst:
        recs.append("Keep data-flow controls in enforce mode: block secret-like data to "
                    "network-capable tools.")
    if _int(ci.get("run_count")):
        recs.append("Require approval for agent-triggered deployments and CI workflow edits.")
    recs.append("Roll out with an observe-only policy first, then switch to enforce.")
    return recs


def render_markdown(data: dict[str, object]) -> str:
    exec_summary = _d(data.get("executive_summary"))
    lines = [
        "# CodeTrials Enterprise Agent Security Gateway — report",
        "",
        f"**Overall decision:** {exec_summary.get('worst_decision')}  ",
        f"**Coverage:** {exec_summary.get('coverage')}  ",
        f"**Overall risk:** {exec_summary.get('overall_risk')}",
        "",
    ]
    for section in REPORT_SECTIONS:
        lines.append(f"## {section.replace('_', ' ').title()}")
        value = data.get(section)
        if isinstance(value, list):
            lines.extend(f"- {item}" for item in cast("list[object]", value))
        elif isinstance(value, dict):
            mapping = cast("dict[str, object]", value)
            lines.extend(f"- **{key}:** {mapping[key]}" for key in mapping)
        else:
            lines.append(str(value))
        lines.append("")
    lines.append("_Public-safe report: buckets, decisions, reason codes, hashes, and signatures "
                 "only — no source, diffs, logs, prompts, secrets, repo names, or private data._")
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    exec_summary = _d(data.get("executive_summary"))
    sections_html = ""
    for section in REPORT_SECTIONS:
        value = data.get(section)
        sections_html += f"<h2>{html.escape(section.replace('_', ' ').title())}</h2>"
        if isinstance(value, list):
            items = "".join(f"<li>{html.escape(str(i))}</li>"
                            for i in cast("list[object]", value))
            sections_html += f"<ul>{items}</ul>"
        elif isinstance(value, dict):
            mapping = cast("dict[str, object]", value)
            rows = "".join(
                f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(mapping[k]))}</td></tr>"
                for k in mapping)
            sections_html += f"<table border='1' cellpadding='6'>{rows}</table>"
        else:
            sections_html += f"<p>{html.escape(str(value))}</p>"
    decision = html.escape(str(exec_summary.get("worst_decision")))
    risk = html.escape(str(exec_summary.get("overall_risk")))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Enterprise Agent Security Gateway</title></head><body>"
        "<h1>CodeTrials Enterprise Agent Security Gateway</h1>"
        f"<p><strong>Overall decision:</strong> {decision}"
        f" · <strong>Risk:</strong> {risk}</p>"
        f"{sections_html}"
        "<p><em>Public-safe report: buckets, decisions, reason codes, hashes, and signatures only."
        "</em></p></body></html>\n"
    )


def report_is_safe(data: dict[str, object]) -> bool:
    return find_forbidden_keys(data) == []
