# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 3: Evidence adapters and assessment-to-contract conversion."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.contracts import adapters, conversion
from codetrials.contracts.common import sign_canonical
from codetrials.contracts.privacy import assert_contract_public_artifact, find_raw_contract_keys
from codetrials.contracts.reasons import EVIDENCE_ADAPTERS


def _seed(root: Path, area: str, *, valid: bool = True) -> None:
    latest = root / ".codetrials" / area / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    body = {"proof_status": "valid" if valid else "invalid", "overall_risk_bucket": "high"}
    signed = {**body, "proof_signature": sign_canonical(body)} if valid else body
    name = {"control-tower": "control-tower-proof.json", "identity": "identity-proof.json",
            "mcp-trust": "mcp-trust-proof.json", "exposure": "exposure-proof.json",
            "change": "change-proof.json"}.get(area, "proof.json")
    (latest / name).write_text(json.dumps(signed), encoding="utf-8")


def test_adapters_missing_are_source_free(tmp_path: Path) -> None:
    evidence = adapters.collect(tmp_path)
    assert set(evidence) == set(EVIDENCE_ADAPTERS)
    for summary in evidence.values():
        assert summary.present is False
        assert summary.proof_status_bucket == "missing"
    public = adapters.collect_public(tmp_path)
    assert find_raw_contract_keys(public) == []
    assert_contract_public_artifact(public, source="evidence.json")


def test_adapter_reads_present_proof(tmp_path: Path) -> None:
    _seed(tmp_path, "control-tower")
    summary = adapters.collect_one(tmp_path, "control_tower")
    assert summary.present is True
    assert summary.proof_status_bucket == "valid"
    assert summary.risk_bucket == "high"


def test_adapter_flags_invalid_proof(tmp_path: Path) -> None:
    _seed(tmp_path, "change", valid=False)
    summary = adapters.collect_one(tmp_path, "change")
    assert summary.proof_status_bucket == "invalid"
    assert "CONTRACT_PROOF_INVALID" in summary.reason_codes


def test_adapter_tolerates_bad_json(tmp_path: Path) -> None:
    latest = tmp_path / ".codetrials" / "identity" / "latest"
    latest.mkdir(parents=True)
    (latest / "identity-proof.json").write_text("{ not json", encoding="utf-8")
    summary = adapters.collect_one(tmp_path, "identity")
    assert summary.present is False


def test_baseline_source_free(tmp_path: Path) -> None:
    _seed(tmp_path, "control-tower")
    _seed(tmp_path, "identity")
    baseline = conversion.build_baseline(tmp_path)
    assert baseline["connected_count"] >= 2
    assert baseline["baseline_hash"]
    assert find_raw_contract_keys(baseline) == []
    assert_contract_public_artifact(baseline, source="baseline.json")


def test_recommendation_only_supported_and_available(tmp_path: Path) -> None:
    _seed(tmp_path, "control-tower")
    _seed(tmp_path, "identity")
    rec = conversion.recommend_objectives(tmp_path, "continuous-assurance")
    # identity + control_tower present -> some required; missing adapters -> optional
    assert rec["required_objectives"]
    assert rec["optional_objectives"]
    assert_contract_public_artifact(rec, source="recommendation.json")


def test_contract_from_assessment_keeps_supported(tmp_path: Path) -> None:
    _seed(tmp_path, "control-tower")
    _seed(tmp_path, "identity")
    _seed(tmp_path, "mcp-trust")
    contract = conversion.contract_from_assessment(tmp_path, profile="github-mcp-ci")
    from codetrials.contracts.schema import validate_contract

    assert validate_contract(contract)["valid"]
    assert contract["objectives"]


def test_proposal_source_free_and_no_agreement(tmp_path: Path) -> None:
    _seed(tmp_path, "control-tower")
    proposal = conversion.build_proposal(tmp_path)
    assert "no_guarantee_of_security" in proposal["explicit_exclusions"]
    assert proposal["proposal_hash"]
    assert_contract_public_artifact(proposal, source="proposal.json")
