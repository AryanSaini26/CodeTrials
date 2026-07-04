# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 24: WorkGraph report."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.pipeline import build_proof
from codetrials.workgraph.report import REPORT_SECTIONS, build_report_html, build_report_markdown
from tests.workgraph_fixtures import artifacts


def test_report_sections_and_privacy() -> None:
    arts = artifacts("feature")
    proof = build_proof(arts)
    md = build_report_markdown(arts, proof)
    html = build_report_html(arts, proof)
    assert "Executive summary" in md and "Limitations" in md
    assert "Proof verification" in md and "VALID" in md
    assert len(REPORT_SECTIONS) == 21
    assert "no individual" in html.lower() or "aggregate" in html.lower()
    assert find_forbidden_keys({"md": md, "html": html}) == []
