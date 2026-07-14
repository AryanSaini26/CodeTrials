# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 1: v3.6 integration map + Agent Identity Fabric skeleton."""

from __future__ import annotations

from pathlib import Path

from codetrials.identity import reasons, store
from codetrials.identity.common import find_forbidden_keys, sign_canonical, verify_signature

_REPO = Path(__file__).resolve().parents[1]


def test_integration_map_states_complement_not_replace() -> None:
    doc = _REPO / "docs/engineering/v3.6-agent-identity-integration-map.md"
    assert doc.is_file()
    text = " ".join(doc.read_text(encoding="utf-8").lower().split())
    assert "not iam" in text or "not an iam" in text
    for tool in ("okta", "microsoft entra", "hashicorp vault", "cyberark", "delinea"):
        assert tool in text, tool
    assert "does not replace" in text
    assert "source-free authorization evidence" in text
    for step in ("authorization envelope", "delegation chain", "signed authorization proof"):
        assert step in text, step


def test_reason_codes_and_states() -> None:
    assert len(reasons.IDENTITY_REASON_CODES) == 31
    assert reasons.is_reason("IDENTITY_PROOF_INVALID")
    proof_invalid = reasons.reason("IDENTITY_PROOF_INVALID")
    assert proof_invalid is not None and proof_invalid.severity == "critical"
    assert set(reasons.RECOMMENDATION_STATES) == {
        "allow_with_evidence", "require_human_approval", "deny_until_fixed", "revoke_or_rotate",
        "insufficient_evidence"}
    assert reasons.RECOMMENDATION_TO_STATE["deny_until_fixed"] == "identity_block"


def test_store_roundtrip(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.is_initialized(tmp_path)
    store.save_latest(tmp_path, "agent-registry.json", {"agents": []})
    assert store.load_latest(tmp_path, "agent-registry.json") == {"agents": []}
    store.save_record(tmp_path, "agents", "a1", {"a": 1})
    assert store.load_record(tmp_path, "agents", "latest") == {"a": 1}
    assert store.doctor(tmp_path)["state"] in {"identity_warn", "identity_insufficient_evidence"}


def test_store_clean_confirm_gated(tmp_path: Path) -> None:
    store.init_layout(tmp_path)
    assert store.clean(tmp_path, confirm=False)
    assert store.is_initialized(tmp_path)
    store.clean(tmp_path, confirm=True)
    assert not store.is_initialized(tmp_path)


def test_signing_boundary_shared() -> None:
    payload = {"agent_identity_hash": "abc", "policy_decision": "identity_trusted"}
    sig = sign_canonical(payload)
    assert verify_signature(payload, sig)
    assert not verify_signature({"agent_identity_hash": "x"}, sig)
    assert find_forbidden_keys(payload) == []
