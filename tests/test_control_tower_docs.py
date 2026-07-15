# pyright: reportMissingParameterType=false
"""Batch 17: v3.8 Control Tower documentation."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_management_doc_positions_complement_not_replace() -> None:
    text = _text("docs/architecture/continuous-agentic-exposure-management.md")
    assert "source-free" in text
    assert "does not replace" in text
    assert "not hosted saas" in text or "not a siem/soar" in text
    for tool in ("splunk", "datadog", "jira", "pagerduty"):
        assert tool in text, tool
    for step in ("snapshot", "drift", "control", "proof"):
        assert step in text, step


def test_snapshot_and_drift_docs() -> None:
    snap = _text("docs/architecture/control-tower-snapshot-engine.md")
    assert "13" in snap
    assert "re-hashed" in snap
    drift = _text("docs/architecture/risk-drift-detector.md")
    assert "buckets and hashes only" in drift
    assert "baseline creation" in drift


def test_control_and_slo_docs() -> None:
    controls = _text("docs/architecture/continuous-control-validation.md")
    assert "missing_evidence" in controls
    slo = _text("docs/architecture/agentic-policy-slo.md")
    assert "never fake" in slo
    assert "breached" in slo


def test_export_boundary_docs() -> None:
    exports = _text("docs/architecture/alert-ticket-export-boundaries.md")
    assert "not siem/soar/ticketing" in exports or "not siem/soar" in exports
    assert "never calls an external service" in exports or "no live delivery" in exports


def test_privacy_and_remediation_boundaries() -> None:
    privacy = _text("docs/security/control-tower-privacy-boundaries.md")
    assert "source-free" in privacy
    assert "threat model" in privacy
    assert "webhook" in privacy
    exports = _text("docs/security/control-tower-export-boundaries.md")
    assert "dry-run" in exports and "confirm-gated" in exports
    assert "never opens a real ticket" in exports


def test_demo_script_source_free_and_local() -> None:
    text = _text("docs/demo/control-tower-demo-script.md")
    assert "local_demo" in text
    assert "codetrials control-tower" in text
    assert "no external calls" in text or "makes no external calls" in text
    for banned in ("http://", "https://", "ghp_", "xoxb-", "hooks.slack.com"):
        assert banned not in text, banned


def test_readiness_doc_positioning() -> None:
    text = _text("docs/engineering/v3.8-control-tower-readiness.md")
    assert "v3.8 readiness" in text
    assert "does not replace" in text
    assert "never run" in text or "never runs a daemon" in text
