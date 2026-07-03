# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps intervention engine (Phase 14)."""

from __future__ import annotations

import json

from codetrials.agentops.intervention import (
    apply_intervention,
    build_intervention,
    explain_intervention,
    intervention_from_dict,
)
from codetrials.agentops.monitor import MonitorResult


def _monitor(decision: str, confidence: str = "high", reasons=()) -> MonitorResult:
    return MonitorResult(
        monitor_result_id="ctmon_x", session_id="s", mode="enforce", enforced=True,
        decision=decision, signals=(), reason_codes=tuple(reasons), confidence=confidence,
        prefix_features_hash="h", evidence_hashes={"prefix_features": "h"}, created_at="t",
    )


def test_continue_maps_to_continue() -> None:
    intervention = build_intervention(_monitor("monitor_continue"))
    assert intervention.action == "continue"
    assert intervention.requires_confirmation is False


def test_warn_maps_to_warn() -> None:
    assert build_intervention(_monitor("monitor_warn")).action == "warn"


def test_block_maps_to_block_and_confirms() -> None:
    intervention = build_intervention(_monitor("monitor_block"))
    assert intervention.action == "block"
    assert intervention.requires_confirmation is True


def test_pause_maps_to_pause() -> None:
    intervention = build_intervention(_monitor("monitor_pause", confidence="high"))
    assert intervention.action == "pause"


def test_low_confidence_pause_escalates_to_human() -> None:
    intervention = build_intervention(_monitor("monitor_pause", confidence="low"))
    assert intervention.action == "require_human"
    assert intervention.requires_confirmation is True


def test_rollback_and_switch() -> None:
    assert build_intervention(_monitor("monitor_rollback_attempt")).action == "rollback_attempt"
    assert build_intervention(_monitor("monitor_switch_agent", confidence="high")).action == \
        "switch_agent"


def test_apply_dry_run_and_confirm() -> None:
    intervention = build_intervention(_monitor("monitor_block"))
    dry = apply_intervention(intervention, confirm=False)
    assert dry.applied is False
    assert "--confirm" in dry.note
    live = apply_intervention(intervention, confirm=True)
    assert live.applied is True
    assert "does not auto-execute" in live.note


def test_non_mutating_applies_without_confirm() -> None:
    intervention = build_intervention(_monitor("monitor_continue"))
    assert apply_intervention(intervention, confirm=False).applied is True


def test_roundtrip_and_public_safe() -> None:
    intervention = build_intervention(
        _monitor("monitor_pause", reasons=("EARLY_WARNING_CI_TOUCH",)))
    restored = intervention_from_dict(intervention.to_dict())
    assert restored.action == intervention.action
    blob = json.dumps(intervention.to_dict())
    for forbidden in ("/Users/", "prompt", "diff"):
        assert forbidden not in blob
    assert "Intervention" in explain_intervention(intervention)
