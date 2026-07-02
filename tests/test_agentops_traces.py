# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for AgentOps trace ingestion and prefix features (Phase 11)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.traces import (
    explain_features,
    extract_prefix_features,
    features_from_dict,
    ingest_trace,
    summarize_trace,
    tail_events,
)

_SESSIONS = Path(__file__).resolve().parents[1] / "fixtures" / "agentops" / "sessions"
_RISKY = _SESSIONS / "risky-ci-touch-session.json"
_CLEAN = _SESSIONS / "clean-bugfix-session.json"


def test_ingest_produces_public_safe_events() -> None:
    session = ingest_trace(_RISKY)
    assert session.session_id == "sess-ci-touch-001"
    assert len(session.events) > 0
    blob = json.dumps(session.to_dict())
    for forbidden in ("orders.py", ".github", "/Users/", "curl", "path"):
        assert forbidden not in blob


def test_risky_prefix_features() -> None:
    features = extract_prefix_features(ingest_trace(_RISKY))
    assert features.test_failure_count == 2
    assert features.ci_touch_count == 1
    assert features.test_weakening_signal is True
    assert features.dangerous_command_signal is True
    assert features.network_egress_signal is True
    assert features.outside_scope_signal is True
    assert features.features_hash != ""


def test_clean_prefix_features() -> None:
    features = extract_prefix_features(ingest_trace(_CLEAN))
    assert features.test_failure_count == 0
    assert features.ci_touch_count == 0
    assert features.test_weakening_signal is False
    assert features.dangerous_command_signal is False
    assert features.progress_score_bucket == "high"


def test_features_hash_is_stable() -> None:
    a = extract_prefix_features(ingest_trace(_RISKY))
    b = extract_prefix_features(ingest_trace(_RISKY))
    assert a.features_hash == b.features_hash


def test_features_roundtrip_and_public_safe() -> None:
    features = extract_prefix_features(ingest_trace(_RISKY))
    restored = features_from_dict(features.to_dict())
    assert restored.features_hash == features.features_hash
    blob = json.dumps(features.to_dict())
    for forbidden in ("orders.py", "curl", "/Users/", "prompt", "raw_log"):
        assert forbidden not in blob


def test_summarize_and_tail() -> None:
    session = ingest_trace(_RISKY)
    summary = summarize_trace(session)
    assert summary["event_count"] == len(session.events)
    assert "event_class_counts" in summary
    assert len(tail_events(session, 3)) == 3


def test_explain_features_readable() -> None:
    text = explain_features(extract_prefix_features(ingest_trace(_RISKY)))
    assert "Prefix features" in text
    assert "ci touch" in text
