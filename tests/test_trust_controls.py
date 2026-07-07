# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7-8: control library and evaluation."""

from __future__ import annotations

from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import (
    evaluate_controls,
    evaluate_single,
    explain_evaluation,
    render_evaluation_html,
)
from codetrials.trust.controls import catalog, export_library, get_control, validate_library
from codetrials.trust.reasons import CONTROL_CATEGORIES


def _entry(source: str, category: str, proof_status: str = "valid",
           freshness: str = "fresh", eid: str = "") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": proof_status,
            "freshness_bucket": freshness, "artifact_hash": f"h_{source}_{category}",
            "evidence_id": eid or f"e_{source}_{category}"}


def _index(*entries: dict[str, object]) -> dict[str, object]:
    return {"entries": list(entries)}


# --- library ----------------------------------------------------------------

def test_library_validates() -> None:
    ok, errors = validate_library()
    assert ok, errors
    assert len(catalog()) == len(CONTROL_CATEGORIES)


def test_export_and_lookup() -> None:
    payload = export_library()
    assert payload["count"] == len(catalog())
    assert get_control("gateway_enforcement_control") is not None
    assert get_control("nope") is None


def test_every_control_has_evidence_and_frameworks() -> None:
    for spec in catalog():
        assert spec.evidence_requirements
        assert spec.framework_tags
        assert spec.description


# --- evaluation -------------------------------------------------------------

def test_missing_evidence_is_missing() -> None:
    artifact = evaluate_controls(_index())
    assert artifact["state"] == "trust_controls_gap"
    gate = next(r for r in artifact["results"] if r["control_id"] == "gateway_enforcement_control")
    assert gate["status"] == "missing"
    assert "TRUST_EVIDENCE_MISSING" in gate["reason_codes"]


def test_valid_fresh_evidence_satisfied() -> None:
    artifact = evaluate_controls(_index(_entry("gateway", "proof")))
    gate = next(r for r in artifact["results"] if r["control_id"] == "gateway_enforcement_control")
    assert gate["status"] == "satisfied"
    assert gate["coverage_bucket"] == "high"


def test_invalid_proof_partial() -> None:
    artifact = evaluate_controls(_index(_entry("gateway", "proof", proof_status="invalid")))
    gate = next(r for r in artifact["results"] if r["control_id"] == "gateway_enforcement_control")
    assert gate["status"] == "partial"
    assert "TRUST_CONTROL_GAP" in gate["reason_codes"]


def test_stale_evidence_status() -> None:
    index = _index(_entry("gateway", "proof", freshness="stale"))
    artifact = evaluate_controls(index)
    gate = next(r for r in artifact["results"] if r["control_id"] == "gateway_enforcement_control")
    assert gate["status"] == "stale"
    assert "TRUST_EVIDENCE_STALE" in gate["reason_codes"]


def test_freshness_report_override() -> None:
    index = _index(_entry("gateway", "proof", freshness="fresh", eid="e1"))
    freshness = {"results": [{"evidence_id": "e1", "freshness_bucket": "stale"}]}
    artifact = evaluate_controls(index, freshness)
    gate = next(r for r in artifact["results"] if r["control_id"] == "gateway_enforcement_control")
    assert gate["status"] == "stale"


def test_single_control_evaluation() -> None:
    result = evaluate_single("redteam_validation_control", _index(_entry("redteam", "proof")))
    assert result is not None
    assert result["status"] == "satisfied"
    assert evaluate_single("nope", _index()) is None


def test_evaluation_explain_and_privacy() -> None:
    artifact = evaluate_controls(_index(_entry("gateway", "proof")))
    assert find_forbidden_keys(artifact) == []
    info = explain_evaluation(artifact)
    assert info["forbidden_keys"] == []
    html = render_evaluation_html(artifact)
    assert "control evaluation" in html
    assert "not compliance certifications" in html
