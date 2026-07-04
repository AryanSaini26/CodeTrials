# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 21: executive report (HTML/Markdown) + executive summary, privacy-safe."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.pipeline import build_proof, run_pipeline
from codetrials.rollout.report import (
    REPORT_SECTIONS,
    build_executive_summary_markdown,
    build_report_html,
    build_report_markdown,
)
from tests.rollout_fixtures import org_evidence


def test_report_sections_and_no_individual_ranking() -> None:
    artifacts = run_pipeline(org_evidence())
    proof = build_proof(artifacts)
    md = build_report_markdown(artifacts, proof)
    html = build_report_html(artifacts, proof)
    summary = build_executive_summary_markdown(artifacts, proof)
    assert "Executive summary" in md and "Limitations" in md
    assert "Proof verification" in md and "VALID" in md
    assert "no individual" in html.lower() or "aggregate" in html.lower()
    assert "Recommended next 30 days" in summary
    assert len(REPORT_SECTIONS) == 15
    assert find_forbidden_keys({"md": md, "html": html, "summary": summary}) == []
