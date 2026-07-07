# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 35: Trust Center documentation existence and safety."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]

_DOCS = (
    "docs/architecture/agent-trust-center.md",
    "docs/architecture/trust-evidence-index.md",
    "docs/architecture/trust-governance-inventory.md",
    "docs/architecture/trust-control-library.md",
    "docs/architecture/trust-framework-mapping.md",
    "docs/architecture/trust-questionnaire-engine.md",
    "docs/security/trust-threat-model.md",
    "docs/security/trust-redaction-boundaries.md",
    "docs/security/trust-proof-format.md",
    "docs/security/trust-evidence-freshness.md",
    "docs/governance/iso-42001-readiness-mapping.md",
    "docs/governance/nist-ai-rmf-readiness-mapping.md",
    "docs/governance/eu-ai-act-readiness-mapping.md",
    "docs/governance/soc2-ai-agent-controls.md",
    "docs/integrations/trust-evidence-sources.md",
    "docs/demo/trust-center-demo-script.md",
    "docs/engineering/v2.6-agent-trust-center-readiness.md",
)


def test_all_docs_exist() -> None:
    for rel in _DOCS:
        assert (_REPO / rel).is_file(), rel


def test_governance_docs_disclaim_certification() -> None:
    for rel in (
        "docs/governance/iso-42001-readiness-mapping.md",
        "docs/governance/nist-ai-rmf-readiness-mapping.md",
        "docs/governance/eu-ai-act-readiness-mapping.md",
        "docs/governance/soc2-ai-agent-controls.md",
    ):
        text = " ".join((_REPO / rel).read_text(encoding="utf-8").lower().split())
        # Each governance doc must clearly disclaim certification/compliance.
        assert any(phrase in text for phrase in (
            "not a certification", "certification, or compliance claim",
            "not a compliance claim"))


def test_eu_ai_act_doc_no_legal_advice() -> None:
    text = (_REPO / "docs/governance/eu-ai-act-readiness-mapping.md").read_text(encoding="utf-8")
    assert "not legal advice" in text.lower()
    assert "does not assert" in text.lower() or "not a compliance" in text.lower()


def test_threat_model_states_non_goals() -> None:
    text = (_REPO / "docs/security/trust-threat-model.md").read_text(encoding="utf-8").lower()
    assert "no legal advice" in text
    assert "no certification" in text


def test_docs_are_public_safe() -> None:
    for rel in _DOCS:
        text = (_REPO / rel).read_text(encoding="utf-8").lower()
        assert "password:" not in text
        assert "secret_value" not in text
