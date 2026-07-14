# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: risk drift detector."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.drift import compare, explain_drift, validate_drift

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "control_tower"


def _snapshot(**buckets: object) -> dict[str, object]:
    base: dict[str, object] = {
        "snapshot_hash": buckets.pop("hash", "h"),
        "source_categories_present": ["exposure", "identity", "mcp_trust", "change", "trust"],
        "exposure_bucket": "low", "identity_risk_bucket": "low", "mcp_risk_bucket": "low",
        "change_risk_bucket": "low", "live_risk_bucket": "low", "trust_gap_bucket": "low",
        "gateway_control_bucket": "full", "adr_detection_bucket": "full",
        "proof_status_buckets": {},
    }
    base.update(buckets)
    return base


def test_no_drift_when_unchanged() -> None:
    prev = _snapshot()
    cur = _snapshot(hash="h2")
    result = compare(prev, cur)
    assert result["drift_count"] == 0
    assert result["worst_drift_severity_bucket"] == "none"
    assert result["reason_code"] == "CONTROL_TOWER_DRIFT_READY"
    assert find_forbidden_keys(result) == []


def test_worsening_risk_creates_drift() -> None:
    prev = _snapshot()
    cur = _snapshot(hash="h2", exposure_bucket="high", identity_risk_bucket="critical")
    result = compare(prev, cur)
    cats = {f["drift_category"] for f in result["findings"]}
    assert "new_unblocked_exposure_path" in cats
    assert "new_high_risk_agent" in cats
    assert result["worst_drift_severity_bucket"] == "critical"


def test_proof_failure_is_critical() -> None:
    prev = _snapshot(proof_status_buckets={"exposure": "valid"})
    cur = _snapshot(hash="h2", proof_status_buckets={"exposure": "invalid"})
    result = compare(prev, cur)
    cats = {f["drift_category"] for f in result["findings"]}
    assert "new_proof_failure" in cats
    assert "CONTROL_TOWER_DRIFT_CRITICAL" in result["reason_codes"]
    assert result["reason_code"] == "CONTROL_TOWER_DRIFT_CRITICAL"


def test_coverage_loss_creates_drift() -> None:
    prev = _snapshot()
    cur = _snapshot(hash="h2", adr_detection_bucket="none")
    result = compare(prev, cur)
    cats = {f["drift_category"] for f in result["findings"]}
    assert "new_adr_incident_category" in cats


def test_missing_previous_is_baseline() -> None:
    result = compare(None, _snapshot())
    assert result["baseline"] is True
    assert result["drift_count"] == 0
    assert "baseline" in explain_drift(result).lower()


def test_missing_current_invalid() -> None:
    result = compare(_snapshot(), None)
    assert result["reason_code"] == "CONTROL_TOWER_SNAPSHOT_INVALID"


def test_findings_sorted_by_severity() -> None:
    from codetrials.control_tower.reasons import risk_rank
    cur = _snapshot(hash="h2", exposure_bucket="high", change_risk_bucket="medium",
                    proof_status_buckets={"exposure": "invalid"})
    findings = compare(_snapshot(), cur)["findings"]
    ranks = [risk_rank(f["drift_severity_bucket"]) for f in findings]
    assert ranks == sorted(ranks, reverse=True)


def test_drift_against_previous_fixture() -> None:
    previous = json.loads((_FIX / "snapshots" / "previous.json").read_text(encoding="utf-8"))
    current = {**previous, "snapshot_hash": "h_cur", "exposure_bucket": "critical"}
    result = compare(previous, current)
    assert validate_drift(result)["valid"] is True
    assert result["drift_count"] >= 1


def test_privacy_violation_flagged() -> None:
    result = validate_drift({"findings": [], "repo_name": "acme/app"})
    assert result["reason_code"] == "CONTROL_TOWER_PRIVACY_VIOLATION"


def test_no_leak() -> None:
    cur = _snapshot(hash="h2", exposure_bucket="high")
    blob = json.dumps(compare(_snapshot(), cur))
    for banned in ("acme", "http", "@"):
        assert banned not in blob
