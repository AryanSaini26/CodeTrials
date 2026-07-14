"""Source-free identity authorization reports and GitHub artifacts (Phases 15-16).

Renders the identity authorization decision into an executive Markdown/HTML report, a PR comment,
and a CI check artifact. Everything is source-free: recommendation states, decision states, risk
buckets, reason codes, and artifact hashes only. No real identifiers, tool names, or source.
"""

from __future__ import annotations

import html
import json
from typing import cast

from codetrials.identity.common import find_forbidden_keys, hash_obj

SCHEMA_VERSION = "1.0"

# Store artifact names summarized in the report.
SUMMARY_ARTIFACTS: dict[str, str] = {
    "registry": "agent-registry.json",
    "claims": "identity-claims.json",
    "delegation": "delegation-chain.json",
    "envelope": "authorization-envelope.json",
    "scope": "scope-risk.json",
    "temporal": "temporal-validity.json",
    "access_review": "access-review.json",
    "revocation": "revocation-plan.json",
    "policy": "identity-policy-decision.json",
    "evidence": "identity-evidence-bundle.json",
    "proof": "identity-authorization-proof.json",
}

REQUIRED_KEYS: tuple[str, ...] = ("registry", "envelope", "policy")

LIMITATIONS: tuple[str, ...] = (
    "reports_are_source_free_and_use_hashes_buckets_categories_and_reason_codes_only",
    "answers_whether_the_agent_was_authorized_not_global_runtime_safety",
    "recommendations_do_not_grant_or_revoke_real_access",
)


def _get(artifact: object, key: str, default: str = "unknown") -> str:
    if isinstance(artifact, dict):
        value = cast("dict[str, object]", artifact).get(key)
        if value is not None:
            return str(value)
    return default


def _executive_summary(recommendation: str, proof_status: str, missing: list[str]) -> str:
    if missing:
        return (
            "Identity evidence is partial; collect the missing source-free artifacts before "
            "relying on the authorization decision.")
    if recommendation == "allow_with_evidence" and proof_status == "identity_proof_valid":
        return (
            "The agent was authorized for this task with these tools and permissions at this time, "
            "and the signed evidence proves why.")
    if recommendation in ("deny_until_fixed", "revoke_or_rotate"):
        return "The agent authorization should be blocked or revoked until findings are resolved."
    if recommendation == "require_human_approval":
        return "The agent authorization requires explicit human approval before proceeding."
    return "Identity evidence is available but insufficient to fully authorize the agent."


def _next_actions(recommendation: str, proof_status: str, missing: list[str]) -> list[str]:
    actions: list[str] = []
    if missing:
        actions.append("Generate the missing source-free identity artifacts.")
    if recommendation in ("deny_until_fixed", "revoke_or_rotate"):
        actions.append("Reduce scope, rotate credentials, or expire the authorization (dry-run).")
    elif recommendation == "require_human_approval":
        actions.append("Request explicit human approval for the agent's authorization.")
    elif recommendation == "insufficient_evidence":
        actions.append("Collect identity claims and delegation evidence before authorizing.")
    else:
        actions.append("Keep monitoring scope, delegation depth, and temporal validity.")
    if proof_status != "identity_proof_valid":
        actions.append("Regenerate and verify the identity authorization proof.")
    return actions


def build_report_from_store(repo_root: object, *, label: str = "local_demo") -> dict[str, object]:
    """Load stored latest identity artifacts and build the authorization report."""
    from pathlib import Path

    from codetrials.identity.store import load_latest

    root = repo_root if isinstance(repo_root, Path) else Path(str(repo_root))
    artifacts: dict[str, object] = {}
    for key, name in SUMMARY_ARTIFACTS.items():
        payload = load_latest(root, name)
        if isinstance(payload, dict):
            artifacts[key] = cast("dict[str, object]", payload)
    return build_report(artifacts, label=label)


