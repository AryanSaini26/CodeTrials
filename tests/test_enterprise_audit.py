# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: enterprise append-only audit log."""

from __future__ import annotations

from codetrials.enterprise.audit_log import (
    build_chain,
    build_from_artifacts,
    log_is_safe,
    make_event,
    parse_jsonl,
    render_jsonl,
    summarize,
    verify_chain,
)
from codetrials.enterprise.common import find_forbidden_keys


def _sample_events() -> list[dict[str, object]]:
    return build_chain([
        make_event("enterprise_initialized", timestamp="t0"),
        make_event("policy_evaluated", decision="gateway_allow", timestamp="t1"),
        make_event("action_blocked", decision="gateway_dataflow_blocked",
                   reason_codes=["GATEWAY_SECRET_TO_NETWORK_BLOCKED"], timestamp="t2"),
    ])


def test_chain_builds_and_verifies() -> None:
    events = _sample_events()
    assert events[0]["prev_hash"] == ""
    assert events[1]["prev_hash"] == events[0]["event_hash"]
    result = verify_chain(events)
    assert result["valid"] is True
    assert result["event_count"] == 3


def test_tampered_event_fails_verification() -> None:
    events = _sample_events()
    events[1]["decision"] = "gateway_block"  # tamper without recomputing hashes
    result = verify_chain(events)
    assert result["valid"] is False
    assert result["broken_at"] == 1


def test_tampered_last_event_fails() -> None:
    events = _sample_events()
    events[-1]["decision"] = "gateway_allow"
    assert verify_chain(events)["valid"] is False


def test_deleted_event_fails() -> None:
    events = _sample_events()
    del events[1]
    assert verify_chain(events)["valid"] is False


def test_jsonl_roundtrip() -> None:
    events = _sample_events()
    parsed = parse_jsonl(render_jsonl(events))
    assert verify_chain(parsed)["valid"] is True


def test_summary_and_privacy() -> None:
    events = _sample_events()
    summary = summarize(events)
    assert summary["event_count"] == 3
    assert summary["chain_valid"] is True
    assert "action_blocked" in summary["event_type_counts"]
    assert log_is_safe(events)
    assert find_forbidden_keys(summary) == []


def test_build_from_artifacts() -> None:
    artifacts = {
        "enterprise-inventory.json": {"inventory_id": "ctentinv_x"},
        "evaluation.json": {"evaluation_id": "ctenteval_x",
                            "worst_decision": "gateway_dataflow_blocked",
                            "reason_codes": ["GATEWAY_SECRET_TO_NETWORK_BLOCKED"]},
    }
    events = build_from_artifacts(artifacts)
    assert verify_chain(events)["valid"] is True
    assert any(e["event_type"] == "action_blocked" for e in events)
    assert log_is_safe(events)
