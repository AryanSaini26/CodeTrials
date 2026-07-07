# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 41: ADR documentation existence and safety."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/agent-detection-response.md",
    "docs/architecture/adr-telemetry-model.md",
    "docs/architecture/adr-session-model.md",
    "docs/architecture/adr-detection-engine.md",
    "docs/architecture/adr-correlation-graph.md",
    "docs/security/adr-threat-model.md",
    "docs/security/adr-detection-catalog.md",
    "docs/security/adr-response-actions.md",
    "docs/security/adr-evidence-and-proof.md",
    "docs/integrations/adr-github-mcp-ci.md",
    "docs/integrations/adr-soc-siem-exports.md",
    "docs/deployment/adr-continuous-monitoring.md",
    "docs/demo/adr-demo-script.md",
    "docs/engineering/v2.5-agent-detection-response-readiness.md",
)


def test_all_docs_exist() -> None:
    for rel in _DOCS:
        assert (_REPO / rel).is_file(), rel


def test_threat_model_no_harmful_steps() -> None:
    text = (_REPO / "docs/security/adr-threat-model.md").read_text(encoding="utf-8")
    assert "does not contain, generate, or document" in text.lower() or (
        "no malware" in text.lower())
    assert "confirm-gated" in text.lower()


def test_docs_do_not_overclaim_realtime() -> None:
    arch = (_REPO / "docs/architecture/agent-detection-response.md").read_text(encoding="utf-8")
    assert "real-time production" in arch.lower()
    monitoring = (
        _REPO / "docs/deployment/adr-continuous-monitoring.md").read_text(encoding="utf-8")
    assert "external ci" in monitoring.lower()


def test_docs_are_public_safe() -> None:
    for rel in _DOCS:
        text = (_REPO / rel).read_text(encoding="utf-8").lower()
        assert "password:" not in text
        assert "secret_value" not in text