def build_report(artifacts: dict[str, object], *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free identity authorization report from a key -> artifact mapping."""
    missing = [key for key in REQUIRED_KEYS if not isinstance(artifacts.get(key), dict)]
    policy = artifacts.get("policy")
    proof = artifacts.get("proof")
    recommendation = _get(policy, "recommendation", "insufficient_evidence")
    decision_state = _get(policy, "decision_state")
    proof_status = _get(proof, "proof_status", "identity_proof_invalid")

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "report_status": "partial" if missing else "ready",
        "executive_summary": _executive_summary(recommendation, proof_status, missing),
        "recommendation": recommendation,
        "decision_state": decision_state,
        "proof_status": proof_status,
        "registry_summary": {
            "agent_count": _get(artifacts.get("registry"), "agent_count", "0"),
        },
        "authorization_summary": {
            "task_scope_bucket": _get(artifacts.get("envelope"), "task_scope_bucket"),
            "tool_scope_bucket": _get(artifacts.get("envelope"), "tool_scope_bucket"),
            "time_window_bucket": _get(artifacts.get("envelope"), "time_window_bucket"),
            "approval_status_bucket": _get(artifacts.get("envelope"), "approval_status_bucket"),
        },
        "scope_summary": {
            "worst_risk_bucket": _get(artifacts.get("scope"), "worst_risk_bucket", "low"),
            "finding_count": _get(artifacts.get("scope"), "finding_count", "0"),
        },
        "temporal_summary": {
            "validity_bucket": _get(artifacts.get("temporal"), "validity_bucket"),
        },
        "delegation_summary": {
            "recursive_risk_count": _get(artifacts.get("delegation"), "recursive_risk_count", "0"),
            "overbroad_count": _get(artifacts.get("delegation"), "overbroad_count", "0"),
        },
        "proof_summary": {
            "proof_status": proof_status,
            "evidence_bundle_hash": _get(artifacts.get("proof"), "evidence_bundle_hash"),
        },
        "next_actions": _next_actions(recommendation, proof_status, missing),
        "missing_artifacts": missing,
        "limitations": list(LIMITATIONS),
        "reason_codes": ["IDENTITY_REPORT_READY"],
        "reason_code": "IDENTITY_REPORT_READY",
    }
    report["artifact_hash"] = hash_obj(report)
    if find_forbidden_keys(report):
        report["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return report


def _md_dict(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    data = cast("dict[str, object]", payload)
    return "\n".join(f"- `{key}`: `{value}`" for key, value in data.items())


def render_markdown(report: dict[str, object]) -> str:
    lines = [
        "# Agent Identity Authorization Report",
        "",
        f"Status: `{report.get('report_status', 'unknown')}`",
        f"Recommendation: `{report.get('recommendation', 'unknown')}`",
        f"Decision state: `{report.get('decision_state', 'unknown')}`",
        f"Proof status: `{report.get('proof_status', 'unknown')}`",
        "",
        "## Executive summary",
        "",
        str(report.get("executive_summary", "")),
        "",
        "## Authorization envelope",
        "",
        _md_dict(report.get("authorization_summary")),
        "",
        "## Scope, temporal, and delegation risk",
        "",
        _md_dict(report.get("scope_summary")),
        "",
        _md_dict(report.get("temporal_summary")),
        "",
        _md_dict(report.get("delegation_summary")),
        "",
        "## Proof",
        "",
        _md_dict(report.get("proof_summary")),
        "",
        "## Next actions",
        "",
        *[f"- {action}" for action in cast("list[object]", report.get("next_actions", []))],
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in cast("list[object]", report.get("limitations", []))],
        "",
    ]
    return "\n".join(lines)


def render_html(report: dict[str, object]) -> str:
    sections = [
        ("Authorization envelope", report.get("authorization_summary")),
        ("Scope risk", report.get("scope_summary")),
        ("Temporal validity", report.get("temporal_summary")),
        ("Delegation risk", report.get("delegation_summary")),
        ("Proof", report.get("proof_summary")),
    ]
    return "\n".join([
        "<!doctype html>",
        "<html><head><meta charset='utf-8'>",
        "<title>Agent Identity Authorization Report</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;line-height:1.5}"
        "section{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}"
        "code{background:#f6f8fa;padding:.1rem .25rem;border-radius:4px}</style>",
        "</head><body>",
        "<h1>Agent Identity Authorization Report</h1>",
        f"<p><strong>Status:</strong> <code>{html.escape(str(report.get('report_status')))}</code>"
        f" · <strong>Recommendation:</strong> "
        f"<code>{html.escape(str(report.get('recommendation')))}</code></p>",
        f"<p>{html.escape(str(report.get('executive_summary', '')))}</p>",
        *[
            "<section><h2>" + html.escape(title) + "</h2><pre>"
            + html.escape(json.dumps(data, indent=2, sort_keys=True))
            + "</pre></section>"
            for title, data in sections
        ],
        "<section><h2>Next actions</h2><ul>",
        *[f"<li>{html.escape(str(a))}</li>"
          for a in cast("list[object]", report.get("next_actions", []))],
        "</ul></section>",
        "</body></html>",
    ])


def build_pr_comment(report: dict[str, object]) -> str:
    scope = cast("dict[str, object]", report.get("scope_summary", {}))
    lines = [
        "## Agent Identity Authorization",
        "",
        f"- Status: `{report.get('report_status', 'unknown')}`",
        f"- Recommendation: `{report.get('recommendation', 'unknown')}`",
        f"- Decision state: `{report.get('decision_state', 'unknown')}`",
        f"- Proof status: `{report.get('proof_status', 'unknown')}`",
        f"- Worst scope risk: `{scope.get('worst_risk_bucket', 'low')}`",
        "",
        "### Next actions",
        "",
        *[f"- {a}" for a in cast("list[object]", report.get("next_actions", []))],
        "",
        "_Source-free: hashes, buckets, categories, and reason codes only. "
        "Recommends only — never grants or revokes real access._",
        "",
    ]
    return "\n".join(lines)


def build_check(report: dict[str, object]) -> dict[str, object]:
    recommendation = str(report.get("recommendation", "insufficient_evidence"))
    proof_status = str(report.get("proof_status", "identity_proof_invalid"))
    missing = cast("list[object]", report.get("missing_artifacts", []))
    conclusion = _check_conclusion(recommendation, proof_status, missing)
    check: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": report.get("label", "local_demo"),
        "conclusion": conclusion,
        "recommendation": recommendation,
        "decision_state": report.get("decision_state", "unknown"),
        "proof_status": proof_status,
        "summary": report.get("executive_summary", ""),
        "action_items": list(cast("list[object]", report.get("next_actions", []))),
        "reason_codes": ["IDENTITY_REPORT_READY"],
        "reason_code": "IDENTITY_REPORT_READY",
    }
    check["artifact_hash"] = hash_obj(check)
    if find_forbidden_keys(check):
        check["reason_code"] = "IDENTITY_PRIVACY_VIOLATION"
    return check


def _check_conclusion(recommendation: str, proof_status: str, missing: list[object]) -> str:
    if missing or proof_status != "identity_proof_valid":
        return "neutral"
    if recommendation in ("deny_until_fixed", "revoke_or_rotate"):
        return "failure"
    if recommendation == "require_human_approval":
        return "action_required"
    if recommendation == "insufficient_evidence":
        return "neutral"
    return "success"
