# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3-4: evidence index and freshness engine."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from codetrials.gateway.common import sign_canonical
from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.evidence import (
    explain_index,
    find_evidence,
    index_evidence,
    verify_index,
)
from codetrials.trust.freshness import (
    DEFAULT_WINDOWS,
    compute_freshness,
    parse_policy,
    validate_policy,
)


def _signed_proof(created_at: str) -> dict[str, object]:
    body = {"proof_id": "p1", "created_at": created_at, "x_hash": "abc"}
    return {**body, "signature": sign_canonical(body)}


def _seed(base: Path, *, valid: bool = True, created_at: str | None = None) -> None:
    created_at = created_at or datetime.now(UTC).isoformat()
    gw = base / "gateway" / "latest"
    gw.mkdir(parents=True, exist_ok=True)
    proof = _signed_proof(created_at)
    if not valid:
        proof["x_hash"] = "tampered"  # body changed after signing -> invalid
    (gw / "gateway-proof.json").write_text(json.dumps(proof), encoding="utf-8")
    (gw / "gateway-policy.yaml").write_text("version: '1.0'\n", encoding="utf-8")
    ent = base / "enterprise" / "latest"
    ent.mkdir(parents=True, exist_ok=True)
    (ent / "audit-log.jsonl").write_text('{"event_category":"policy_decision"}\n', encoding="utf-8")


# --- evidence index ---------------------------------------------------------

def test_index_empty(tmp_path: Path) -> None:
    index = index_evidence(tmp_path, tmp_path)
    assert index["evidence_count"] == 0
    assert index["state"] == "trust_evidence_missing"
    assert find_forbidden_keys(index) == []


def test_index_finds_evidence(tmp_path: Path) -> None:
    _seed(tmp_path)
    index = index_evidence(tmp_path, tmp_path)
    assert index["evidence_count"] == 3
    assert index["proof_count"] == 1
    assert index["valid_proofs"] == 1
    categories = {e["evidence_category"] for e in index["entries"]}
    assert {"proof", "policy", "audit_log"} <= categories


def test_index_invalid_proof_honest(tmp_path: Path) -> None:
    _seed(tmp_path, valid=False)
    index = index_evidence(tmp_path, tmp_path)
    assert index["invalid_proofs"] == 1
    assert index["valid_proofs"] == 0


def test_index_verify_and_tamper(tmp_path: Path) -> None:
    _seed(tmp_path)
    index = index_evidence(tmp_path, tmp_path)
    assert verify_index(index)["valid"] is True
    index["entries"][0]["proof_status"] = "valid_but_edited"
    assert verify_index(index)["valid"] is False


def test_index_find_and_explain(tmp_path: Path) -> None:
    _seed(tmp_path)
    index = index_evidence(tmp_path, tmp_path)
    eid = index["entries"][0]["evidence_id"]
    assert find_evidence(index, eid) is not None
    info = explain_index(index)
    assert info["proof_count"] == 1
    assert info["forbidden_keys"] == []


def test_index_privacy(tmp_path: Path) -> None:
    _seed(tmp_path)
    index = index_evidence(tmp_path, tmp_path)
    assert "password" not in json.dumps(index)
    assert find_forbidden_keys(index) == []


# --- freshness --------------------------------------------------------------

def test_freshness_fresh(tmp_path: Path) -> None:
    _seed(tmp_path)
    index = index_evidence(tmp_path, tmp_path)
    report = compute_freshness(index, now=datetime.now(UTC))
    assert report["overall_bucket"] in ("fresh", "current")
    assert report["counts"]["fresh"] >= 1


def test_freshness_stale(tmp_path: Path) -> None:
    old = (datetime.now(UTC) - timedelta(days=400)).isoformat()
    _seed(tmp_path, created_at=old)
    index = index_evidence(tmp_path, tmp_path)
    report = compute_freshness(index, now=datetime.now(UTC))
    assert report["overall_bucket"] == "stale"
    assert "TRUST_EVIDENCE_STALE" in report["reason_codes"]


def test_freshness_unknown_when_no_timestamp(tmp_path: Path) -> None:
    index = {"entries": [{"evidence_id": "e1", "source_system": "gateway",
                          "evidence_category": "proof", "created_at": ""}]}
    report = compute_freshness(index, now=datetime.now(UTC))
    assert report["counts"]["unknown"] == 1


def test_policy_parse_and_validate() -> None:
    text = "version: '1.0'\nfreshness_windows:\n  adr_detection_run: '3d'\n  policy_review: '2w'\n"
    ok, errors = validate_policy(text)
    assert ok, errors
    windows = parse_policy(text)
    assert windows["adr_detection_run"] == 3
    assert windows["policy_review"] == 14
    # unspecified keys keep defaults
    assert windows["proof_verification"] == DEFAULT_WINDOWS["proof_verification"]


def test_policy_invalid_duration() -> None:
    ok, errors = validate_policy("freshness_windows:\n  proof_verification: 'soon'\n")
    assert not ok
    assert errors
