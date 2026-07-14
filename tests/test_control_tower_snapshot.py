# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3: posture snapshot model + source adapters."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.control_tower import adapters
from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.snapshot import (
    build_from_repo,
    explain_snapshot,
    validate_snapshot,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "control_tower"


def _write(root: Path, system: str, name: str, payload: object) -> None:
    latest = root / ".codetrials" / system / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / name).write_text(json.dumps(payload) + "\n", encoding="utf-8")


def _seed(root: Path) -> None:
    _write(root, "exposure", "exposure-scorecard.json", {"overall_exposure_bucket": "high"})
    _write(root, "exposure", "agentic-exposure-proof.json",
           {"proof_status": "exposure_proof_valid"})
    _write(root, "identity", "identity-policy-decision.json", {"overall_risk_bucket": "high"})
    _write(root, "identity", "identity-authorization-proof.json",
           {"proof_status": "identity_proof_valid"})
    _write(root, "mcp_trust", "mcp-policy-decision.json", {"risk_bucket": "medium"})
    _write(root, "change", "change-policy-decision.json", {"confidence_bucket": "medium"})
    _write(root, "gateway", "gateway-decision.json", {"gateway_decision_bucket": "low"})
    _write(root, "adr", "adr-detection.json", {"adr_detection_bucket": "low"})
    _write(root, "trust", "trust-gaps.json", {"trust_gap_bucket": "medium"})


def test_exposure_adapter_reads_bucket_and_proof(tmp_path: Path) -> None:
    _seed(tmp_path)
    summary = adapters.adapt_exposure(tmp_path)
    assert summary["present"] is True
    assert summary["risk_bucket"] == "high"
    assert summary["proof_status_bucket"] == "valid"


def test_missing_adapter_is_advisory(tmp_path: Path) -> None:
    for adapter in adapters.ADAPTERS.values():
        summary = adapter(tmp_path)
        assert summary["present"] is False
        assert summary["risk_bucket"] == "unknown"


def test_malformed_artifact_handled(tmp_path: Path) -> None:
    latest = tmp_path / ".codetrials" / "exposure" / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    (latest / "exposure-scorecard.json").write_text("{bad", encoding="utf-8")
    assert adapters.adapt_exposure(tmp_path)["present"] is False


def test_snapshot_builds_source_free(tmp_path: Path) -> None:
    _seed(tmp_path)
    snapshot = build_from_repo(tmp_path, period="weekly")
    assert snapshot["reason_code"] == "CONTROL_TOWER_SNAPSHOT_READY"
    assert "exposure" in snapshot["source_categories_present"]
    assert snapshot["exposure_bucket"] == "high"
    assert snapshot["overall_risk_bucket"] == "high"
    assert validate_snapshot(snapshot)["valid"] is True
    assert find_forbidden_keys(snapshot) == []


def test_snapshot_records_present_and_missing(tmp_path: Path) -> None:
    _seed(tmp_path)
    snapshot = build_from_repo(tmp_path)
    assert "sensor" in snapshot["source_categories_missing"]
    assert snapshot["gateway_control_bucket"] == "full"
    assert snapshot["adr_detection_bucket"] == "full"


def test_empty_repo_insufficient() -> None:
    snapshot = build_from_repo("/tmp/nonexistent-control-tower-repo")
    assert snapshot["reason_code"] == "CONTROL_TOWER_SNAPSHOT_INVALID"
    assert snapshot["source_categories_present"] == []


def test_snapshot_no_leak(tmp_path: Path) -> None:
    _seed(tmp_path)
    blob = json.dumps(build_from_repo(tmp_path))
    for banned in ("acme", "http", "@"):
        assert banned not in blob


def test_privacy_violation_flagged() -> None:
    result = validate_snapshot({"source_categories_present": ["exposure"], "snapshot_hash": "h",
                                "repo_name": "acme/app"})
    assert result["reason_code"] == "CONTROL_TOWER_PRIVACY_VIOLATION"


def test_previous_fixture_valid() -> None:
    snapshot = json.loads((_FIX / "snapshots" / "previous.json").read_text(encoding="utf-8"))
    assert validate_snapshot(snapshot)["valid"] is True
    assert find_forbidden_keys(snapshot) == []


def test_explain_source_free(tmp_path: Path) -> None:
    _seed(tmp_path)
    assert "buckets, hashes" in explain_snapshot(build_from_repo(tmp_path)).lower()
