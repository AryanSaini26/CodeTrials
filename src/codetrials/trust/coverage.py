"""Trust inventory coverage (Phase 6).

Measures inventory completeness across coverage dimensions using buckets. Unknown assets lower
confidence. Public-safe: buckets and counts only.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

COVERAGE_DIMENSIONS: tuple[str, ...] = (
    "agent_inventory_coverage",
    "tool_inventory_coverage",
    "mcp_server_coverage",
    "credential_scope_coverage",
    "data_label_coverage",
    "policy_coverage",
    "control_coverage",
    "proof_coverage",
    "unknown_asset_bucket",
)

# Coverage dimension -> the inventory category it summarizes.
_DIMENSION_CATEGORY: dict[str, str] = {
    "agent_inventory_coverage": "agent",
    "tool_inventory_coverage": "tool",
    "mcp_server_coverage": "mcp_server",
    "credential_scope_coverage": "credential_scope",
    "data_label_coverage": "data_label",
    "policy_coverage": "policy",
    "control_coverage": "control",
    "proof_coverage": "proof",
}


def analyze_coverage(inventory: dict[str, object]) -> dict[str, object]:
    """Analyze inventory coverage across dimensions."""
    items = {
        str(item.get("category")): item
        for item in cast("list[dict[str, object]]", inventory.get("items", []) or [])}
    dimensions: dict[str, dict[str, object]] = {}
    for dimension, category in _DIMENSION_CATEGORY.items():
        item = items.get(category, {})
        dimensions[dimension] = {
            "coverage_bucket": item.get("coverage_bucket", "unknown"),
            "present": bool(item.get("present", False)),
        }
    unknown_item = items.get("unknown", {})
    unknown_present = bool(unknown_item.get("present", False))
    dimensions["unknown_asset_bucket"] = {
        "coverage_bucket": "present" if unknown_present else "none",
        "present": unknown_present,
    }

    high = sum(1 for d in dimensions.values() if d.get("coverage_bucket") == "high")
    unknown = sum(1 for d in dimensions.values() if d.get("coverage_bucket") == "unknown")
    if unknown_present:
        overall = "low"
    elif high >= 6:
        overall = "high"
    elif high >= 3:
        overall = "medium"
    elif unknown >= 4:
        overall = "unknown"
    else:
        overall = "low"
    confidence = "low" if unknown_present or unknown >= 4 else (
        "high" if high >= 6 else "medium")

    report: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_inventory_coverage",
        "overall_bucket": overall,
        "confidence": confidence,
        "dimensions": dimensions,
        "unknown_assets_present": unknown_present,
    }
    report["coverage_hash"] = hash_obj(dimensions)
    report["coverage_id"] = make_id("cttrustcov", report["coverage_hash"])
    return report


def explain_coverage(report: dict[str, object]) -> dict[str, object]:
    dimensions = cast("dict[str, dict[str, object]]", report.get("dimensions", {}) or {})
    return {
        "overall_bucket": report.get("overall_bucket"),
        "confidence": report.get("confidence"),
        "high_dimensions": sorted(
            dim for dim, d in dimensions.items() if d.get("coverage_bucket") == "high"),
        "unknown_assets_present": report.get("unknown_assets_present"),
    }
