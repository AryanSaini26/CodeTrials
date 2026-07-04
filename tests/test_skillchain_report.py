# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Skillchain report."""

from __future__ import annotations

from codetrials.skillchain.pipeline import build_proof, run_pipeline
from codetrials.skillchain.report import build_report_html, build_report_markdown
from tests.skillchain_fixtures import playbook_package


def test_report_renders() -> None:
    package = playbook_package()
    artifacts = run_pipeline(package)
    proof = build_proof(package, artifacts)
    assert "Skillchain report" in build_report_markdown(artifacts, proof)
    assert "<table" in build_report_html(artifacts, proof)
    assert "VALID" in build_report_html(artifacts, proof)
