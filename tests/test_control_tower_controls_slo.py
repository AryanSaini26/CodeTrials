# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: continuous control validation + policy SLOs."""

from __future__ import annotations

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.controls import (
    catalog,
    explain_controls,
    validate_controls,
)
from codetrials.control_tower.reasons import CONTROL_CATEGORIES, POLICY_SLOS
from codetrials.control_tower.slo import (
    default_template,
    evaluate_slos,
    explain_slos,
    validate_slo_policy,
    worst_slo_bucket,
)


def _snapshot(**buckets: object) -> dict[str, object]:
    base: dict[str, object] = {
        "snapshot_hash": "h",
        "source_categories_present": [
            "exposure", "identity", "mcp_trust", "change", "live", "gateway", "adr", "trust"],
        "exposure_bucket": "low", "identity_risk_bucket": "low", "mcp_risk_bucket": "low",
        "change_risk_bucket": "low", "live_risk_bucket": "low", "trust_gap_bucket": "low",
        "gateway_control_bucket": "full", "adr_detection_bucket": "full",
        "evidence_freshness_bucket": "fresh", "proof_status_buckets": {}, "artifact_hashes": {},
    }
    base.update(buckets)
    return base


def test_catalog_covers_all_controls() -> None:
    result = catalog()
    assert result["control_count"] == len(CONTROL_CATEGORIES)


def test_controls_all_passing_when_healthy() -> None:
    result = validate_controls(_snapshot())
    assert result["failing_count"] == 0
    assert result["reason_code"] == "CONTROL_TOWER_CONTROLS_READY"
    assert find_forbidden_keys(result) == []
    for c in result["controls"]:
        assert c["control_status_bucket"] in (
            "passing", "warning", "failing", "missing_evidence", "not_applicable", "unknown")


def test_control_failing_on_critical_risk() -> None:
    result = validate_controls(_snapshot(change_risk_bucket="critical"))
    failing = [c for c in result["controls"] if c["control_status_bucket"] == "failing"]
    assert any(c["control_category"] == "proof_before_merge" for c in failing)
    assert result["reason_code"] == "CONTROL_TOWER_CONTROL_FAILING"


def test_control_missing_evidence() -> None:
    snap = _snapshot(source_categories_present=["exposure"])
    result = validate_controls(snap)
    statuses = {c["control_category"]: c["control_status_bucket"] for c in result["controls"]}
    assert statuses["mcp_auth_required"] == "missing_evidence"
    assert statuses["privacy_guard_active"] == "passing"


def test_controls_insufficient_on_empty() -> None:
    assert validate_controls({})["reason_code"] == "CONTROL_TOWER_SNAPSHOT_INVALID"


def test_slo_template_valid() -> None:
    ok, errors = validate_slo_policy(default_template())
    assert ok, errors


def test_slo_invalid_policy() -> None:
    ok, errors = validate_slo_policy('version: "1.0"\nslos:\n  - not_a_slo\n')
    assert ok is False
    assert any("unknown slo" in e for e in errors)


def test_slo_all_met_when_healthy() -> None:
    result = evaluate_slos(_snapshot())
    assert result["breached_count"] == 0
    assert result["reason_code"] == "CONTROL_TOWER_SLO_READY"
    assert worst_slo_bucket(result) in ("low", "high")
    assert find_forbidden_keys(result) == []


def test_slo_breached_on_critical() -> None:
    result = evaluate_slos(_snapshot(exposure_bucket="critical"))
    breached = [s for s in result["slos"] if s["slo_status_bucket"] == "breached"]
    assert any(s["slo_category"] == "no_critical_unblocked_exposure_paths" for s in breached)
    assert result["reason_code"] == "CONTROL_TOWER_SLO_BREACHED"
    assert worst_slo_bucket(result) == "critical"


def test_slo_missing_evidence_and_freshness() -> None:
    result = evaluate_slos(_snapshot(
        source_categories_present=["exposure", "adr", "gateway"],
        evidence_freshness_bucket="expired"))
    statuses = {s["slo_category"]: s["slo_status_bucket"] for s in result["slos"]}
    assert statuses["no_agentic_pr_without_proof"] == "missing_evidence"
    assert statuses["no_proof_older_than_freshness_bucket"] == "breached"
    assert statuses["all_public_artifacts_source_free"] == "met"


def test_slo_uses_known_categories() -> None:
    for s in evaluate_slos(_snapshot())["slos"]:
        assert s["slo_category"] in POLICY_SLOS


def test_explains() -> None:
    assert "status buckets" in explain_controls(validate_controls(_snapshot())).lower()
    assert "status buckets" in explain_slos(evaluate_slos(_snapshot())).lower()
