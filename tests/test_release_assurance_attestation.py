# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the release attestation (Phase 16)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from codetrials.release_assurance.attestation import (
    AttestationError,
    attestation_from_dict,
    build_release_attestation,
    verify_release_attestation,
)

_CAND: dict[str, object] = {"release_candidate_id": "ctrel_x", "evidence_context_hash": "h"}
_GATE: dict[str, object] = {"decision": "release_allowed_with_monitoring",
                            "reason_codes": ["PAYMENT_ROUTE_CHANGED", "CANARY_REQUIRED"]}


def _attestation(**overrides):
    base = dict(
        candidate=_CAND, evidence={"a": 1}, risk_profile={"overall_risk": "high"},
        blast_radius={"overall": "high"}, plan={"strategy": "canary"}, gate_result=_GATE,
        monitor_pack={"monitors": ["error_rate"]}, outcome={"decision": "release_outcome_healthy"},
        rollback_plan={"rollback_type": "revert_pr"},
    )
    base.update(overrides)
    return build_release_attestation(**base)


def test_build_and_verify() -> None:
    attestation = _attestation()
    assert attestation.attestation_id.startswith("ctrelatt_")
    assert attestation.decision == "release_allowed_with_monitoring"
    assert verify_release_attestation(attestation) is True


def test_requires_candidate_and_gate() -> None:
    with pytest.raises(AttestationError):
        build_release_attestation(
            candidate=None, evidence=None, risk_profile=None, blast_radius=None,
            plan=None, gate_result=None, monitor_pack=None, outcome=None, rollback_plan=None,
        )


def test_tampered_risk_profile_fails() -> None:
    attestation = _attestation()
    tampered = replace(attestation, risk_profile_hash="deadbeef")
    assert verify_release_attestation(tampered) is False


def test_tampered_gate_result_fails() -> None:
    attestation = _attestation()
    tampered = replace(attestation, gate_result_hash="deadbeef")
    assert verify_release_attestation(tampered) is False


def test_tampered_outcome_fails() -> None:
    attestation = _attestation()
    tampered = replace(attestation, outcome_hash="deadbeef")
    assert verify_release_attestation(tampered) is False


def test_roundtrip_and_public_safe() -> None:
    attestation = _attestation()
    blob = json.dumps(attestation.to_dict())
    restored = attestation_from_dict(json.loads(blob))
    assert verify_release_attestation(restored) is True
    for forbidden in ("file_path", "username", "/users/", "pr_body", "https://"):
        assert forbidden not in blob


def test_missing_optional_artifacts_still_verifies() -> None:
    attestation = build_release_attestation(
        candidate=_CAND, evidence=None, risk_profile=None, blast_radius=None,
        plan=None, gate_result=_GATE, monitor_pack=None, outcome=None, rollback_plan=None,
    )
    assert attestation.outcome_hash == ""
    assert verify_release_attestation(attestation) is True
