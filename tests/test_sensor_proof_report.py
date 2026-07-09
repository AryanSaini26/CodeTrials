# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 13: sensor proof + report."""

from __future__ import annotations

from pathlib import Path

from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.proof import (
    REQUIRED_ARTIFACTS,
    build_proof,
    explain_proof,
    missing_required,
    proof_from_dict,
    verify_proof,
)
from codetrials.sensor.report import (
    REPORT_SECTIONS,
    build_report_data,
    render_html,
    render_markdown,
)


def _artifacts() -> dict[str, object]:
    return {
        "agent-telemetry-schema.json": {"schema": "codetrials-agent-telemetry"},
        "sensor-privacy-policy.yaml": "profile: source_free\n",
        "github-events.json": {"event_count": 2},
        "mcp-events.json": {"event_count": 3},
        "ci-events.json": {"event_count": 4},
        "local-agent-events.json": {"event_count": 1},
        "agent-traces.jsonl": "a\nb\nc\n",
        "privacy-check.json": {"accepted": 10, "rejected_count": 0},
        "sensor-event-store.jsonl": "x\ny\nz\n",
        "otel-export.json": {"resourceSpans": []},
        "replay-result.json": {"replay_status": "complete"},
        "gateway-sensor-feed.json": {"entry_count": 6},
        "adr-sensor-feed.json": {"entry_count": 6},
        "trust-sensor-feed.json": {"entry_count": 4},
        "sensor-report.html": "<html></html>",
    }


def test_proof_generates_and_verifies() -> None:
    proof = build_proof(_artifacts())
    assert verify_proof(proof) is True
    assert proof.sensor_state == "sensor_event_store_valid"
    assert proof.proof_id.startswith("ctsensorpf_")
    assert find_forbidden_keys(proof.to_dict()) == []
    assert "valid" in explain_proof(proof)


def test_tampered_artifacts_fail() -> None:
    proof = build_proof(_artifacts())
    for field in ("event_store_hash", "privacy_policy_hash", "exports_hash"):
        tampered = proof.to_dict()
        tampered[field] = "deadbeef"
        assert verify_proof(proof_from_dict(tampered)) is False


def test_missing_signature_and_required() -> None:
    proof = build_proof(_artifacts())
    unsigned = proof.to_dict()
    unsigned["signature"] = ""
    assert verify_proof(proof_from_dict(unsigned)) is False
    assert missing_required({"agent-traces.jsonl": "x"}) != []
    assert set(missing_required({})) == set(REQUIRED_ARTIFACTS)


def test_proof_bundle(tmp_path: Path) -> None:
    from codetrials.sensor.proof import bundle_proof

    proof = build_proof(_artifacts())
    out = bundle_proof(proof, tmp_path / "bundle.zip")
    assert out.is_file()


def test_report_sections_and_privacy() -> None:
    data = build_report_data(_artifacts(), proof_valid=True)
    assert set(REPORT_SECTIONS).issuperset({"executive_summary", "proof_verification"})
    md = render_markdown(data)
    html = render_html(data)
    assert "Telemetry sources" in md
    assert "CodeTrials sensor report" in html
    assert "Source-free" in html
    assert find_forbidden_keys(data) == []


def test_report_declares_limitations() -> None:
    data = build_report_data(_artifacts(), proof_valid=True)
    limitations = " ".join(str(x) for x in data["limitations"]).lower()
    assert "observe-first" in limitations
    assert "not production or customer" in limitations
