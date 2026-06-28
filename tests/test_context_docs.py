from __future__ import annotations

from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]

_DOCS = [
    "docs/security/context-firewall-threat-model.md",
    "docs/security/mcp-tool-poisoning.md",
    "docs/security/context-provenance-graph.md",
    "docs/security/influence-analysis.md",
    "docs/security/context-proof-format.md",
    "docs/security/context-redaction-boundaries.md",
    "docs/architecture/zero-trust-agent-context-firewall.md",
    "docs/demo/context-firewall-demo-script.md",
    "docs/engineering/v1.2-context-firewall-readiness.md",
    "docs/engineering/v1.2-context-firewall-integration-map.md",
]


@pytest.mark.parametrize("doc", _DOCS)
def test_doc_exists_and_nonempty(doc: str) -> None:
    path = _ROOT / doc
    assert path.is_file(), f"missing doc: {doc}"
    assert len(path.read_text(encoding="utf-8")) > 200


def test_threat_model_states_limitations() -> None:
    text = (_ROOT / "docs/security/context-firewall-threat-model.md").read_text(encoding="utf-8")
    assert "Limitations" in text or "limitations" in text
    assert "does not guarantee" in text


def test_redaction_doc_lists_forbidden() -> None:
    text = (_ROOT / "docs/security/context-redaction-boundaries.md").read_text(encoding="utf-8")
    assert "Never in public artifacts" in text
    assert "secrets" in text
