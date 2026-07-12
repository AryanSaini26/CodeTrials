# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v3.3 integration map + Agentic Change Assurance skeleton."""

from __future__ import annotations

from pathlib import Path

from codetrials.change import reasons, store
from codetrials.change.common import find_forbidden_keys, sign_canonical, verify_signature

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_states_complement_not_replace() -> None:
    doc = _REPO / "docs/engineering/v3.3-agentic-change-control-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    assert "not a sast" in text or "not a scanner" in text
    for tool in ("snyk", "sonarqube", "semgrep", "github code scanning", "codeql", "dependabot"):
        assert tool in text, tool
    assert "sits above scanners" in text
    assert "agentic change assurance" in text
    assert "does not replace" in text or "not replace" in text
    for step in ("scanner evidence", "policy decision", "signed change assurance proof"):
        assert step in text, step


def test_reason_codes_and_states() -> None:
    assert len(reasons.CHANGE_REASON_CODES) == 16
    assert reasons.is_reason("CHANGE_PROOF_INVALID")
    proof_invalid = reasons.reason("CHANGE_PROOF_INVALID")
    assert proof_invalid is not None and proof_invalid.severity == "critical"
    assert set(reasons.RECOMMENDATION_STATES) == {
        "approve_with_evidence", "require_human_review", "block_until_fixed",
        "insufficient_evidence"}
    assert reasons.RECOMMENDATION_TO_STATE["block_until_fixed"] == "change_blocked_until_fixed"


def test_scanner_categories_do_not_run_scanners() -> None:
    for scanner in ("snyk", "sonarqube", "semgrep", "github_code_scanning", "codeql", "dependabot"):
        assert scanner in reasons.SCANNER_CATEGORIES


def test_store_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "change-record.json", {"change_hash": "abc"})
    assert store.load_latest(tmp_path, "change-record.json") == {"change_hash": "abc"}
    store.save_record(tmp_path, "records", "r1", {"a": 1})
    assert store.load_record(tmp_path, "records", "latest") == {"a": 1}
    assert store.doctor(tmp_path)["state"] in {
        "change_requires_review", "change_insufficient_evidence"}


def test_store_clean_confirm_gated(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.is_initialized(tmp_path)
    store.clean(tmp_path, confirm=True)
    assert not store.is_initialized(tmp_path)


def test_signing_boundary_shared() -> None:
    payload = {"change_hash": "abc", "recommendation": "approve_with_evidence"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"change_hash": "x"}, sig)
    assert find_forbidden_keys(payload) == []
