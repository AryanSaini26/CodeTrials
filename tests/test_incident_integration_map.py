from __future__ import annotations

from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_DOC = _ROOT / "docs" / "engineering" / "v1.7-ai-change-incident-forensics-integration-map.md"


def test_v1_7_incident_integration_map_exists_and_names_reuse_boundaries() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for phrase in (
        "Release attestation and evidence bundle",
        "ACV package and Agent Change Record",
        "AI-SBOM",
        "PR Firewall",
        "Policy proof",
        "Context proof",
        "Kernel proof",
        "Remediation proof",
        "Validation proof",
        "AppSec Digital Twin",
        "Intelligence Network",
    ):
        assert phrase in text


def test_v1_7_incident_integration_map_documents_duplicate_risks_and_demo_path() -> None:
    text = _DOC.read_text(encoding="utf-8")
    assert "Duplicate-risk areas" in text
    assert "Do not build a new observability backend" in text
    assert "Do not build a new incident-management system" in text
    assert "Minimum demo path" in text
    assert "codetrials incident ingest" in text
    assert "codetrials incident proof verify" in text
