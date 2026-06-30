"""Tests for the rollback plan generator (Phase 15)."""

from __future__ import annotations

import json

from codetrials.release_assurance.rollback import (
    build_rollback_plan,
    explain_rollback_plan,
    plan_from_dict,
    validate_rollback_plan,
)

_CAND: dict[str, object] = {"release_candidate_id": "ctrel_x", "evidence_context_hash": "h"}
_OUTCOME: dict[str, object] = {"reason_codes": ["POST_RELEASE_ERROR_SPIKE"]}


def test_feature_flag_disable() -> None:
    plan = build_rollback_plan(_CAND, {"feature_flag": "payments_v2"}, _OUTCOME)
    assert plan.rollback_type == "disable_feature_flag"
    assert plan.requires_confirmation is True
    assert "POST_RELEASE_ERROR_SPIKE" in plan.trigger_reason_codes


def test_revert_pr_when_available() -> None:
    plan = build_rollback_plan(_CAND, {"feature_flag": None, "rollback_available": True}, _OUTCOME)
    assert plan.rollback_type == "revert_pr"
    assert plan.steps


def test_manual_when_unavailable() -> None:
    plan = build_rollback_plan(_CAND, {"feature_flag": None, "rollback_available": False}, {})
    assert plan.rollback_type == "manual"
    assert plan.trigger_reason_codes == ()


def test_validate_and_roundtrip() -> None:
    plan = build_rollback_plan(_CAND, {"rollback_available": True}, _OUTCOME)
    assert validate_rollback_plan(plan) == []
    assert plan_from_dict(plan.to_dict()) == plan


def test_confirmation_required_invariant() -> None:
    plan = build_rollback_plan(_CAND, {"rollback_available": True}, _OUTCOME)
    assert plan.requires_confirmation is True
    assert any("never executes" in lim for lim in plan.limitations)


def test_public_safe_and_explain() -> None:
    plan = build_rollback_plan(_CAND, {"feature_flag": "f"}, _OUTCOME)
    blob = json.dumps(plan.to_dict())
    for forbidden in ("https://", "password", "/users/", "username"):
        assert forbidden not in blob
    assert "Rollback plan" in explain_rollback_plan(plan)
