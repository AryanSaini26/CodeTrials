"""Evidence Router demo fixtures and demo pack (Phase 23).

Builds a polished, deterministic, source-free ``local_demo`` Evidence Router demo: a finding runs
through the full pipeline (normalize → evidence → decision → OCSF/ECS → previews → export proof →
bundle → report → health), and ``write_demo_pack`` writes the artifacts, demo scripts, and a
screenshot checklist. Everything is source-free and carries no fake claims.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.evidence_router.export_proof import build_export_proof, verify_export_proof
from codetrials.evidence_router.finding import normalize_finding
from codetrials.evidence_router.health import build_health
from codetrials.evidence_router.normalize import to_ecs, to_ocsf
from codetrials.evidence_router.previews import (
    preview_datadog,
    preview_elastic,
    preview_github_check,
    preview_github_issue,
    preview_jira,
    preview_linear,
    preview_pagerduty,
    preview_slack,
    preview_splunk,
    preview_webhook,
    render_github_pr_comment,
)
from codetrials.evidence_router.privacy import (
    assert_router_public_artifact,
    contained_output_path,
)
from codetrials.evidence_router.reports import (
    build_bundle,
    build_report,
    render_html,
    render_markdown,
)
from codetrials.evidence_router.routing import decide_route

DEMO_SCENARIOS: tuple[str, ...] = (
    "evidence-router-default",
    "exposure-critical-to-jira",
    "change-proof-failure-to-github",
)

_SCENARIO_FINDINGS: dict[str, dict[str, object]] = {
    "evidence-router-default": {
        "source_system_category": "control_tower", "finding_category": "risk_drift",
        "severity_bucket": "critical", "proof_status_bucket": "valid"},
    "exposure-critical-to-jira": {
        "source_system_category": "exposure", "finding_category": "critical_exposure_path",
        "severity_bucket": "critical", "proof_status_bucket": "valid",
        "exposure_path_bucket": "unblocked", "blast_radius_bucket": "wide"},
    "change-proof-failure-to-github": {
        "source_system_category": "change", "finding_category": "proof_failure",
        "severity_bucket": "critical", "proof_status_bucket": "invalid"},
}

_SCENARIO_PROFILE: dict[str, str] = {
    "evidence-router-default": "slack-security",
    "exposure-critical-to-jira": "jira-engineering",
    "change-proof-failure-to-github": "github-check",
}


def build_demo_fixture(scenario: str = "evidence-router-default") -> dict[str, object]:
    """Run the full pipeline deterministically and return the demo artifacts."""
    scenario = scenario if scenario in DEMO_SCENARIOS else "evidence-router-default"
    finding = normalize_finding(_SCENARIO_FINDINGS[scenario])
    evidence: dict[str, object] = {
        "routing_evidence_hash": "erdemo_ev", "coverage_bucket": "high",
        "finding_hash": finding["finding_hash"], "links": []}
    profile = _SCENARIO_PROFILE[scenario]
    decision = decide_route(finding, profile, evidence=evidence)
    ocsf = to_ocsf(finding)
    ecs = to_ecs(finding)
    previews: dict[str, dict[str, object]] = {
        "slack": preview_slack(finding),
        "jira": preview_jira(finding),
        "linear": preview_linear(finding),
        "github_issue": preview_github_issue(finding),
        "github_check": preview_github_check(finding),
        "pagerduty": preview_pagerduty(finding),
        "splunk": preview_splunk(finding),
        "elastic": preview_elastic(finding),
        "datadog": preview_datadog(finding),
        "webhook": preview_webhook(finding),
    }
    export_proof = build_export_proof(
        finding=finding, evidence=evidence, decision=decision,
        normalized_event=ocsf, preview=previews["slack"])
    health = build_health(
        finding=finding, evidence=evidence, preview=previews["slack"], export_proof=export_proof,
        env={"CODETRIALS_SLACK_BOT_TOKEN": "present"})
    bundle = build_bundle(
        finding=finding, evidence=evidence, decision=decision, ocsf_event=ocsf, ecs_event=ecs,
        previews={k: cast("object", v) for k, v in previews.items()},
        export_proof=export_proof, health=health)
    report = build_report(bundle)
    return {
        "scenario": scenario,
        "finding": finding,
        "evidence": evidence,
        "decision": decision,
        "ocsf": ocsf,
        "ecs": ecs,
        "previews": previews,
        "export_proof": export_proof,
        "health": health,
        "bundle": bundle,
        "report": report,
        "pr_comment": render_github_pr_comment(finding),
        "proof_valid": verify_export_proof(export_proof),
    }


def _demo_scripts(scenario: str) -> dict[str, str]:
    three = (
        f"# Evidence Router demo (3 min) — {scenario}\n\n"
        "1. `codetrials evidence-router finding ingest-fixture` — a source-free finding.\n"
        "2. `codetrials evidence-router evidence link` — link proof-backed evidence.\n"
        "3. `codetrials evidence-router route decide` — a source-free routing decision.\n"
        "4. `codetrials evidence-router preview slack` — a Block Kit alert preview.\n"
        "5. `codetrials evidence-router export-proof latest` — a signed export proof.\n\n"
        "Everything is source-free and makes no external calls. local_demo.\n")
    ten = (
        f"# Evidence Router demo (10 min) — {scenario}\n\n"
        "Walk the full pipeline: finding → evidence → OCSF/ECS normalization → Slack/Jira/Linear/"
        "GitHub/PagerDuty/Splunk/Elastic/Datadog/webhook previews → signed export proof → bundle → "
        "report → integration health. Show that every export is preview-first and "
        "dry-run/confirm-gated, and that the privacy guard rejects raw destinations, tokens, and "
        "fake claims. No external calls; no fake customers, revenue, or compliance claims.\n")
    return {"3min": three, "10min": ten}


_SCREENSHOT_CHECKLIST = (
    "# Screenshot checklist\n\n"
    "- [ ] /integrations — routing graph + source-free banner + local_demo label\n"
    "- [ ] /integrations/evidence-router — finding to export proof pipeline\n"
    "- [ ] /integrations/siem — Splunk/Elastic/Datadog/webhook previews\n"
    "- [ ] /integrations/tickets — Jira/Linear/GitHub issue previews\n"
    "- [ ] /integrations/chatops — Slack Block Kit preview\n"
    "- [ ] /integrations/incident-response — PagerDuty preview\n"
    "- [ ] /integrations/proof — signed export proof\n"
    "- [ ] /integrations/readiness — integration health (blocking vs advisory)\n"
)


def write_demo_pack(out: Path, *, scenario: str = "evidence-router-default") -> Path:
    """Write a source-free Evidence Router demo pack to ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    fixture = build_demo_fixture(scenario)
    previews = cast("dict[str, dict[str, object]]", fixture["previews"])

    json_artifacts: dict[str, object] = {
        "finding.json": fixture["finding"],
        "normalized-finding.json": fixture["finding"],
        "routing-evidence.json": fixture["evidence"],
        "routing-decision.json": fixture["decision"],
        "ocsf-event.json": fixture["ocsf"],
        "ecs-event.json": fixture["ecs"],
        "slack-alert-preview.json": previews["slack"],
        "jira-ticket-preview.json": previews["jira"],
        "linear-ticket-preview.json": previews["linear"],
        "github-issue-preview.json": previews["github_issue"],
        "github-check-preview.json": previews["github_check"],
        "pagerduty-event-preview.json": previews["pagerduty"],
        "splunk-hec-preview.json": previews["splunk"],
        "elastic-event-preview.json": previews["elastic"],
        "datadog-event-preview.json": previews["datadog"],
        "webhook-preview.json": previews["webhook"],
        "export-proof.json": fixture["export_proof"],
        "evidence-router-bundle.json": fixture["bundle"],
        "integration-health.json": fixture["health"],
    }
    text_artifacts: dict[str, str] = {
        "evidence-router-report.html": render_html(fixture["report"]),
        "evidence-router-report.md": render_markdown(fixture["report"]),
        "github-pr-comment-preview.md": cast("str", fixture["pr_comment"]),
        "README.md": _readme(scenario),
        "screenshot-checklist.md": _SCREENSHOT_CHECKLIST,
    }
    scripts = _demo_scripts(scenario)
    text_artifacts["demo-script-3min.md"] = scripts["3min"]
    text_artifacts["demo-script-10min.md"] = scripts["10min"]

    for name, payload in json_artifacts.items():
        assert_router_public_artifact(payload, source=name)
        path = contained_output_path(out, out / name)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for name, text in text_artifacts.items():
        assert_router_public_artifact(text, source=name)
        path = contained_output_path(out, out / name)
        path.write_text(text, encoding="utf-8")
    return out


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials Evidence Router — demo pack (local_demo)\n\n"
        f"Scenario: `{scenario}`.\n\n"
        "A source-free walkthrough that routes a proof-backed agentic risk finding into "
        "SIEM/ticketing/ChatOps/GitHub/incident-response previews and a signed export proof. "
        "Categories, buckets, and hashes only — no source, names, URLs, channels, or tokens.\n\n"
        "Every export is preview-first and dry-run/confirm-gated; nothing is sent. No fabricated "
        "adoption, financial, production, or compliance claims.\n"
    )
