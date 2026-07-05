# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: GitHub agent detection and PR-protection artifacts."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.github_agents import (
    AGENT_SIGNALS,
    detect_agents,
    explain_detection,
)
from codetrials.enterprise.github_artifacts import (
    COMMENT_MARKER,
    pr_protection_plan,
    render_check_run,
    render_pr_comment,
)
from codetrials.enterprise.github_events import ingest_events, normalize_ingested

_FIXTURE = (Path(__file__).resolve().parents[1]
            / "fixtures/enterprise/github/org-events.json")


def _detection() -> dict[str, object]:
    fixture = json.loads(_FIXTURE.read_text(encoding="utf-8"))
    return detect_agents(normalize_ingested(ingest_events(fixture)))


def test_detects_known_agent_pr() -> None:
    detection = _detection()
    assert detection["signal_counts"]["known"] >= 1
    assert detection["distinct_agent_identities"] >= 1


def test_ambiguous_and_none_present() -> None:
    detection = _detection()
    counts = detection["signal_counts"]
    # human comment => none; a bot without ai label => ambiguous somewhere
    assert counts["none"] >= 1
    assert set(counts) == set(AGENT_SIGNALS)


def test_conflicting_signal_is_ambiguous() -> None:
    from codetrials.enterprise.github_agents import event_signal

    # human author but AI label => conflicting => ambiguous
    conflicting = {"event_type": "pull_request", "author_type": "user",
                   "label_categories": ["ai_generated"]}
    assert event_signal(conflicting) == "ambiguous"


def test_unknown_signal_when_actor_unknown() -> None:
    from codetrials.enterprise.github_agents import event_signal

    assert event_signal({"event_type": "member", "actor_type": "unknown"}) == "unknown"


def test_explain_is_honest_and_safe() -> None:
    detection = _detection()
    text = explain_detection(detection)
    assert "ambiguous" in text
    assert "example-org" not in text


def test_detection_is_privacy_safe() -> None:
    assert find_forbidden_keys(_detection()) == []


def test_pr_protection_plan_maps_decisions() -> None:
    plan = pr_protection_plan()
    assert "gateway_dataflow_blocked" in plan["block_decisions"]
    assert "gateway_warn" in plan["warn_decisions"]
    assert "gateway_require_approval" in plan["approval_decisions"]
    assert "gateway_allow" in plan["pass_decisions"]
    assert find_forbidden_keys(plan) == []


def test_check_run_render_states() -> None:
    assert render_check_run({"worst_decision": "gateway_allow"})["conclusion"] == "success"
    assert render_check_run({"worst_decision": "gateway_warn"})["conclusion"] == "neutral"
    assert render_check_run(
        {"worst_decision": "gateway_dataflow_blocked"})["conclusion"] == "failure"
    approval = render_check_run({"worst_decision": "gateway_require_approval"})
    assert approval["conclusion"] == "action_required"
    assert find_forbidden_keys(approval) == []


def test_pr_comment_has_marker_and_is_safe() -> None:
    comment = render_pr_comment(
        {"worst_decision": "gateway_dataflow_blocked",
         "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]})
    assert COMMENT_MARKER in comment
    assert "BLOCK" in comment
    assert "GATEWAY_SECRET_TO_NETWORK_BLOCKED" in comment
