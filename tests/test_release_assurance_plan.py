"""Tests for the release plan generator (Phase 9)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.blast_radius import build_blast_radius
from codetrials.release_assurance.collect import collect_from_fixture, pr_header
from codetrials.release_assurance.model import build_candidate
from codetrials.release_assurance.plan import (
    build_plan,
    explain_plan,
    plan_from_dict,
    validate_plan,
)
from codetrials.release_assurance.policy import compile_policy
from codetrials.release_assurance.risk_profile import build_risk_profile
from codetrials.release_assurance.service_map import build_service_map

_FIXDIR = Path(__file__).resolve().parents[1] / "fixtures" / "releases"


def _profile(name: str) -> dict[str, object]:
    payload = json.loads((_FIXDIR / name).read_text(encoding="utf-8"))
    header = pr_header(payload)
    context = collect_from_fixture(_FIXDIR / name)
    candidate = build_candidate(header, context.context_hash, "repo")
    blast = build_blast_radius(header, build_service_map(header).to_dict())
    return build_risk_profile(candidate.to_dict(), context.to_dict(), blast.to_dict()).to_dict()


def _policy(tmp_path: Path) -> dict[str, object]:
    return compile_policy(tmp_path)


def test_docs_change_standard_plan(tmp_path: Path) -> None:
    plan = build_plan(_profile("safe-docs-change.json"), _policy(tmp_path))
    assert plan.strategy == "standard"
    assert plan.rollback_required is False


def test_payment_change_canary_plan(tmp_path: Path) -> None:
    plan = build_plan(_profile("ai-pr-payment-change.json"), _policy(tmp_path))
    assert plan.strategy in ("canary", "manual_approval")
    assert "payment_failure_rate" in plan.required_monitors
    assert plan.rollback_required is True


def test_missing_evidence_block_plan(tmp_path: Path) -> None:
    plan = build_plan(_profile("ai-pr-payment-change.json"), _policy(tmp_path),
                      missing_required_evidence=True)
    assert plan.strategy == "block"


def test_explicit_strategy_override(tmp_path: Path) -> None:
    plan = build_plan(_profile("safe-docs-change.json"), _policy(tmp_path), strategy="blue_green")
    assert plan.strategy == "blue_green"


def test_plan_validates_and_roundtrips(tmp_path: Path) -> None:
    plan = build_plan(_profile("ai-auth-change.json"), _policy(tmp_path))
    assert validate_plan(plan) == []
    assert plan_from_dict(plan.to_dict()) == plan


def test_auth_change_requires_approval(tmp_path: Path) -> None:
    plan = build_plan(_profile("ai-auth-change.json"), _policy(tmp_path))
    assert "security_owner" in plan.required_approvals
    assert "auth_failure_rate" in plan.required_monitors


def test_explain_and_public_safe(tmp_path: Path) -> None:
    plan = build_plan(_profile("ai-pr-payment-change.json"), _policy(tmp_path))
    assert "Strategy" in explain_plan(plan)
    blob = json.dumps(plan.to_dict())
    for forbidden in ("file_path", "username", "/users/"):
        assert forbidden not in blob
