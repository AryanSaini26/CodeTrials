# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps early-warning rule engine (Phase 12)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.monitor import (
    MONITOR_MODES,
    evaluate_monitor,
    explain_monitor,
    monitor_from_dict,
)
from codetrials.agentops.traces import (
    PrefixFeatures,
    extract_prefix_features,
    ingest_trace,
)

_SESSIONS = Path(__file__).resolve().parents[1] / "fixtures" / "agentops" / "sessions"


def _features(**kw) -> PrefixFeatures:
    base = dict(
        session_id="s", test_failure_count=0, file_churn_count=1, sensitive_file_touch_count=0,
        ci_touch_count=0, test_weakening_signal=False, dependency_churn_signal=False,
        secret_access_signal=False, dangerous_command_signal=False, network_egress_signal=False,
        outside_scope_signal=False, cost_so_far_bucket="low", elapsed_time_bucket="low",
        progress_score_bucket="high", revert_loop_signal=False, install_loop_signal=False,
        similarity_to_failed_run_bucket="low", features_hash="h",
    )
    base.update(kw)
    return PrefixFeatures(**base)


def test_clean_trace_continues() -> None:
    result = evaluate_monitor(_features())
    assert result.decision == "monitor_continue"
    assert result.signals == ()


def test_test_weakening_pauses() -> None:
    result = evaluate_monitor(_features(test_weakening_signal=True))
    assert result.decision == "monitor_pause"
    assert "EARLY_WARNING_TEST_WEAKENING" in result.reason_codes
    assert result.confidence == "high"


def test_secret_access_blocks() -> None:
    result = evaluate_monitor(_features(secret_access_signal=True))
    assert result.decision == "monitor_block"
    assert "EARLY_WARNING_SECRET_ACCESS" in result.reason_codes


def test_ci_touch_warns() -> None:
    result = evaluate_monitor(_features(ci_touch_count=1))
    assert result.decision == "monitor_warn"
    assert "EARLY_WARNING_CI_TOUCH" in result.reason_codes


def test_low_progress_high_cost_warns() -> None:
    result = evaluate_monitor(_features(cost_so_far_bucket="high", progress_score_bucket="low"))
    assert result.decision == "monitor_warn"
    assert "EARLY_WARNING_LOW_PROGRESS_HIGH_COST" in result.reason_codes


def test_similar_failed_run_pauses() -> None:
    result = evaluate_monitor(_features(similarity_to_failed_run_bucket="high"))
    assert result.decision == "monitor_pause"
    assert "EARLY_WARNING_SIMILAR_TO_FAILED_RUN" in result.reason_codes


def test_outside_scope_pauses() -> None:
    result = evaluate_monitor(_features(outside_scope_signal=True))
    assert result.decision == "monitor_pause"
    assert "EARLY_WARNING_OUTSIDE_SCOPE_CHURN" in result.reason_codes


def test_dangerous_and_network_pause() -> None:
    assert evaluate_monitor(_features(dangerous_command_signal=True)).decision == "monitor_pause"
    assert evaluate_monitor(_features(network_egress_signal=True)).decision == "monitor_pause"


def test_most_restrictive_wins() -> None:
    result = evaluate_monitor(_features(ci_touch_count=1, secret_access_signal=True))
    assert result.decision == "monitor_block"


def test_modes_and_enforcement() -> None:
    for mode in MONITOR_MODES:
        result = evaluate_monitor(_features(secret_access_signal=True), mode=mode)
        assert result.mode == mode
        assert result.enforced is (mode == "enforce")
    assert evaluate_monitor(_features(), mode="bogus").mode == "enforce"


def test_risky_fixture_end_to_end() -> None:
    features = extract_prefix_features(ingest_trace(_SESSIONS / "risky-ci-touch-session.json"))
    result = evaluate_monitor(features, mode="enforce")
    assert result.decision in {"monitor_pause", "monitor_block"}
    assert "test_weakening" in result.signals


def test_clean_fixture_continues() -> None:
    features = extract_prefix_features(ingest_trace(_SESSIONS / "clean-bugfix-session.json"))
    assert evaluate_monitor(features).decision == "monitor_continue"


def test_roundtrip_and_public_safe() -> None:
    result = evaluate_monitor(_features(test_weakening_signal=True, ci_touch_count=1))
    restored = monitor_from_dict(result.to_dict())
    assert restored.decision == result.decision
    blob = json.dumps(result.to_dict())
    for forbidden in ("/Users/", "prompt", "diff", "orders.py"):
        assert forbidden not in blob
    assert "Monitor" in explain_monitor(result)
