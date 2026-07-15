# pyright: reportMissingParameterType=false
"""Batch 17: v3.9 Evidence Router documentation."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_architecture_doc_positions_complement_not_replace() -> None:
    text = _text("docs/architecture/enterprise-evidence-router.md")
    assert "source-free evidence router" in text
    assert "not a siem" in text
    assert "does not replace" in text
    for tool in ("splunk", "elastic", "datadog", "jira", "linear", "pagerduty", "slack"):
        assert tool in text, tool
    assert "reuses" in text


def test_pipeline_and_ocsf_ecs_docs() -> None:
    pipeline = _text("docs/architecture/evidence-routing-pipeline.md")
    for step in ("finding", "evidence", "normalize", "preview", "export proof"):
        assert step in pipeline, step
    model = _text("docs/architecture/ocsf-ecs-export-model.md")
    assert "codetrials" in model
    assert "not a live provider payload" in model or "not live provider payloads" in model


def test_workflow_and_export_proof_docs() -> None:
    workflow = _text("docs/architecture/security-workflow-integrations.md")
    assert "capability registry" in workflow
    assert "env-variable names only" in workflow or "env-variable name" in workflow
    proof = _text("docs/architecture/export-proof-model.md")
    assert "what would be routed" in proof
    assert "not global runtime safety" in proof


def test_privacy_and_export_boundary_docs() -> None:
    privacy = _text("docs/security/evidence-router-privacy-boundaries.md")
    assert "source-free" in privacy
    assert "threat model" in privacy
    assert "webhook" in privacy
    exports = _text("docs/security/integration-export-boundaries.md")
    assert "preview-first" in exports
    assert "not a siem/soar/ticketing" in exports or "not a siem" in exports


def test_live_export_confirm_gate_doc() -> None:
    text = _text("docs/security/live-export-confirm-gates.md")
    assert "dry-run" in text and "confirm-gated" in text
    assert "no network call" in text or "no live network calls in tests" in text
    assert "environment-variable" in text or "environment variable" in text


def test_demo_script_source_free_and_local() -> None:
    text = _text("docs/demo/evidence-router-demo-script.md")
    assert "local_demo" in text
    assert "codetrials evidence-router" in text
    assert "no external calls" in text
    for banned in ("ghp_", "xoxb-", "hooks.slack.com"):
        assert banned not in text, banned


def test_readiness_doc_positioning() -> None:
    text = _text("docs/engineering/v3.9-evidence-router-readiness.md")
    assert "v3.9" in text
    assert "does not replace" in text
    assert "never runs a daemon" in text or "never run" in text
