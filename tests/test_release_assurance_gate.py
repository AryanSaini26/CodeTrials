# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the release gate evaluator (Phase 11)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.blast_radius import build_blast_radius
from codetrials.release_assurance.collect import collect_from_payload, pr_header
from codetrials.release_assurance.gate import GATE_DECISIONS, evaluate_gate, explain_gate
from codetrials.release_assurance.model import build_candidate
from codetrials.release_assurance.plan import build_plan
from codetrials.release_assurance.policy import compile_policy
from codetrials.release_assurance.risk_profile import build_risk_profile
from codetrials.release_assurance.service_map import build_service_map

_FIXDIR = Path(__file__).resolve().parents[1] / "fixtures" / "releases"


def _pipeline(name: str, *, tweak=None, monitor=False, rollback=False, mode="enforce"):
    payload = json.loads((_FIXDIR / name).read_text(encoding="utf-8"))
    if tweak is not None:
        tweak(payload)
    header = pr_header(payload)
    context = collect_from_payload(payload)
    candidate = build_candidate(header, context.context_hash, "repo")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    profile = build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict())
    plan = build_plan(profile.to_dict(), compile_policy(Path(".")))
    return evaluate_gate(candidate.to_dict(), context.to_dict(), profile.to_dict(),
                         plan.to_dict(), mode=mode,
                         monitor_pack_present=monitor, rollback_plan_present=rollback)


def test_docs_change_allowed() -> None:
    result = _pipeline("safe-docs-change.json")
    assert result.decision == "release_allowed"
    assert result.reason_codes == ()


def test_payment_change_allowed_with_monitoring() -> None:
    # Payment fixture has an approval and validation proof; with monitors+rollback present
    # it should be allowed with monitoring rather than blocked.
    result = _pipeline("ai-pr-payment-change.json", monitor=True, rollback=True)
    assert result.decision == "release_allowed_with_monitoring"
    assert "PAYMENT_ROUTE_CHANGED" in result.reason_codes


def test_missing_acv_blocked() -> None:
    def drop_acv(payload):
        payload["evidence"]["acv_package"] = {"present": False}

    result = _pipeline("ai-pr-payment-change.json", tweak=drop_acv, monitor=True, rollback=True)
    assert result.decision == "release_blocked"
    assert "MISSING_ACV_EVIDENCE" in result.reason_codes


def test_missing_monitor_pack_blocks_sensitive() -> None:
    result = _pipeline("ai-pr-payment-change.json", monitor=False, rollback=True)
    assert result.decision == "release_blocked"
    assert "MONITOR_PACK_MISSING" in result.reason_codes


def test_auth_change_requires_approval() -> None:
    # Auth fixture has approved=false, so it cannot soften to allowed-with-monitoring.
    result = _pipeline("ai-auth-change.json", monitor=True, rollback=True)
    assert result.decision == "release_requires_approval"
    assert "AUTH_ROUTE_CHANGED" in result.reason_codes


def test_modes_and_enforcement() -> None:
    observe = _pipeline("ai-pr-payment-change.json", monitor=False, mode="observe")
    assert observe.enforced is False
    enforce = _pipeline("ai-pr-payment-change.json", monitor=False, mode="enforce")
    assert enforce.enforced is True
    assert enforce.decision in GATE_DECISIONS


def test_explain_and_public_safe() -> None:
    result = _pipeline("ai-pr-payment-change.json", monitor=True, rollback=True)
    assert "Release gate" in explain_gate(result)
    blob = json.dumps(result.to_dict())
    for forbidden in ("file_path", "username", "/users/", "pr_body"):
        assert forbidden not in blob
