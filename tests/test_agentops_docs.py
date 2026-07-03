from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/agentops-control-plane.md",
    "docs/architecture/agent-trust-router.md",
    "docs/architecture/early-warning-monitor.md",
    "docs/architecture/agentops-evidence-flow.md",
    "docs/reliability/agent-trust-model.md",
    "docs/reliability/task-routing-policy.md",
    "docs/reliability/prefix-risk-monitoring.md",
    "docs/reliability/agent-switching-and-human-handoff.md",
    "docs/security/agentops-threat-model.md",
    "docs/security/agentops-redaction-boundaries.md",
    "docs/security/agentops-proof-format.md",
    "docs/integrations/github-agentops-comments.md",
    "docs/demo/agentops-demo-script.md",
    "docs/engineering/v1.8-agentops-control-plane-readiness.md",
    "docs/engineering/v1.8-agentops-control-plane-integration-map.md",
)


def test_all_agentops_docs_exist() -> None:
    for relative in _DOCS:
        path = _ROOT / relative
        assert path.is_file(), relative
        assert path.read_text(encoding="utf-8").strip(), f"{relative} is empty"


def test_threat_model_and_redaction_are_honest() -> None:
    threat = (_ROOT / "docs/security/agentops-threat-model.md").read_text(encoding="utf-8")
    assert "HMAC-SHA256" in threat
    assert "not a global ranking" in threat
    redaction = (_ROOT / "docs/security/agentops-redaction-boundaries.md").read_text(
        encoding="utf-8")
    assert "raw_private_ref" in redaction
    assert "aggregate-only" in redaction


def test_proof_format_documents_signing() -> None:
    text = (_ROOT / "docs/security/agentops-proof-format.md").read_text(encoding="utf-8")
    assert "CODETRIALS_AGENTOPS_KEY" in text
    assert "ctagentopspf_" in text


def test_demo_script_no_overclaim() -> None:
    text = (_ROOT / "docs/demo/agentops-demo-script.md").read_text(encoding="utf-8")
    assert "does not auto-run agents" in text
    assert "No production, customer, or revenue" in text
