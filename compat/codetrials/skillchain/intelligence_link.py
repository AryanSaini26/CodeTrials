"""Skillchain Intelligence integration (Phase 24).

Contributes Skillchain outcomes to the Intelligence Network as aggregate-only buckets — never raw
skill text, source, diffs, logs, prompts, paths, repo names, names, emails, or secrets. Also builds
Skillchain advisories and trust/policy packs from the aggregated buckets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "package_type_bucket",
    "skill_category_bucket",
    "permission_bucket",
    "conformance_bucket",
    "scan_result_bucket",
    "compatibility_bucket",
    "sandbox_result_bucket",
    "install_decision_bucket",
    "advisory_status_bucket",
    "revocation_status_bucket",
    "update_status_bucket",
    "registry_policy_bucket",
)

_ALLOWED_STRING_VALUES: frozenset[str] = frozenset({
    "none", "unknown", "low", "medium", "high", "critical",
    "workgraph_playbook", "agent_skill", "skillset", "mcp_tool_bundle", "agent_adapter",
    "policy_pack", "validation_pack", "monitor_pack", "release_pack", "incident_pack",
    "package_conformant", "package_nonconformant",
    "package_scan_passed", "package_scan_failed",
    "compatible", "partially_compatible", "incompatible",
    "package_sandbox_passed", "package_sandbox_failed",
    "package_install_allowed", "package_install_requires_approval", "package_install_blocked",
    "package_advisory_active", "package_revoked", "package_update_available", "up_to_date",
    "strict", "standard", "permissive",
})


def skillchain_contribution_buckets(repo_root: Path) -> dict[str, object]:
    """Aggregate stored Skillchain artifacts into public-safe bucket tallies."""
    from codetrials.skillchain.store import load_latest

    def _load(name: str) -> dict[str, object]:
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    manifest = _load("package-manifest.json")
    conformance = _load("conformance.json")
    scan = _load("scan-result.json")
    compatibility = _load("compatibility.json")
    sandbox = _load("sandbox-validation.json")
    install_plan = _load("install-plan.json")
    permissions = _load("permissions.json")

    package_type = str(manifest.get("package_type", "unknown"))
    if package_type not in _ALLOWED_STRING_VALUES:
        package_type = "unknown"
    return {
        "package_type_bucket": package_type,
        "permission_bucket": str(permissions.get("highest_risk_bucket", "unknown")),
        "conformance_bucket": str(conformance.get("status", "unknown")),
        "scan_result_bucket": str(scan.get("status", "unknown")),
        "compatibility_bucket": str(compatibility.get("compatibility_bucket", "unknown")),
        "sandbox_result_bucket": str(sandbox.get("status", "unknown")),
        "install_decision_bucket": str(install_plan.get("decision", "unknown")),
        "registry_policy_bucket": "standard",
    }


def contribution_is_aggregate_only(buckets: dict[str, object]) -> bool:
    """True iff every leaf is an allowed bucket string or a non-negative integer count."""
    for value in buckets.values():
        if isinstance(value, dict):
            for count in cast("dict[str, object]", value).values():
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    return False
        elif isinstance(value, str):
            if value not in _ALLOWED_STRING_VALUES:
                return False
        else:
            return False
    return True


def build_skillchain_advisories(buckets: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    if str(buckets.get("scan_result_bucket")) == "package_scan_failed":
        advisories.append({
            "advisory_id": "skillchain-scan-risk",
            "category": "supply_chain",
            "severity": "high",
            "summary": "Packages in this class fail scanning; require scan-pass and human approval "
                       "before install.",
        })
    if str(buckets.get("install_decision_bucket")) == "package_install_blocked":
        advisories.append({
            "advisory_id": "skillchain-install-blocked",
            "category": "supply_chain",
            "severity": "medium",
            "summary": "Installs in this class are frequently blocked; tighten policy and "
                       "provenance requirements.",
        })
    if str(buckets.get("permission_bucket")) in {"high", "critical"}:
        advisories.append({
            "advisory_id": "skillchain-permission-risk",
            "category": "permissions",
            "severity": "high",
            "summary": "High-risk permissions recur; require approval gates for these permission "
                       "categories.",
        })
    return advisories


def skillchain_policy_pack(name: str = "skillchain-trust") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_skillchain_{name}",
        "type": "skillchain",
        "name": name,
        "rules": [
            {"when": "scan_result_bucket=package_scan_failed",
             "decision": "package_install_blocked"},
            {"when": "permission_bucket in (high, critical)",
             "decision": "package_install_requires_approval"},
            {"when": "revocation_status_bucket=package_revoked",
             "decision": "package_install_blocked"},
            {"when": "advisory_status_bucket=package_advisory_active",
             "decision": "package_install_requires_approval"},
        ],
        "note": "Aggregate-derived Skillchain policy pack; buckets and decisions only.",
    }
