# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5-6: governance inventory and coverage."""

from __future__ import annotations

from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.coverage import COVERAGE_DIMENSIONS, analyze_coverage, explain_coverage
from codetrials.trust.inventory import build_inventory, explain_inventory, render_inventory_html
from codetrials.trust.reasons import INVENTORY_CATEGORIES


def _entry(source: str, category: str, proof_status: str = "unknown") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category,
            "proof_status": proof_status, "artifact_hash": f"h_{source}_{category}"}


def _index(*entries: dict[str, object]) -> dict[str, object]:
    return {"entries": list(entries)}


def _full_index() -> dict[str, object]:
    entries: list[dict[str, object]] = []
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops")
    for source in sources:
        entries.append(_entry(source, "proof", "valid"))
    entries.append(_entry("enterprise", "audit_log"))
    entries.append(_entry("gateway", "policy"))
    entries.append(_entry("adr", "incident"))
    return {"entries": entries}


# --- inventory --------------------------------------------------------------

def test_empty_inventory_partial() -> None:
    inv = build_inventory(_index())
    assert inv["state"] == "trust_inventory_partial"
    assert "TRUST_INVENTORY_PARTIAL" in inv["reason_codes"]
    assert find_forbidden_keys(inv) == []


def test_full_inventory_complete_or_near() -> None:
    inv = build_inventory(_full_index())
    assert inv["present_count"] >= 12
    categories = {i["category"] for i in inv["items"]}
    assert categories == set(INVENTORY_CATEGORIES)


def test_valid_proof_gives_high_coverage() -> None:
    inv = build_inventory(_index(_entry("redteam", "proof", "valid")))
    redteam_suite = next(i for i in inv["items"] if i["category"] == "redteam_suite")
    assert redteam_suite["coverage_bucket"] == "high"
    assert redteam_suite["present"] is True


def test_unknown_assets_represented() -> None:
    inv = build_inventory(_index(_entry("unknown", "readiness")))
    unknown = next(i for i in inv["items"] if i["category"] == "unknown")
    assert unknown["present"] is True
    assert unknown["coverage_bucket"] == "unknown"


def test_inventory_explain_and_render() -> None:
    inv = build_inventory(_full_index())
    info = explain_inventory(inv)
    assert info["forbidden_keys"] == []
    html = render_inventory_html(inv)
    assert "governance inventory" in html


def test_inventory_malformed_safe() -> None:
    inv = build_inventory({"entries": "not a list"})
    assert inv["present_count"] == 0


# --- coverage ---------------------------------------------------------------

def test_coverage_dimensions_complete() -> None:
    report = analyze_coverage(build_inventory(_full_index()))
    assert set(report["dimensions"]) == set(COVERAGE_DIMENSIONS)


def test_high_coverage() -> None:
    report = analyze_coverage(build_inventory(_full_index()))
    assert report["overall_bucket"] in ("high", "medium")


def test_unknown_assets_lower_confidence() -> None:
    inv = build_inventory(_index(_entry("unknown", "readiness")))
    report = analyze_coverage(inv)
    assert report["unknown_assets_present"] is True
    assert report["confidence"] == "low"


def test_low_coverage_when_empty() -> None:
    report = analyze_coverage(build_inventory(_index()))
    assert report["overall_bucket"] in ("low", "unknown")
    info = explain_coverage(report)
    assert "overall_bucket" in info
