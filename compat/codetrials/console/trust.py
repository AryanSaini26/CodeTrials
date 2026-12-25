"""Trust summary model (Phase 9).

Summarizes Trust Center state (score, coverage, gaps, frameworks, questionnaire readiness) plus
Gateway/ADR/Red Team coverage signals. Missing Trust artifacts are handled honestly. Public-safe:
buckets and counts only.
"""

from __future__ import annotations

from typing import cast

TRUST_FIELDS: tuple[str, ...] = (
    "trust_score_bucket",
    "inventory_coverage_bucket",
    "policy_coverage_bucket",
    "gateway_enforcement_coverage",
    "adr_monitoring_coverage",
    "redteam_validation_coverage",
    "evidence_freshness_bucket",
    "gap_count",
    "critical_gap_count",
    "questionnaire_readiness",
    "framework_mapping_status",
    "trust_center_status",
    "proof_status",
)

Artifacts = dict[str, dict[str, object]]


def _bucket(payload: object, *keys: str, default: str = "unknown") -> str:
    if isinstance(payload, dict):
        data = cast("dict[str, object]", payload)
        for key in keys:
            value = data.get(key)
            if isinstance(value, str) and value in ("high", "medium", "low", "unknown"):
                return value
    return default


def _coverage(present: bool) -> str:
    return "high" if present else "unknown"


def build_trust(area_files: Artifacts) -> dict[str, object]:
    """Build the trust summary from Trust/Gateway/ADR/Red Team artifacts."""
    trust = area_files.get("trust", {})
    score = trust.get("trust-score.json")
    gaps = trust.get("gap-analysis.json")
    framework = trust.get("framework-map.json")
    inventory = trust.get("governance-inventory.json")
    freshness = trust.get("evidence-freshness.json")

    gap_count = 0
    critical_gap_count = 0
    if isinstance(gaps, dict):
        gap_list = cast("dict[str, object]", gaps).get("gaps")
        if isinstance(gap_list, list):
            gap_count = len(cast("list[object]", gap_list))
            for gap in cast("list[object]", gap_list):
                if isinstance(gap, dict) and str(
                    cast("dict[str, object]", gap).get("severity")) == "critical":
                    critical_gap_count += 1

    summary: dict[str, object] = {
        "trust_score_bucket": _bucket(score, "overall_bucket", "trust_score_bucket", "bucket"),
        "inventory_coverage_bucket": _bucket(inventory, "coverage_bucket", "overall_coverage"),
        "policy_coverage_bucket": _bucket(inventory, "policy_coverage_bucket"),
        "gateway_enforcement_coverage": _coverage(bool(area_files.get("gateway"))),
        "adr_monitoring_coverage": _coverage(bool(area_files.get("adr"))),
        "redteam_validation_coverage": _coverage(bool(area_files.get("redteam"))),
        "evidence_freshness_bucket": _bucket(freshness, "overall_bucket", "freshness_bucket"),
        "gap_count": gap_count,
        "critical_gap_count": critical_gap_count,
        "questionnaire_readiness": (
            "ready" if "questionnaire-answers.md" in trust else "not_ready"),
        "framework_mapping_status": (
            "mapped" if isinstance(framework, dict) else "missing"),
        "trust_center_status": "ready" if "trust-center.html" in trust else "incomplete",
        "proof_status": "present" if "trust-proof.json" in trust else "missing",
    }
    summary["overall_status"] = (
        "console_trust_ready" if isinstance(score, dict) else "console_trust_incomplete")
    return summary
