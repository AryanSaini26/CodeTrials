# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false, reportCallIssue=false
"""Batch 11: Evidence Router health, bundle, report, and feeds."""

from __future__ import annotations

from codetrials.evidence_router import (
    evidence as evidence_mod,
)
from codetrials.evidence_router import (
    export_proof,
    feeds,
    finding,
    health,
    normalize,
    previews,
    reports,
    routing,
)
from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.config import default_config
from codetrials.evidence_router.privacy import assert_router_public_artifact, find_raw_router_keys
from codetrials.evidence_router.reasons import FEED_TARGETS


def _pipeline() -> dict[str, object]:
    f = finding.normalize_finding({
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"})
    ev = {"routing_evidence_hash": "eh", "coverage_bucket": "high",
          "finding_hash": f["finding_hash"], "links": []}
    decision = routing.decide_route(f, "slack-security", evidence=ev)
    preview = previews.preview_slack(f)
    proof = export_proof.build_export_proof(
        finding=f, evidence=ev, decision=decision,
        normalized_event=normalize.to_ocsf(f), preview=preview)
    return {"finding": f, "evidence": ev, "decision": decision, "preview": preview,
            "ocsf": normalize.to_ocsf(f), "ecs": normalize.to_ecs(f), "proof": proof}


def test_health_report_separates_blocking_and_advisory() -> None:
    p = _pipeline()
    report = health.build_health(
        config_text=default_config(), profile="slack-security", finding=p["finding"],
        evidence=p["evidence"], preview=p["preview"], export_proof=p["proof"],
        env={"CODETRIALS_SLACK_BOT_TOKEN": "x"})
    assert report["state"] == "route_ready"
    assert report["blocking_failure_count"] == 0
    assert find_forbidden_keys(report) == []
    assert_router_public_artifact(report, source="integration-health.json")


def test_health_blocking_failure_when_no_finding() -> None:
    report = health.build_health(config_text=default_config(), profile="slack-security")
    assert report["state"] == "route_insufficient_evidence"
    assert report["blocking_failure_count"] >= 1


def test_bundle_complete_and_source_free() -> None:
    p = _pipeline()
    bundle = reports.build_bundle(
        finding=p["finding"], evidence=p["evidence"], decision=p["decision"],
        ocsf_event=p["ocsf"], ecs_event=p["ecs"],
        previews={"slack": p["preview"]}, export_proof=p["proof"])
    assert bundle["evidence_status"] == "complete"
    assert bundle["artifact_hash"]
    assert find_forbidden_keys(bundle) == []
    assert find_raw_router_keys(bundle) == []
    assert_router_public_artifact(bundle, source="bundle.json")


def test_bundle_incomplete_without_required() -> None:
    bundle = reports.build_bundle(finding=None)
    assert bundle["evidence_status"] == "incomplete"
    assert bundle["missing_required_artifacts"]


def test_report_html_and_markdown_source_free() -> None:
    p = _pipeline()
    bundle = reports.build_bundle(
        finding=p["finding"], decision=p["decision"], export_proof=p["proof"])
    report = reports.build_report(bundle)
    md = reports.render_markdown(report)
    html = reports.render_html(report)
    assert "CodeTrials Evidence Router report" in md
    assert "<h1>" in html
    assert "no_compliance_customer_or_revenue_claims" in str(report["limitations"])
    assert_router_public_artifact(md, source="report.md")
    assert_router_public_artifact(html, source="report.html")


def test_feeds_for_all_targets_source_free() -> None:
    p = _pipeline()
    for target in FEED_TARGETS:
        feed = feeds.build_feed(
            target, finding=p["finding"], decision=p["decision"],
            evidence=p["evidence"], export_proof=p["proof"])
        assert feed["feed_target"] == target
        assert feeds.validate_feed(feed)["valid"]
        assert feeds.feed_filename(target) == f"{target}-router-feed.json"
        assert find_forbidden_keys(feed) == []
        assert_router_public_artifact(feed, source="feed.json")


def test_feed_unknown_target_defaults_to_trust() -> None:
    feed = feeds.build_feed("bogus")
    assert feed["feed_target"] == "trust"


def test_evidence_link_smoke(tmp_path) -> None:
    f = _pipeline()["finding"]
    ev = evidence_mod.link_evidence(tmp_path, f)
    assert evidence_mod.validate_evidence(ev)["valid"]
