# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 22: WorkGraph evidence and audit model."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.evidence import (
    build_evidence,
    bundle_evidence,
    evidence_from_dict,
    verify_evidence_bundle,
)
from tests.workgraph_fixtures import artifacts


def _artifacts_map(arts):
    return {"requirement": arts.requirement, "impact_analysis": arts.impact,
            "workgraph": arts.workgraph, "node_routing": arts.routing,
            "node_results": arts.run, "node_verification": arts.node_verification}


def test_evidence_manifest_and_bundle(tmp_path: Path) -> None:
    arts = artifacts("feature")
    evidence = build_evidence("ctwg_x", _artifacts_map(arts))
    assert evidence.artifact_hashes
    assert not evidence.missing_required
    assert find_forbidden_keys(evidence.to_dict()) == []
    assert evidence_from_dict(evidence.to_dict()).evidence_id == evidence.evidence_id
    bundle = bundle_evidence(evidence, _artifacts_map(arts), tmp_path / "b.zip")
    assert verify_evidence_bundle(bundle)["verified"] is True


def test_missing_required_reported() -> None:
    evidence = build_evidence("ctwg_x", {"requirement": {"a": 1}})
    assert "workgraph" in evidence.missing_required


def test_tampered_bundle_fails(tmp_path: Path) -> None:
    arts = artifacts("feature")
    evidence = build_evidence("ctwg_x", _artifacts_map(arts))
    bundle = bundle_evidence(evidence, _artifacts_map(arts), tmp_path / "b.zip")
    # Rewrite one artifact so its hash no longer matches the manifest.
    data = bundle.read_bytes()
    with zipfile.ZipFile(bundle, "a") as archive:
        archive.writestr("artifacts/workgraph.json", json.dumps({"tampered": True}))
    result = verify_evidence_bundle(bundle)
    assert result["verified"] is False
    assert data  # sanity
