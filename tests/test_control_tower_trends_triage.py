# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: posture trends + triage prioritization."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.trends import build_trends, explain_trends
from codetrials.control_tower.triage import explain_triage, prioritize, validate_triage


def _snapshot(
    overall: str = "medium", freshness: str = "fresh", **extra: object,
) -> dict[str, object]:
    base: dict[str, object] = {
        "snapshot_hash": "h",
        "source_categories_present": ["exposure", "identity"],
        "overall_risk_bucket": overall,
        "evidence_freshness_bucket": freshness,
        "proof_status_buckets": {},
    }
    base.update(extra)
    return base


def test_trends_risk_worsened() -> None:
    prev = _snapshot(overall="low")
    cur = _snapshot(overall="high")
    result = build_trends(cur, previous=prev)
    assert "risk_worsened" in result["trend_categories"]
    assert result["risk_direction"] == "risk_worsened"
    assert find_forbidden_keys(result) == []


def test_trends_risk_improved() -> None:
    result = build_trends(_snapshot(overall="low"), previous=_snapshot(overall="critical"))
    assert result["risk_direction"] == "risk_improved"


def test_trends_evidence_and_proof() -> None:
    cur = _snapshot(freshness="expired", proof_status_buckets={"exposure": "invalid"})
    result = build_trends(cur, previous=_snapshot())
    assert "evidence_stale" in result["trend_categories"]
    assert "proof_stale" in result["trend_categories"]


def test_trends_no_history() -> None:
    result = build_trends(_snapshot())
    assert result["has_history"] is False
    assert "risk_unchanged" in result["trend_categories"]


def test_trends_control_recovered() -> None:
    result = build_trends(
        _snapshot(), previous=_snapshot(),
        controls_previous={"failing_count": 3}, controls_current={"failing_count": 1})
    assert "control_recovered" in result["trend_categories"]


def test_trends_insufficient() -> None:
    assert build_trends({})["reason_code"] == "CONTROL_TOWER_SNAPSHOT_INVALID"
    assert "buckets only" in explain_trends(build_trends(_snapshot())).lower()


def test_triage_prioritizes_critical_first() -> None:
    drift = {"findings": [
        {"drift_category": "new_proof_failure", "drift_severity_bucket": "critical"},
        {"drift_category": "new_trust_gap", "drift_severity_bucket": "medium"}]}
    controls = {"controls": [
        {"control_category": "proof_before_merge", "control_status_bucket": "failing"}]}
    slo = {"slos": [
        {"slo_category": "no_critical_unblocked_exposure_paths", "slo_status_bucket": "breached"}]}
    result = prioritize(drift, controls, slo, {"snapshot_hash": "h"})
    from codetrials.control_tower.reasons import risk_rank
    ranks = [risk_rank(i["priority_bucket"]) for i in result["items"]]
    assert ranks == sorted(ranks, reverse=True)
    assert result["top_priority_bucket"] == "critical"
    assert validate_triage(result)["valid"] is True
    assert find_forbidden_keys(result) == []


def test_triage_missing_evidence_lowers_confidence() -> None:
    controls = {"controls": [
        {"control_category": "mcp_auth_required", "control_status_bucket": "missing_evidence"}]}
    result = prioritize(None, controls, None, None)
    assert result["items"][0]["confidence_bucket"] == "low"


def test_triage_empty_is_healthy() -> None:
    result = prioritize(None, None, None, None)
    assert result["item_count"] == 0
    assert result["state"] == "control_tower_healthy"


def test_triage_explain_no_fake_precision() -> None:
    assert "no fake precision" in explain_triage(prioritize(None, None, None, None)).lower()


def test_triage_privacy_flagged() -> None:
    assert validate_triage({"items": [], "repo_name": "x"})[
        "reason_code"] == "CONTROL_TOWER_PRIVACY_VIOLATION"
