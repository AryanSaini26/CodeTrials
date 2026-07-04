# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 38: v2.0 docs exist and avoid overclaiming autonomy."""

from __future__ import annotations

from pathlib import Path

_DOCS = (
    "docs/architecture/agentic-workgraph.md",
    "docs/architecture/workgraph-compiler.md",
    "docs/reliability/workgraph-execution.md",
    "docs/reliability/workgraph-verification.md",
    "docs/governance/verified-playbooks.md",
    "docs/security/workgraph-threat-model.md",
    "docs/security/workgraph-redaction-boundaries.md",
    "docs/security/workgraph-proof-format.md",
    "docs/demo/workgraph-demo-script.md",
    "docs/engineering/v2.0-agentic-workgraph-readiness.md",
)


def test_docs_exist() -> None:
    for rel in _DOCS:
        assert Path(rel).is_file(), rel


def test_redaction_doc_markers() -> None:
    text = Path("docs/security/workgraph-redaction-boundaries.md").read_text(encoding="utf-8")
    assert "find_forbidden_keys" in text
    assert "raw_private_ref" in text
    assert "public" in text.lower()


def test_threat_model_states_non_goals() -> None:
    text = Path("docs/security/workgraph-threat-model.md").read_text(encoding="utf-8").lower()
    assert "auto-merge" in text or "auto-deploy" in text
    assert "confirm-gated" in text
