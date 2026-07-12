# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9: SLSA-inspired agentic change provenance export."""

from __future__ import annotations

import json

from codetrials.change.common import find_forbidden_keys
from codetrials.change.provenance import (
    PREDICATE_TYPE,
    explain_provenance,
    export_provenance,
    validate_provenance,
)


def _artifacts() -> dict[str, object]:
    return {
        "change-record.json": {"change_hash": "c", "change_id": "ctchg_1",
                               "agent_category": "claude_code", "change_type_category": "bugfix"},
        "change-policy-decision.json": {"recommendation": "require_human_review",
                                        "decision_state": "change_requires_review",
                                        "confidence_bucket": "medium"},
        "change-evidence-bundle.json": {"scanner_evidence_hash": "sh",
                                        "linked_proof_hashes": ["p1", "p2"]},
        "scanner-evidence.json": {"overall_status_bucket": "warning"},
    }


def test_provenance_is_slsa_inspired_not_certified() -> None:
    prov = export_provenance(_artifacts())
    assert prov["predicateType"] == PREDICATE_TYPE
    assert prov["slsa_inspired"] is True
    assert prov["slsa_certified"] is False
    assert "not SLSA-certified" in str(prov["note"])
    assert prov["label"] == "local_demo"
    assert validate_provenance(prov)["valid"] is True
    assert find_forbidden_keys(prov) == []


def test_carries_decision_and_hashes() -> None:
    prov = export_provenance(_artifacts())
    assert prov["policy_decision"] == "require_human_review"
    run = prov["runDetails"]["resolvedEvidenceHashes"]
    assert run["linked_proofs"] == ["p1", "p2"]


def test_certified_true_is_invalid() -> None:
    prov = export_provenance(_artifacts())
    assert validate_provenance({**prov, "slsa_certified": True})["valid"] is False


def test_missing_artifacts_still_exports() -> None:
    prov = export_provenance({})
    assert prov["slsa_certified"] is False
    assert validate_provenance(prov)["valid"] is True


def test_privacy_and_malformed() -> None:
    assert validate_provenance("garbage")["valid"] is False
    prov = export_provenance(_artifacts())
    result = validate_provenance({**prov, "repo_name": "acme/app"})
    assert result["reason_code"] == "CHANGE_PRIVACY_VIOLATION"


def test_explain() -> None:
    text = explain_provenance(export_provenance(_artifacts()))
    assert "not SLSA-certified" in text
    assert find_forbidden_keys(json.loads(json.dumps(export_provenance(_artifacts())))) == []
