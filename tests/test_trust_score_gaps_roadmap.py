# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 12-14: trust score, gap analysis, and remediation roadmap."""

from __future__ import annotations

from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.gaps import analyze_gaps, explain_gaps, render_gaps_html
from codetrials.trust.roadmap import ROADMAP_SECTIONS, generate_roadmap, render_roadmap_html
from codetrials.trust.score import SCORE_DIMENSIONS, explain_score, render_score_html, score_trust


def _entry(source: str, category: str = "proof", proof: str = "valid",
           fresh: str = "fresh") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": proof,
            "freshness_bucket": fresh, "artifact_hash": f"h_{source}_{category}",
            "evidence_id": f"e_{source}_{category}"}


def _full_eval() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph", "agentops")
    entries = [_entry(s) for s in sources]
    entries += [_entry("enterprise", "audit_log", "unknown"),
                _entry("gateway", "policy", "unknown"),
                _entry("adr", "incident", "unknown")]
    return evaluate_controls({"entries": entries})


# --- score ------------------------------------------------------------------

def test_high_score_full_evidence() -> None:
    score = score_trust(_full_eval(),
                        inventory_coverage={"overall_bucket": "high"},
                        freshness={"overall_bucket": "fresh"},
                        framework_map={"state": "trust_framework_mapped"})
    assert score["overall_bucket"] in ("high", "medium")
    assert set(score["dimensions"]) == set(SCORE_DIMENSIONS)


def test_low_score_no_evidence() -> None:
    score = score_trust(evaluate_controls({"entries": []}))
    assert score["overall_bucket"] in ("low", "unknown")
    assert score["state"].startswith("trust_score_")


def test_critical_missing_prevents_high() -> None:
    # gateway present but adr/dataflow missing -> not high
    eval_partial = evaluate_controls({"entries": [_entry("gateway")]})
    score = score_trust(eval_partial, freshness={"overall_bucket": "fresh"})
    assert score["overall_bucket"] != "high"


def test_stale_lowers_confidence() -> None:
    score = score_trust(_full_eval(), freshness={"overall_bucket": "stale"})
    assert score["confidence"] == "low"


def test_score_explain_and_render() -> None:
    score = score_trust(_full_eval(), inventory_coverage={"overall_bucket": "high"})
    info = explain_score(score)
    assert "overall_bucket" in info
    html = render_score_html(score)
    assert "not a numeric" in html


# --- gaps -------------------------------------------------------------------

def test_gaps_from_missing_controls() -> None:
    analysis = analyze_gaps(evaluate_controls({"entries": []}))
    assert analysis["gap_count"] > 0
    for gap in analysis["gaps"]:
        assert gap["severity"] in ("low", "medium", "high", "critical")
        assert gap["framework_references"] is not None
        assert gap["recommended_remediation"]
        assert gap["reason_codes"]
    assert find_forbidden_keys(analysis) == []


def test_stale_evidence_gap() -> None:
    freshness = {"stale_evidence_ids": ["e1"]}
    analysis = analyze_gaps(_full_eval(), freshness=freshness)
    categories = {g["gap_category"] for g in analysis["gaps"]}
    assert "stale_evidence" in categories


def test_unknown_assets_gap() -> None:
    inventory = {"items": [{"category": "unknown", "present": True}]}
    analysis = analyze_gaps(_full_eval(), inventory=inventory)
    categories = {g["gap_category"] for g in analysis["gaps"]}
    assert "unknown_assets" in categories


def test_gaps_explain_and_render() -> None:
    analysis = analyze_gaps(evaluate_controls({"entries": []}))
    info = explain_gaps(analysis)
    assert info["forbidden_keys"] == []
    assert "governance gaps" in render_gaps_html(analysis)


# --- roadmap ----------------------------------------------------------------

def test_roadmap_prioritizes_high_severity() -> None:
    analysis = analyze_gaps(evaluate_controls({"entries": []}))
    roadmap = generate_roadmap(analysis)
    assert set(roadmap["sections"]) == set(ROADMAP_SECTIONS)
    assert roadmap["sections"]["next_7_days"]  # high-severity gaps land here


def test_roadmap_report() -> None:
    analysis = analyze_gaps(evaluate_controls({"entries": []}))
    html = render_roadmap_html(generate_roadmap(analysis))
    assert "governance roadmap" in html
    assert "next_7_days" in html


def test_roadmap_empty_when_no_gaps() -> None:
    roadmap = generate_roadmap({"gaps": []})
    assert roadmap["gap_count"] == 0
    assert roadmap["sections"]["next_7_days"] == []
