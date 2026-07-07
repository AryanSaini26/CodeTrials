# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 9-11: framework library, mapping, and internal policy."""

from __future__ import annotations

from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.framework_map import map_custom_policy, map_framework, render_mapping_html
from codetrials.trust.frameworks import catalog, export_library, get_framework, validate_library
from codetrials.trust.policy_template import (
    default_template,
    parse_objectives,
    validate_template,
)


def _entry(source: str, category: str = "proof") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": "valid",
            "freshness_bucket": "fresh", "artifact_hash": f"h_{source}",
            "evidence_id": f"e_{source}"}


def _all_valid_eval() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops")
    entries = [_entry(s) for s in sources]
    entries.append({"source_system": "enterprise", "evidence_category": "audit_log",
                    "proof_status": "unknown", "freshness_bucket": "fresh",
                    "artifact_hash": "h_audit", "evidence_id": "e_audit"})
    entries.append({"source_system": "gateway", "evidence_category": "policy",
                    "proof_status": "unknown", "freshness_bucket": "fresh",
                    "artifact_hash": "h_pol", "evidence_id": "e_pol"})
    entries.append({"source_system": "adr", "evidence_category": "incident",
                    "proof_status": "unknown", "freshness_bucket": "fresh",
                    "artifact_hash": "h_inc", "evidence_id": "e_inc"})
    return evaluate_controls({"entries": entries})


# --- library ----------------------------------------------------------------

def test_library_validates() -> None:
    ok, errors = validate_library()
    assert ok, errors
    assert len(catalog()) == 10


def test_frameworks_labeled_readiness_not_certification() -> None:
    for spec in catalog():
        d = spec.to_dict()
        assert d["label"] == "readiness_mapping"
        assert "not a certification" in d["disclaimer"].lower()
    assert "certification" in export_library()["disclaimer"].lower()


def test_framework_id_alias() -> None:
    assert get_framework("iso_42001") is get_framework("iso-42001")


# --- mapping ----------------------------------------------------------------

def test_full_evidence_maps_iso() -> None:
    mapping = map_framework("iso-42001", _all_valid_eval())
    assert mapping["state"] in ("trust_framework_mapped", "trust_framework_gap")
    assert mapping["status_counts"].get("mapped", 0) >= 3
    assert find_forbidden_keys(mapping) == []


def test_missing_evidence_framework_gap() -> None:
    mapping = map_framework("nist-ai-rmf", evaluate_controls({"entries": []}))
    assert mapping["state"] == "trust_framework_gap"
    assert "TRUST_FRAMEWORK_GAP" in mapping["reason_codes"]
    statuses = {o["status"] for o in mapping["objectives"]}
    assert "missing" in statuses


def test_all_initial_frameworks_map() -> None:
    ev = _all_valid_eval()
    for spec in catalog():
        mapping = map_framework(spec.framework_id, ev)
        assert mapping["objective_count"] == len(spec.objectives)
        assert "certification" in mapping["disclaimer"].lower()


def test_unknown_framework_raises() -> None:
    import pytest

    with pytest.raises(ValueError):
        map_framework("not-a-framework", {})


def test_mapping_html_no_claims() -> None:
    html = render_mapping_html(map_framework("soc2-ai-agent-controls", _all_valid_eval()))
    assert "readiness" in html.lower()


# --- internal policy --------------------------------------------------------

def test_default_template_valid() -> None:
    ok, errors = validate_template(default_template())
    assert ok, errors


def test_template_rejects_unknown_control() -> None:
    text = ("version: '1.0'\nrequirements:\n  - id: x\n    title: X\n"
            "    controls: [not_a_control]\n")
    ok, errors = validate_template(text)
    assert not ok
    assert errors


def test_custom_policy_maps() -> None:
    objectives = parse_objectives(default_template())
    assert objectives
    mapping = map_custom_policy(objectives, _all_valid_eval())
    assert mapping["framework_id"] == "internal-ai-policy"
    assert mapping["objective_count"] == len(objectives)
