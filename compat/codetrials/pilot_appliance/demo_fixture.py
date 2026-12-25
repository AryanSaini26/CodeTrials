"""Assessment demo fixtures and demo pack (Phase 22).

Builds a polished, deterministic, source-free ``local_demo`` assessment demo: a full pipeline runs
(scope → connect → run → findings → review → remediation → evidence → proof → reports → security
review → success → renewal), and ``write_demo_pack`` writes the artifacts, demo scripts, and a
screenshot checklist. Everything is source-free and carries no fake claims.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.pilot_appliance.findings import collect_findings
from codetrials.pilot_appliance.privacy import (
    assert_pilot_public_artifact,
    contained_output_path,
)
from codetrials.pilot_appliance.proof import build_bundle, build_proof, verify_proof
from codetrials.pilot_appliance.remediation import build_roadmap
from codetrials.pilot_appliance.remediation import render_markdown as render_roadmap
from codetrials.pilot_appliance.reports import (
    build_executive_summary,
    build_report,
    render_executive_html,
    render_executive_markdown,
    render_html,
    render_markdown,
)
from codetrials.pilot_appliance.review import build_review_state, review_summary
from codetrials.pilot_appliance.scope import build_scope, default_scope
from codetrials.pilot_appliance.security_review import write_package
from codetrials.pilot_appliance.success import (
    build_renewal_proposal,
    build_success_metrics,
    render_success_html,
)

DEMO_SCENARIOS: tuple[str, ...] = (
    "assessment-default",
    "assessment-critical",
)

_SCENARIO_FINDINGS: dict[str, list[dict[str, object]]] = {
    "assessment-default": [
        {"source_system_category": "control_tower", "finding_category": "control_failure",
         "severity_bucket": "high", "proof_status_bucket": "valid"},
        {"source_system_category": "identity", "finding_category": "stale_authorization",
         "severity_bucket": "high", "proof_status_bucket": "valid"},
    ],
    "assessment-critical": [
        {"source_system_category": "exposure", "finding_category": "critical_exposure_path",
         "severity_bucket": "critical", "proof_status_bucket": "valid"},
        {"source_system_category": "change", "finding_category": "proof_failure",
         "severity_bucket": "critical", "proof_status_bucket": "invalid"},
        {"source_system_category": "mcp_trust", "finding_category": "untrusted_mcp_tool",
         "severity_bucket": "high", "proof_status_bucket": "valid"},
    ],
}


def build_demo_fixture(scenario: str = "assessment-default") -> dict[str, object]:
    """Run the full assessment pipeline deterministically and return the demo artifacts."""
    scenario = scenario if scenario in DEMO_SCENARIOS else "assessment-default"
    scope = build_scope(_load_scope())
    plan: dict[str, object] = {
        "schema_version": "1.0", "state": "assessment_ready", "connector_count": 11,
        "required_missing_count": 0, "optional_missing_count": 2, "connectors": [],
        "connection_plan_hash": "demoplan"}
    run: dict[str, object] = {
        "schema_version": "1.0", "state": "assessment_complete", "modules_ran": 7,
        "module_count": 7, "modules": [], "assessment_run_hash": "demorun"}
    findings = collect_findings(
        Path("."), extra=cast("list[object]", list(_SCENARIO_FINDINGS[scenario])))
    review_state = build_review_state(findings)
    roadmap = build_roadmap(findings)
    artifacts: dict[str, object] = {
        "assessment-scope.yaml": _load_scope(),
        "connection-plan.json": plan,
        "assessment-run.json": run,
        "assessment-findings.json": findings,
        "finding-review-state.json": review_state,
        "remediation-roadmap.md": render_roadmap(roadmap),
    }
    bundle = build_bundle(artifacts)
    proof = build_proof(bundle)
    report = build_report(
        scope=scope, connection_plan=plan, run=run, findings=findings, proof=proof)
    executive = build_executive_summary(report)
    metrics = build_success_metrics(
        findings=findings, review_summary=review_summary(review_state),
        connection_plan=plan, run=run, proof=proof)
    return {
        "scenario": scenario,
        "scope": scope,
        "connection_plan": plan,
        "run": run,
        "findings": findings,
        "review_state": review_state,
        "roadmap": roadmap,
        "roadmap_md": render_roadmap(roadmap),
        "bundle": bundle,
        "proof": proof,
        "report": report,
        "executive": executive,
        "metrics": metrics,
        "renewal_md": build_renewal_proposal(metrics),
        "proof_valid": verify_proof(proof),
    }


def _load_scope() -> str:
    return default_scope()


def _demo_scripts(scenario: str) -> dict[str, str]:
    three = (
        f"# Assessment demo (3 min) — {scenario}\n\n"
        "1. `codetrials assessment scope init` — a source-free assessment scope.\n"
        "2. `codetrials assessment connect plan` — plan evidence connectors.\n"
        "3. `codetrials assessment run` — orchestrate the v3.x proof systems.\n"
        "4. `codetrials assessment findings collect` — collect and dedupe findings.\n"
        "5. `codetrials assessment proof latest && codetrials assessment proof verify …` — "
        "a signed assessment proof.\n\n"
        "Everything is source-free and makes no external calls. local_demo.\n")
    ten = (
        f"# Assessment demo (10 min) — {scenario}\n\n"
        "Walk the full pilot: install the self-hosted appliance, run the fresh-clone doctor, scope "
        "the assessment, plan connectors, run the orchestration, review findings, generate the "
        "remediation roadmap, sign the evidence proof, produce the buyer report and executive "
        "summary, generate the security review package, and present pilot success metrics plus the "
        "continuous-monitoring renewal proposal. Source-free throughout; no external calls, no "
        "fabricated customer, revenue, compliance, or ROI claims.\n")
    return {"3min": three, "10min": ten}


_SCREENSHOT_CHECKLIST = (
    "# Screenshot checklist\n\n"
    "- [ ] /assessment — workflow stepper + source-free banner\n"
    "- [ ] /assessment/scope — scope panel\n"
    "- [ ] /assessment/connect — connection plan + doctor\n"
    "- [ ] /assessment/run — run timeline\n"
    "- [ ] /assessment/findings — findings + review board\n"
    "- [ ] /assessment/remediation — remediation roadmap\n"
    "- [ ] /assessment/reports — report + executive summary\n"
    "- [ ] /assessment/proof — signed assessment proof\n"
    "- [ ] /assessment/security-review — security review package\n"
    "- [ ] /assessment/success — pilot success + renewal path\n"
)


def write_demo_pack(out: Path, *, scenario: str = "assessment-default") -> Path:
    """Write a source-free assessment demo pack to ``out``."""
    out.mkdir(parents=True, exist_ok=True)
    fixture = build_demo_fixture(scenario)

    json_artifacts: dict[str, object] = {
        "connection-plan.json": fixture["connection_plan"],
        "connection-doctor.json": fixture["connection_plan"],
        "assessment-run.json": fixture["run"],
        "assessment-findings.json": fixture["findings"],
        "finding-review-state.json": fixture["review_state"],
        "assessment-evidence-bundle.json": fixture["bundle"],
        "assessment-proof.json": fixture["proof"],
    }
    text_artifacts: dict[str, str] = {
        "README.md": _readme(scenario),
        "assessment-scope.yaml": cast("str", fixture["scope"] and _load_scope()),
        "remediation-roadmap.md": cast("str", fixture["roadmap_md"]),
        "assessment-report.html": render_html(fixture["report"]),
        "assessment-report.md": render_markdown(fixture["report"]),
        "executive-summary.html": render_executive_html(fixture["executive"]),
        "executive-summary.md": render_executive_markdown(fixture["executive"]),
        "pilot-success-summary.html": render_success_html(fixture["metrics"]),
        "continuous-monitoring-proposal.md": cast("str", fixture["renewal_md"]),
        "screenshot-checklist.md": _SCREENSHOT_CHECKLIST,
    }
    scripts = _demo_scripts(scenario)
    text_artifacts["demo-script-3min.md"] = scripts["3min"]
    text_artifacts["demo-script-10min.md"] = scripts["10min"]

    for name, payload in json_artifacts.items():
        assert_pilot_public_artifact(payload, source=name)
        path = contained_output_path(out, out / name)
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for name, text in text_artifacts.items():
        assert_pilot_public_artifact(text, source=name)
        path = contained_output_path(out, out / name)
        path.write_text(text, encoding="utf-8")
    write_package(out / "security-review-package")
    return out


def _readme(scenario: str) -> str:
    return (
        "# CodeTrials AI Coding Agent Security Assessment — demo pack (local_demo)\n\n"
        f"Scenario: `{scenario}`.\n\n"
        "A source-free walkthrough of the paid pilot and assessment: scope, connect, run, review, "
        "remediate, report, proof, security review, success, and a continuous-monitoring renewal "
        "path. Categories, buckets, and hashes only — no source, prompts, logs, diffs, names, "
        "URLs, or identities.\n\n"
        "No fabricated customers, revenue, production, compliance, or ROI claims. "
        "pilot_candidate.\n"
    )
