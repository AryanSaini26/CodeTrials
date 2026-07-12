# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: agentic context linker."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change.common import find_forbidden_keys, sign_canonical
from codetrials.change.context import explain_context, link_context, link_from_base


def _signed(payload: dict[str, object]) -> dict[str, object]:
    body = {k: v for k, v in payload.items() if k != "signature"}
    return {**body, "signature": sign_canonical(body)}


def _full_area_files() -> dict[str, dict[str, object]]:
    store = "\n".join(
        json.dumps({"event": {"session_hash": "s1", "trace_id": "t1", "tool_category": "network",
                              "permission_category": "network_access"}})
        for _ in range(2))
    return {
        "sensor": {"sensor-event-store.jsonl": store,
                   "mcp-auth-check.json": {"risk_bucket": "high"},
                   "sensor-proof.json": _signed({"proof_id": "ctsensorpf_1"})},
        "gateway": {"call-decision.json": {"decision_category": "approval_required"},
                    "gateway-proof.json": _signed({"proof_id": "ctgwpf_1"})},
        "adr": {"adr-incidents.json": {"incidents": [{"severity": "critical"}]},
                "adr-proof.json": _signed({"proof_id": "ctadrpf_1"})},
        "trust": {"gap-analysis.json": {"gaps": [{"severity": "critical"}]},
                  "trust-proof.json": _signed({"proof_id": "cttrustpf_1"})},
    }


def test_full_context_links_and_is_source_free() -> None:
    context = link_context(_full_area_files(), change_hash="ch1")
    assert context["linked_area_count"] == 4
    assert context["mcp_posture_bucket"] == "high"
    assert context["gateway_decision_bucket"] == "approval_required"
    assert context["adr_detection_bucket"] == "critical"
    assert context["trust_gap_bucket"] == "critical"
    assert context["tool_categories"] == ["network"]
    assert len(context["linked_artifact_hashes"]) == 4
    assert find_forbidden_keys(context) == []


def test_missing_all_is_context_missing() -> None:
    context = link_context({}, warnings=["sensor missing"])
    assert context["state"] == "change_context_missing"
    assert context["reason_code"] == "CHANGE_CONTEXT_MISSING"


def test_partial_context_warns() -> None:
    partial = {"sensor": _full_area_files()["sensor"]}
    context = link_context(partial, warnings=["gateway missing", "adr missing"])
    assert context["linked_area_count"] == 1
    assert context["gateway_decision_bucket"] == "missing"
    assert len(context["warnings"]) == 2


def test_link_from_base(tmp_path: Path) -> None:
    base = tmp_path / ".codetrials"
    sensor = base / "sensor" / "latest"
    sensor.mkdir(parents=True)
    (sensor / "sensor-proof.json").write_text(
        json.dumps(_signed({"proof_id": "ctsensorpf_x"})), encoding="utf-8")
    context = link_from_base(base, change_hash="ch")
    assert context["linked_area_count"] == 1
    assert "gateway artifacts missing" in context["warnings"]
    assert find_forbidden_keys(context) == []


def test_explain() -> None:
    assert "area(s) linked" in explain_context(link_context(_full_area_files()))
