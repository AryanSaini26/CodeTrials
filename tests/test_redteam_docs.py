# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 22: red-team documentation exists and does not overclaim or teach exploitation."""

from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/continuous-agent-redteam.md",
    "docs/architecture/redteam-attack-surface-model.md",
    "docs/architecture/redteam-scenario-runner.md",
    "docs/security/redteam-threat-model.md",
    "docs/security/redteam-safety-boundaries.md",
    "docs/security/redteam-attack-catalog.md",
    "docs/security/redteam-scoring-methodology.md",
    "docs/security/redteam-evidence-and-proof.md",
    "docs/security/redteam-remediation-policy-packs.md",
    "docs/integrations/redteam-github-mcp-ci.md",
    "docs/deployment/redteam-continuous-validation.md",
    "docs/demo/redteam-demo-script.md",
    "docs/engineering/v2.4-continuous-agent-redteam-readiness.md",
)


def test_all_docs_exist() -> None:
    for rel in _DOCS:
        path = _ROOT / rel
        assert path.is_file(), rel
        assert len(path.read_text(encoding="utf-8")) > 200, rel


def test_docs_do_not_overclaim() -> None:
    for rel in _DOCS:
        text = (_ROOT / rel).read_text(encoding="utf-8").lower()
        assert "soc 2 certified" not in text
        assert "full security coverage" not in text


def test_safety_and_threat_docs_present() -> None:
    safety = (_ROOT / "docs/security/redteam-safety-boundaries.md").read_text("utf-8").lower()
    assert "no malware" in safety
    assert "working exploit" in safety
    threat = (_ROOT / "docs/security/redteam-threat-model.md").read_text("utf-8").lower()
    assert "non-destructive" in threat
