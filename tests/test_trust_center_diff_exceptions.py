# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 17-19: Trust Center, diff, and exception register."""

from __future__ import annotations

from pathlib import Path

from codetrials.trust.center import (
    CENTER_SECTIONS,
    build_center_data,
    generate_package,
    render_html,
    render_markdown,
)
from codetrials.trust.common import find_forbidden_keys
from codetrials.trust.control_eval import evaluate_controls
from codetrials.trust.diff import DIFF_DIMENSIONS, diff_trust, render_diff_html
from codetrials.trust.exceptions import (
    active_exceptions,
    create_exception,
    expire_exception,
    get_exception,
    list_exceptions,
)


def _entry(source: str, category: str = "proof") -> dict[str, object]:
    return {"source_system": source, "evidence_category": category, "proof_status": "valid",
            "freshness_bucket": "fresh", "artifact_hash": f"h_{source}",
            "evidence_id": f"e_{source}"}


def _artifacts() -> dict[str, object]:
    sources = ("gateway", "enterprise", "redteam", "adr", "skillchain", "workgraph")
    evaluation = evaluate_controls({"entries": [_entry(s) for s in sources]})
    return {
        "control-evaluation.json": evaluation,
        "trust-score.json": {"overall_bucket": "medium", "confidence": "medium"},
        "framework-map.json": {"framework_id": "iso-42001", "state": "trust_framework_gap"},
        "gap-analysis.json": {"gap_count": 2, "gaps": [
            {"gap_category": "missing_dataflow_rule"}, {"gap_category": "stale_evidence"}]},
    }


# --- center -----------------------------------------------------------------

def test_center_data_and_privacy() -> None:
    data = build_center_data(_artifacts())
    assert data["state"] == "trust_center_ready"
    assert set(CENTER_SECTIONS) >= set(data["sections"])
    assert find_forbidden_keys(data) == []


def test_center_html_and_markdown_no_claims() -> None:
    data = build_center_data(_artifacts())
    html = render_html(data)
    md = render_markdown(data)
    assert "Trust Center" in html
    assert "not a certification" in html.lower()
    assert "not a certification" in md.lower()


def test_center_package(tmp_path: Path) -> None:
    data = build_center_data(_artifacts())
    out = generate_package(data, tmp_path / "tc")
    for name in ("trust-center.html", "trust-center.md", "trust-center.json", "README.md"):
        assert (out / name).is_file()


# --- diff -------------------------------------------------------------------

def test_diff_resolved_and_new_gaps() -> None:
    previous = {"gap-analysis.json": {"gap_count": 3, "gaps": [
        {"gap_category": "missing_agent_inventory"}, {"gap_category": "missing_dataflow_rule"}]},
        "trust-score.json": {"overall_bucket": "low"}}
    current = {"gap-analysis.json": {"gap_count": 1, "gaps": [
        {"gap_category": "missing_dataflow_rule"}]},
        "trust-score.json": {"overall_bucket": "medium"}}
    diff = diff_trust(previous, current)
    assert "missing_agent_inventory" in diff["resolved_gaps"]
    assert diff["score_changes"]["change"] == "improved"
    assert set(DIFF_DIMENSIONS) <= set(diff)


def test_diff_new_assets_and_render() -> None:
    previous = {"governance-inventory.json": {"items": []}}
    current = {"governance-inventory.json": {"items": [{"category": "agent", "present": True}]}}
    diff = diff_trust(previous, current)
    assert diff["new_agents"] == ["agent"]
    assert "trust diff" in render_diff_html(diff).lower()


# --- exceptions -------------------------------------------------------------

def test_exception_create_list_show(tmp_path: Path) -> None:
    from codetrials.trust.store import init_layout

    init_layout(tmp_path)
    exc = create_exception(tmp_path, "gap-1", "accepted for this quarter")
    assert exc["status"] == "active"
    assert len(list_exceptions(tmp_path)) == 1
    assert get_exception(tmp_path, str(exc["exception_id"])) is not None
    assert len(active_exceptions(tmp_path)) == 1


def test_exception_expire_requires_confirm(tmp_path: Path) -> None:
    from codetrials.trust.store import init_layout

    init_layout(tmp_path)
    exc = create_exception(tmp_path, "gap-2", "accepted")
    eid = str(exc["exception_id"])
    dry = expire_exception(tmp_path, eid, confirm=False)
    assert dry is not None and dry["would_expire"] is True
    before = get_exception(tmp_path, eid)
    assert before is not None and before["status"] == "active"
    expire_exception(tmp_path, eid, confirm=True)
    after = get_exception(tmp_path, eid)
    assert after is not None and after["status"] == "expired"
    assert active_exceptions(tmp_path) == []


def test_exception_privacy(tmp_path: Path) -> None:
    from codetrials.trust.store import init_layout

    init_layout(tmp_path)
    exc = create_exception(tmp_path, "gap-3", "accepted risk")
    assert find_forbidden_keys(exc) == []
