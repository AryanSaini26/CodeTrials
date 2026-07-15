# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Batch 3: Evidence Router finding model and evidence linker."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.evidence_router import evidence, finding
from codetrials.evidence_router.common import find_forbidden_keys, sign_canonical
from codetrials.evidence_router.privacy import find_raw_router_keys

_REPO = Path(__file__).resolve().parents[1]
_FIXTURES = _REPO / "fixtures" / "evidence_router" / "findings"


def _load(name: str) -> object:
    return json.loads((_FIXTURES / name).read_text(encoding="utf-8"))


def test_all_fixture_findings_ingest_and_validate() -> None:
    for path in sorted(_FIXTURES.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        normalized = finding.ingest_fixture(raw)
        result = finding.validate_finding(normalized)
        assert result["valid"], (path.name, result["errors"])
        assert normalized["finding_hash"]
        assert find_forbidden_keys(normalized) == []
        assert find_raw_router_keys(normalized) == []


def test_normalize_is_deterministic_and_clamps_categories() -> None:
    raw = _load("control-tower-critical.json")
    a = finding.normalize_finding(raw)
    b = finding.normalize_finding(raw)
    assert a["finding_hash"] == b["finding_hash"]
    weird = finding.normalize_finding(
        {"source_system_category": "martians", "finding_category": "bogus",
         "severity_bucket": "apocalyptic"})
    assert weird["source_system_category"] == "unknown"
    assert weird["finding_category"] == "unknown_finding"
    assert weird["severity_bucket"] == "unknown"


def test_source_adapters_cover_all_systems() -> None:
    for source in ("control_tower", "exposure", "identity", "mcp_trust", "change", "live",
                   "adr", "trust", "gateway"):
        f = finding.from_source(source, {"severity_bucket": "high", "artifact_hash": "h"})
        assert f["source_system_category"] == source
        assert finding.validate_finding(f)["valid"]


def test_malformed_and_private_findings_rejected() -> None:
    assert not finding.validate_finding("not a dict")["valid"]
    assert not finding.validate_finding({"schema_version": "1.0"})["valid"]
    private = {"schema_version": "1.0", "label": "x", "finding_hash": "h",
               "source_system_category": "control_tower", "finding_category": "risk_drift",
               "severity_bucket": "high", "webhook_url": "https://hooks.slack.com/x"}
    assert not finding.validate_finding(private)["valid"]


def test_evidence_link_missing_and_present(tmp_path: Path) -> None:
    normalized = finding.normalize_finding(_load("control-tower-critical.json"))
    # No subsystems present: linked 0, still validates because finding hash present.
    ev = evidence.link_evidence(tmp_path, normalized)
    assert ev["linked_count"] == 0
    assert evidence.validate_evidence(ev)["valid"]
    assert find_forbidden_keys(ev) == []
    # Add a control-tower proof and re-link.
    proof_dir = tmp_path / ".codetrials" / "control-tower" / "latest"
    proof_dir.mkdir(parents=True)
    body = {"artifact_hash": "abc", "kind": "control-tower-proof",
            "proof_status": "control_tower_proof_valid"}
    signed = {**body, "proof_signature": sign_canonical(body)}
    (proof_dir / "control-tower-proof.json").write_text(json.dumps(signed), encoding="utf-8")
    ev2 = evidence.link_evidence(tmp_path, normalized)
    assert ev2["linked_count"] == 1
    ct = next(link for link in ev2["links"] if link["evidence_source"] == "control_tower")
    assert ct["present"] is True
    assert ct["proof_status_bucket"] == "valid"


def test_evidence_missing_finding_hash_fails() -> None:
    ev = evidence.link_evidence(_REPO, {})
    result = evidence.validate_evidence(ev)
    assert not result["valid"]
    assert any("finding_hash" in e for e in result["errors"])
