"""Tests for the release risk profile (Phase 7)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.blast_radius import build_blast_radius
from codetrials.release_assurance.collect import collect_from_fixture, pr_header
from codetrials.release_assurance.model import build_candidate
from codetrials.release_assurance.risk_profile import build_risk_profile, explain_risk_profile
from codetrials.release_assurance.service_map import build_service_map

_FIXDIR = Path(__file__).resolve().parents[1] / "fixtures" / "releases"


def _profile(name: str):
    payload = json.loads((_FIXDIR / name).read_text(encoding="utf-8"))
    header = pr_header(payload)
    context = collect_from_fixture(_FIXDIR / name)
    candidate = build_candidate(header, context.context_hash, "repohash")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    return build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())


def test_docs_change_low_risk() -> None:
    profile = _profile("safe-docs-change.json")
    assert profile.overall_risk == "low"
    assert profile.recommended_strategy == "standard"


def test_payment_change_high_risk() -> None:
    profile = _profile("ai-pr-payment-change.json")
    assert profile.overall_risk in ("high", "critical")
    assert "PAYMENT_ROUTE_CHANGED" in profile.risk_factors
    assert "monitor_pack" in profile.required_controls


def test_auth_change_high_risk_missing_validation() -> None:
    profile = _profile("ai-auth-change.json")
    assert profile.overall_risk in ("high", "critical")
    assert "AUTH_ROUTE_CHANGED" in profile.risk_factors
    assert "MISSING_VALIDATION_PROOF" in profile.risk_factors
    assert "rollback_plan" in profile.required_controls


def test_missing_acv_is_critical() -> None:
    payload = json.loads((_FIXDIR / "ai-pr-payment-change.json").read_text(encoding="utf-8"))
    evidence = payload["evidence"]
    evidence["acv_package"] = {"present": False}
    from codetrials.release_assurance.collect import collect_from_payload

    header = pr_header(payload)
    context = collect_from_payload(payload)
    candidate = build_candidate(header, context.context_hash, "repo")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    profile = build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())
    assert profile.overall_risk == "critical"
    assert "MISSING_ACV_EVIDENCE" in profile.risk_factors


def test_public_safe_and_explain() -> None:
    profile = _profile("ai-pr-payment-change.json")
    blob = json.dumps(profile.to_dict())
    for forbidden in ("file_path", "username", "/users/"):
        assert forbidden not in blob
    assert "risk profile" in explain_risk_profile(profile).lower()
