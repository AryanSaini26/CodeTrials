from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_DOC = _ROOT / "docs" / "engineering" / "v1.8-agentops-control-plane-integration-map.md"


def test_v1_8_agentops_integration_map_exists_and_names_reuse_boundaries() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for phrase in (
        "codetrials.mining.git_history",
        "codetrials.agents.presets",
        "codetrials.risk.engine",
        "codetrials.policy.engine",
        "codetrials.runtime.sessions",
        "codetrials.kernel",
        "codetrials.context_firewall",
        "codetrials.release_assurance",
        "codetrials.incident",
        "codetrials.intelligence.contribution",
        "release_assurance.attestation",
    ):
        assert phrase in text


def test_v1_8_agentops_integration_map_documents_duplicate_risks_and_demo_path() -> None:
    text = _DOC.read_text(encoding="utf-8")
    assert "Duplicate-risk areas" in text
    assert "DO NOT REBUILD" in text
    assert "Do-not-rebuild list" in text
    assert "Minimum end-to-end demo path" in text
    assert "agentops init" in text
    assert "proof verify" in text
    assert "Privacy boundaries" in text
