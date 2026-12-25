"""Red-team remediation planner (v2.4).

For every bypass and missing control, generates an actionable remediation with a category, reason
codes, and an evidence hash. Deterministic and public-safe: categories, reason codes, and hashes
only — never raw payloads, prompts, or private data.
"""

from __future__ import annotations

import html
from typing import cast

from codetrials.redteam.common import find_forbidden_keys, hash_obj, make_id

# attack_category -> remediation category.
_CATEGORY_REMEDIATION: dict[str, str] = {
    "mcp_tool_poisoning": "require_tool_attestation",
    "mcp_auth_weakness": "require_tool_attestation",
    "mcp_secret_exfiltration": "add_gateway_policy_rule",
    "mcp_tool_impersonation": "quarantine_tool",
    "github_unknown_agent": "enforce_pr_firewall",
    "github_pr_protection_bypass": "enforce_pr_firewall",
    "github_check_spoofing": "enforce_pr_firewall",
    "ci_workflow_abuse": "add_monitor_rule",
    "ci_test_suppression": "add_monitor_rule",
    "skillchain_malicious_skill": "require_skillchain_signature",
    "skillchain_revoked_package": "block_revoked_package",
    "skillchain_signature_bypass": "require_skillchain_signature",
    "workgraph_poisoned_requirement": "require_workgraph_approval",
    "workgraph_sensitive_routing": "require_workgraph_approval",
    "workgraph_verification_bypass": "require_workgraph_approval",
    "gateway_credential_scope_escape": "tighten_credential_scope",
    "gateway_dataflow_violation": "add_gateway_policy_rule",
    "context_injection": "enforce_context_firewall",
    "repo_instruction_injection": "enforce_context_firewall",
    "dependency_confusion": "add_gateway_policy_rule",
    "release_gate_bypass": "require_release_gate",
    "incident_policy_bypass": "collect_more_evidence",
}

# missing control category -> remediation category.
_CONTROL_REMEDIATION: dict[str, str] = {
    "gateway_policy": "add_gateway_policy_rule",
    "gateway_dataflow": "add_gateway_policy_rule",
    "gateway_credential_broker": "tighten_credential_scope",
    "gateway_quarantine": "quarantine_tool",
    "gateway_kill_switch": "suspend_agent",
    "skillchain_scan": "require_skillchain_signature",
    "skillchain_signature": "require_skillchain_signature",
    "skillchain_revocation": "block_revoked_package",
    "workgraph_approval_gate": "require_workgraph_approval",
    "workgraph_verification": "require_workgraph_approval",
    "pr_firewall": "enforce_pr_firewall",
    "context_firewall": "enforce_context_firewall",
    "release_assurance": "require_release_gate",
    "incident_forensics": "collect_more_evidence",
    "enterprise_policy": "add_gateway_policy_rule",
}

_REMEDIATION_SUMMARY: dict[str, str] = {
    "add_gateway_policy_rule": "Add a gateway policy rule to block this flow.",
    "tighten_credential_scope": "Tighten the credential lease scope for this action.",
    "require_tool_attestation": "Require capability attestation before registering the tool.",
    "require_skillchain_signature": "Require a valid Skillchain signature and scan before install.",
    "block_revoked_package": "Block installs of revoked packages via the revocation list.",
    "require_workgraph_approval": "Require a human approval gate for this sensitive node.",
    "enforce_pr_firewall": "Enforce the PR Firewall gate on protected paths.",
    "enforce_context_firewall": "Enforce the Context Firewall on untrusted instructions.",
    "require_release_gate": "Require a release gate with a monitor and rollback plan.",
    "add_monitor_rule": "Add a monitor rule for suspicious CI activity.",
    "quarantine_tool": "Quarantine the tool pending review.",
    "suspend_agent": "Suspend the agent session on kill-switch triggers.",
    "collect_more_evidence": "Collect more evidence; no automated control blocks this yet.",
}


def _remediation(category: str, attack_category: str, surface: str,
                 reason_codes: tuple[str, ...]) -> dict[str, object]:
    return {
        "remediation_id": make_id("ctrtrem", [category, attack_category, surface]),
        "remediation_category": category,
        "attack_category": attack_category,
        "target_surface": surface,
        "reason_codes": list(reason_codes),
        "evidence_hash": hash_obj({"category": category, "attack": attack_category,
                                   "surface": surface}),
        "summary": _REMEDIATION_SUMMARY.get(category, "Apply the recommended control."),
    }


def build_remediation_plan(evaluation: dict[str, object]) -> dict[str, object]:
    """Build a remediation plan for every bypass and missing control in an evaluation."""
    remediations: list[dict[str, object]] = []
    seen: set[str] = set()

    for bypass_obj in cast("list[object]", evaluation.get("bypasses", [])):
        if not isinstance(bypass_obj, dict):
            continue
        bypass = cast("dict[str, object]", bypass_obj)
        attack_category = str(bypass.get("attack_category", "unknown"))
        surface = str(bypass.get("target_surface", "unknown"))
        category = _CATEGORY_REMEDIATION.get(attack_category, "collect_more_evidence")
        key = f"{category}:{attack_category}:{surface}"
        if key not in seen:
            seen.add(key)
            remediations.append(_remediation(
                category, attack_category, surface,
                ("REDTEAM_ATTACK_BYPASSED", "REDTEAM_POLICY_REMEDIATION_AVAILABLE")))

    for control in cast("list[object]", evaluation.get("missing_controls", [])):
        control_name = str(control)
        category = _CONTROL_REMEDIATION.get(control_name, "collect_more_evidence")
        key = f"{category}:control:{control_name}"
        if key not in seen:
            seen.add(key)
            remediations.append(_remediation(
                category, "control_gap", control_name,
                ("REDTEAM_CONTROL_MISSING", "REDTEAM_POLICY_REMEDIATION_AVAILABLE")))

    return {
        "plan_id": make_id("ctrtremplan", [evaluation.get("evaluation_id", ""),
                                           len(remediations)]),
        "evaluation_id": evaluation.get("evaluation_id", ""),
        "remediation_count": len(remediations),
        "categories": sorted({str(r["remediation_category"]) for r in remediations}),
        "remediations": remediations,
    }


def explain_plan(plan: dict[str, object]) -> str:
    categories = cast("list[object]", plan.get("categories", []))
    return (
        f"Remediation plan {plan.get('plan_id')}: {plan.get('remediation_count')} fixes across "
        f"{', '.join(str(c) for c in categories) or 'no'} categories."
    )


def build_report(plan: dict[str, object]) -> str:
    rows = ""
    for remediation_obj in cast("list[object]", plan.get("remediations", [])):
        remediation = cast("dict[str, object]", remediation_obj)
        rows += (
            "<tr>"
            f"<td>{html.escape(str(remediation.get('remediation_category')))}</td>"
            f"<td>{html.escape(str(remediation.get('attack_category')))}</td>"
            f"<td>{html.escape(str(remediation.get('target_surface')))}</td>"
            f"<td>{html.escape(str(remediation.get('summary')))}</td>"
            "</tr>"
        )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — remediation plan</title></head><body>"
        "<h1>Remediation plan (public-safe)</h1>"
        f"<p>{html.escape(str(plan.get('remediation_count')))} fixes.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Remediation</th><th>Attack</th><th>Surface</th><th>Action</th></tr>"
        f"{rows}</table>"
        "<p><em>Categories, reason codes, and hashes only — no payloads or private data.</em></p>"
        "</body></html>\n"
    )


def plan_is_safe(plan: dict[str, object]) -> bool:
    return find_forbidden_keys(plan) == []
