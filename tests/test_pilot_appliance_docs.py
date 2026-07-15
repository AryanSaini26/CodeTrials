# pyright: reportMissingParameterType=false
"""Batch 18: v4.0 Paid Pilot + Assessment documentation."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_pilot_appliance_doc_positions_self_hosted() -> None:
    text = _text("docs/architecture/paid-pilot-appliance.md")
    assert "self-hosted" in text
    assert "not hosted saas" in text
    assert "dry-run" in text and "confirm-gated" in text
    assert "docker compose" in text


def test_assessment_workflow_doc() -> None:
    text = _text("docs/architecture/ai-agent-security-assessment-workflow.md")
    assert "not a new detection engine" in text
    for step in ("scope", "connect", "run", "review", "remediate", "report", "proof", "renew"):
        assert step in text, step


def test_finding_review_and_success_docs() -> None:
    review = _text("docs/architecture/assessment-finding-review-model.md")
    assert "no raw notes" in review
    assert "dry-run by default and confirm-gated" in review
    success = _text("docs/architecture/pilot-success-metrics.md")
    assert "never fake roi" in success or "no fabricated claims" in success
    assert "renewal_signal_bucket" in success


def test_privacy_and_deployment_docs() -> None:
    privacy = _text("docs/security/pilot-appliance-privacy-boundaries.md")
    assert "source-free" in privacy
    assert "threat model" in privacy
    review = _text("docs/security/security-review-package-model.md")
    assert "least-privilege" in review
    assert "no subprocessors" in review
    deploy = _text("docs/security/pilot-deployment-boundaries.md")
    assert "no docker daemon calls in tests" in deploy


def test_demo_and_sales_docs() -> None:
    demo = _text("docs/demo/paid-pilot-demo-script.md")
    assert "local_demo" in demo
    assert "codetrials assessment" in demo
    assert "no external calls" in demo
    for banned in ("ghp_", "xoxb-", "hooks.slack.com"):
        assert banned not in demo, banned
    offer = _text("docs/sales/ai-agent-security-assessment-offer.md")
    assert "source-free ai coding agent security assessment" in offer
    assert "not a generic ai security platform" in offer
    renewal = _text("docs/sales/continuous-monitoring-renewal-path.md")
    assert "renewal" in renewal
    assert "no fabricated roi" in renewal


def test_readiness_doc_positioning() -> None:
    text = _text("docs/engineering/v4.0-paid-pilot-readiness.md")
    assert "v4.0" in text
    assert "not hosted saas" in text
    assert "never runs docker" in text
