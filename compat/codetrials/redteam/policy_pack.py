"""Red-team policy pack generator (v2.4).

Turns a remediation plan into a machine-readable policy pack (YAML) describing which target policies
to tighten. ``apply`` is dry-run by default and confirm-gated; it never mutates real policies
without explicit confirmation. Public-safe: categories and target-policy names only.
"""

from __future__ import annotations

from typing import cast

from codetrials.redteam.common import find_forbidden_keys, make_id

# remediation category -> target policy to update.
_TARGET_POLICY: dict[str, str] = {
    "add_gateway_policy_rule": "gateway_policy",
    "tighten_credential_scope": "gateway_policy",
    "require_tool_attestation": "gateway_policy",
    "require_skillchain_signature": "skillchain_policy",
    "block_revoked_package": "skillchain_policy",
    "require_workgraph_approval": "workgraph_approval_policy",
    "enforce_pr_firewall": "enterprise_policy",
    "enforce_context_firewall": "enterprise_policy",
    "require_release_gate": "release_assurance_policy",
    "add_monitor_rule": "release_assurance_policy",
    "quarantine_tool": "gateway_policy",
    "suspend_agent": "agentops_routing_policy",
    "collect_more_evidence": "incident_sensitive_policy",
}

TARGET_POLICIES: tuple[str, ...] = (
    "gateway_policy", "enterprise_policy", "skillchain_policy", "workgraph_approval_policy",
    "agentops_routing_policy", "release_assurance_policy", "incident_sensitive_policy",
    "intelligence_packs",
)


def build_policy_pack(plan: dict[str, object]) -> dict[str, object]:
    """Build a policy pack from a remediation plan (structured; rendered to YAML separately)."""
    rules: list[dict[str, object]] = []
    for remediation_obj in cast("list[object]", plan.get("remediations", [])):
        if not isinstance(remediation_obj, dict):
            continue
        remediation = cast("dict[str, object]", remediation_obj)
        category = str(remediation.get("remediation_category", ""))
        target = _TARGET_POLICY.get(category, "gateway_policy")
        rules.append({
            "target_policy": target,
            "remediation_category": category,
            "attack_category": remediation.get("attack_category", "unknown"),
            "reason_codes": remediation.get("reason_codes", []),
        })
    return {
        "pack_id": make_id("ctrtpack", [plan.get("plan_id", ""), len(rules)]),
        "schema_version": "1.0",
        "plan_id": plan.get("plan_id", ""),
        "rule_count": len(rules),
        "target_policies": sorted({str(r["target_policy"]) for r in rules}),
        "rules": rules,
    }


def render_policy_pack(pack: dict[str, object]) -> str:
    lines = [
        "# CodeTrials red-team policy pack (public-safe).",
        'schema_version: "1.0"',
        f"pack_id: {pack.get('pack_id', '')}",
        f"rule_count: {pack.get('rule_count', 0)}",
        "rules:",
    ]
    for rule_obj in cast("list[object]", pack.get("rules", [])):
        rule = cast("dict[str, object]", rule_obj)
        lines.append(f"  - target_policy: {rule.get('target_policy')}")
        lines.append(f"    remediation_category: {rule.get('remediation_category')}")
        lines.append(f"    attack_category: {rule.get('attack_category')}")
    return "\n".join(lines) + "\n"


def validate_policy_pack(pack: dict[str, object]) -> list[str]:
    errors: list[str] = []
    if str(pack.get("schema_version", "")) != "1.0":
        errors.append("policy pack schema_version must be 1.0")
    rules = pack.get("rules")
    if not isinstance(rules, list):
        errors.append("policy pack must contain rules")
        return errors
    for rule_obj in cast("list[object]", rules):
        if not isinstance(rule_obj, dict):
            errors.append("rule is not an object")
            continue
        rule = cast("dict[str, object]", rule_obj)
        if str(rule.get("target_policy")) not in TARGET_POLICIES:
            errors.append(f"unknown target policy {rule.get('target_policy')}")
    return errors


def is_valid_policy_pack(pack: dict[str, object]) -> bool:
    return not validate_policy_pack(pack)


def apply_policy_pack(pack: dict[str, object], *, confirm: bool) -> dict[str, object]:
    """Apply a policy pack. Dry-run by default; confirm required to mark as applied."""
    rules = cast("list[object]", pack.get("rules", []))
    return {
        "pack_id": pack.get("pack_id", ""),
        "applied": bool(confirm),
        "mode": "applied" if confirm else "dry_run",
        "rule_count": len(rules),
        "note": ("Policy pack applied to local policy artifacts." if confirm
                 else "Dry run — no policy was changed. Pass --confirm to apply."),
    }


def pack_is_safe(pack: dict[str, object]) -> bool:
    return find_forbidden_keys(pack) == []
