# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 22: gateway report."""

from __future__ import annotations

from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.pipeline import build_proof
from codetrials.gateway.report import build_report_html, build_report_markdown


def test_report_renders() -> None:
    artifacts = build_demo_fixture("blocked-secret-exfiltration").artifacts
    proof = build_proof(artifacts)
    assert "Gateway report" in build_report_markdown(artifacts, proof)
    assert "<table" in build_report_html(artifacts, proof)
    assert "VALID" in build_report_html(artifacts, proof)
