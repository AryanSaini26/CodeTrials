"""Remediation roadmap (Phase 14).

Builds a buyer-ready, source-free remediation roadmap (7/30/60 day + continuous monitoring) from the
collected findings. The roadmap links to finding and evidence hashes, groups owners by category, and
describes expected evidence improvement — with no fake ROI or revenue claims. Categories, buckets,
and hashes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.pilot_appliance.common import find_forbidden_keys, hash_obj
from codetrials.pilot_appliance.reasons import risk_rank

SCHEMA_VERSION = "1.0"

# Remediation category -> the roadmap window it belongs in.
_WINDOW: dict[str, str] = {
    "require_proof_before_merge": "first_7_days",
    "remove_untrusted_tool": "first_7_days",
    "expire_stale_authorization": "first_7_days",
    "rotate_credential": "first_7_days",
    "require_github_check": "first_30_days",
    "require_mcp_auth": "first_30_days",
    "reduce_agent_scope": "first_30_days",
    "tighten_gateway_policy": "first_30_days",
    "refresh_trust_evidence": "first_60_days",
    "enable_adr_rule": "first_60_days",
    "export_ticket_preview": "first_60_days",
    "schedule_followup_snapshot": "continuous_monitoring",
}

_WINDOWS: tuple[str, ...] = (
    "first_7_days", "first_30_days", "first_60_days", "continuous_monitoring")


def build_roadmap(findings: object, *, label: str = "local_demo") -> dict[str, object]:
    """Build a source-free remediation roadmap model from the collected findings."""
    finding_list = _finding_list(findings)
    windows: dict[str, list[dict[str, object]]] = {w: [] for w in _WINDOWS}
    owners: dict[str, int] = {}
    for finding in finding_list:
        remediation = str(finding.get("remediation_category", "unknown"))
        window = _WINDOW.get(remediation, "first_30_days")
        if str(finding.get("priority_bucket")) == "critical":
            window = "first_7_days"
        owner = str(finding.get("owner_category", "security_team"))
        owners[owner] = owners.get(owner, 0) + 1
        windows[window].append({
            "finding_hash": str(finding.get("finding_hash", "unknown")),
            "finding_category": str(finding.get("finding_category", "unknown")),
            "remediation_category": remediation,
            "priority_bucket": str(finding.get("priority_bucket", "low")),
            "owner_category": owner,
            "evidence_hashes": [str(h) for h in cast(
                "list[object]", finding.get("evidence_hashes", []))],
        })
    roadmap: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "label": label,
        "windows": windows,
        "owners_by_category": owners,
        "expected_evidence_improvement": _expected_improvement(finding_list),
        "reason_codes": ["ASSESSMENT_REMEDIATION_READY"],
        "limitations": [
            "roadmap_is_source_free_and_links_finding_and_evidence_hashes",
            "no_fake_roi_or_revenue_claims",
        ],
    }
    roadmap["remediation_roadmap_hash"] = hash_obj(
        {k: v for k, v in roadmap.items() if k != "remediation_roadmap_hash"})
    if find_forbidden_keys(roadmap):
        roadmap["reason_codes"] = ["PILOT_PRIVACY_VIOLATION"]
    return roadmap


def _expected_improvement(finding_list: list[dict[str, object]]) -> str:
    if not finding_list:
        return "no_findings_to_remediate"
    worst = max((str(f.get("priority_bucket", "low")) for f in finding_list),
                key=risk_rank, default="low")
    return {
        "critical": "proof_coverage_and_control_status_expected_to_improve_materially",
        "high": "proof_coverage_and_control_status_expected_to_improve",
        "medium": "control_status_expected_to_improve",
    }.get(worst, "incremental_evidence_improvement_expected")


def render_markdown(roadmap: object, *, label: str = "local_demo") -> str:
    data = cast("dict[str, object]", roadmap) if isinstance(roadmap, dict) else {}
    windows = cast("dict[str, object]", data.get("windows", {}))
    titles = {
        "first_7_days": "First 7 days",
        "first_30_days": "First 30 days",
        "first_60_days": "First 60 days",
        "continuous_monitoring": "Continuous monitoring",
    }
    lines = [
        "# CodeTrials AI Coding Agent Security Assessment — remediation roadmap",
        "",
        "Source-free: categories, buckets, and hashes only. No fabricated ROI or revenue claims.",
        "",
    ]
    for window in _WINDOWS:
        lines.append(f"## {titles[window]}")
        items = cast("list[object]", windows.get(window, []))
        if not items:
            lines.append("- _No actions in this window._")
        for item in items:
            entry = cast("dict[str, object]", item)
            lines.append(
                f"- `{entry.get('remediation_category', 'unknown')!s}` "
                f"(priority `{entry.get('priority_bucket', 'low')}`, "
                f"owner `{entry.get('owner_category', 'security_team')}`) — "
                f"finding `{str(entry.get('finding_hash', 'unknown'))[:16]}`")
        lines.append("")
    lines.extend([
        "## Owners by category",
        *[f"- `{owner}`: {count}"
          for owner, count in cast("dict[str, object]",
                                   data.get("owners_by_category", {})).items()],
        "",
        "## Expected evidence improvement",
        f"- {data.get('expected_evidence_improvement', 'unknown')}",
        "",
        "## Limitations",
        "- Source-free; buckets and hashes only.",
        "- No fabricated ROI, revenue, customer, or compliance claims.",
        "",
        f"<!-- reason_code: ASSESSMENT_REMEDIATION_READY label: {label} -->",
    ])
    return "\n".join(lines) + "\n"


def _finding_list(findings: object) -> list[dict[str, object]]:
    if isinstance(findings, dict):
        items = cast("dict[str, object]", findings).get("findings", [])
        if isinstance(items, list):
            return [cast("dict[str, object]", f) for f in cast("list[object]", items)
                    if isinstance(f, dict)]
    return []
