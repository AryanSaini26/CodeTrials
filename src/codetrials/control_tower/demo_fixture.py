"""Deterministic Control Tower demo fixtures and demo pack (Phase 21).

Runs the full source-free continuous-monitoring pipeline end to end for a scenario — snapshot,
drift, controls, SLO, trends, triage, mobilization, alert/ticket previews, evidence bundle, proof,
report, weekly/monthly digests, and feeds — and bundles the artifacts. The demo pack writes the
source-free artifacts and demo scripts to a directory. No live external calls; local/demo labeled.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.control_tower.controls import validate_controls
from codetrials.control_tower.digests import build_digest, render_html, render_markdown
from codetrials.control_tower.drift import compare
from codetrials.control_tower.evidence import build_bundle
from codetrials.control_tower.exports import build_alert_preview, build_ticket_preview
from codetrials.control_tower.feeds import build_feed, feed_filename
from codetrials.control_tower.proof import build_proof, verify_proof
from codetrials.control_tower.reasons import FEED_TARGETS
from codetrials.control_tower.reports import build_check
from codetrials.control_tower.reports import render_html as render_report_html
from codetrials.control_tower.reports import render_markdown as render_report_markdown
from codetrials.control_tower.slo import evaluate_slos
from codetrials.control_tower.snapshot import build_snapshot
from codetrials.control_tower.trends import build_trends
from codetrials.control_tower.triage import prioritize

DEMO_SCENARIOS: tuple[str, ...] = (
    "control-tower-default",
    "healthy",
    "critical-drift",
)


def _summaries(**buckets: str) -> dict[str, dict[str, object]]:
    present = ("exposure", "identity", "mcp_trust", "change", "gateway", "adr", "trust")
    result: dict[str, dict[str, object]] = {}
    for source in present:
        result[source] = {
            "present": True, "risk_bucket": buckets.get(source, "low"),
            "proof_status_bucket": buckets.get(f"{source}_proof", "valid"),
            "artifact_hash": f"h_{source}"}
    return result


def _scenario_buckets(scenario: str) -> tuple[dict[str, str], dict[str, str]]:
    if scenario == "healthy":
        return ({}, {})
    if scenario == "critical-drift":
        return ({"exposure_proof": "valid"},
                {"exposure": "critical", "mcp_trust": "high", "exposure_proof": "invalid"})
    # control-tower-default: a realistic worsening week.
    return ({"exposure": "medium"},
            {"exposure": "high", "mcp_trust": "high", "identity": "high", "change": "medium"})


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic Control Tower demo fixture for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    prev_buckets, cur_buckets = _scenario_buckets(scenario)
    previous = build_snapshot(_summaries(**prev_buckets), period="weekly")
    snapshot = build_snapshot(_summaries(**cur_buckets), period="weekly")
    drift = compare(previous, snapshot)
    controls = validate_controls(snapshot)
    slo = evaluate_slos(snapshot)
    trends = build_trends(snapshot, previous=previous, controls_current=controls)
    triage = prioritize(drift, controls, slo, snapshot)

    from codetrials.control_tower.mobilization import build_plan

    mobilization = build_plan(triage)
    alert = build_alert_preview("security-team", snapshot=snapshot, drift=drift, slo=slo,
                                triage=triage)
    ticket = build_ticket_preview("engineering", snapshot=snapshot, triage=triage,
                                  mobilization=mobilization)

    artifacts: dict[str, object] = {
        "posture-snapshot.json": snapshot,
        "previous-snapshot.json": previous,
        "risk-drift.json": drift,
        "control-validation-status.json": controls,
        "policy-slo-status.json": slo,
        "posture-trends.json": trends,
        "triage-plan.json": triage,
        "mobilization-plan.json": mobilization,
        "alert-preview.json": alert,
        "ticket-preview.json": ticket,
    }
    bundle = build_bundle(artifacts)
    artifacts["control-tower-evidence-bundle.json"] = bundle
    proof = build_proof(bundle, snapshot)
    artifacts["control-tower-proof.json"] = proof

    report_artifacts: dict[str, object] = {
        "snapshot": snapshot, "drift": drift, "controls": controls, "slo": slo, "trends": trends,
        "triage": triage, "mobilization": mobilization, "alert": alert, "ticket": ticket,
        "proof": proof}
    from codetrials.control_tower.reports import build_report

    report = build_report(report_artifacts)
    artifacts["control-tower-report.md"] = render_report_markdown(report)
    artifacts["control-tower-report.html"] = render_report_html(report)
    check = build_check(report)
    artifacts["control-tower-check.json"] = check

    digest_artifacts: dict[str, object] = {
        "snapshot": snapshot, "drift": drift, "controls": controls, "slo": slo, "trends": trends,
        "triage": triage, "mobilization": mobilization, "proof": proof}
    weekly = build_digest(digest_artifacts, period="weekly")
    monthly = build_digest(digest_artifacts, period="monthly")
    artifacts["weekly-agentic-risk-digest.md"] = render_markdown(weekly)
    artifacts["weekly-agentic-risk-digest.html"] = render_html(weekly)
    artifacts["monthly-agentic-control-report.md"] = render_markdown(monthly)
    artifacts["monthly-agentic-control-report.html"] = render_html(monthly)

    for target in FEED_TARGETS:
        feed = build_feed(
            target, snapshot=snapshot, drift=drift, controls=controls, slo=slo, triage=triage,
            mobilization=mobilization, proof=proof)
        artifacts[feed_filename(target)] = feed

    return {
        "scenario": scenario,
        "artifacts": artifacts,
        "proof": proof,
        "proof_valid": verify_proof(proof),
        "worst_drift_severity_bucket": str(drift["worst_drift_severity_bucket"]),
        "top_priority_bucket": str(triage["top_priority_bucket"]),
        "check_conclusion": str(check["conclusion"]),
    }


_DEMO_SCRIPT_3MIN = """# Control Tower — 3-minute demo (local_demo)

1. `codetrials control-tower run once` — snapshot posture and detect drift, controls, SLOs, triage.
2. `codetrials control-tower drift explain risk-drift.json` — what changed and what got worse.
3. `codetrials control-tower triage prioritize` — what to fix first (bucketed; no fake precision).
4. `codetrials control-tower proof latest && ... proof verify ...` — prove the result over time.

Everything shown is categories, buckets, and hashes only — no source, destinations, or secrets.
"""

_DEMO_SCRIPT_10MIN = """# Control Tower — 10-minute demo (local_demo)

Walk the full continuous loop: snapshot -> drift -> control validation -> policy SLOs -> trends ->
triage -> mobilization (dry-run) -> alert/ticket previews (dry-run) -> weekly digest -> evidence ->
signed proof -> report -> feeds. Emphasize the boundary: CodeTrials is not a SIEM/SOAR or ticketing
system. Monitoring is local and fixture-first; no background daemon; exports and remediation are
dry-run and confirm-gated. Close on `codetrials control-tower proof verify` and the weekly digest.
"""

_SCREENSHOT_CHECKLIST = """# Control Tower — screenshot checklist

- [ ] /control-tower overview with the risk-drift timeline
- [ ] /control-tower/drift categories and severity buckets
- [ ] /control-tower/controls validation grid
- [ ] /control-tower/slo policy SLO panel
- [ ] /control-tower/triage priority board + mobilization plan
- [ ] /control-tower/digests weekly/monthly previews
- [ ] /control-tower/alerts alert/ticket previews (dry-run)
- [ ] /control-tower/proof signed proof panel
- [ ] Every page shows the source-free banner and a local_demo label
"""


def write_demo_pack(out_dir: Path, *, scenario: str = "control-tower-default") -> list[Path]:
    """Write the source-free Control Tower demo artifacts and scripts to a directory."""
    fixture = build_demo_fixture(scenario)
    artifacts = cast("dict[str, object]", fixture["artifacts"])
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, payload in artifacts.items():
        path = out_dir / name
        if isinstance(payload, str):
            path.write_text(payload, encoding="utf-8")
        else:
            path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(path)

    readme = (
        "# Control Tower demo pack (local_demo)\n\n"
        f"Scenario: {scenario}. Worst drift: {fixture['worst_drift_severity_bucket']}. "
        f"Top priority: {fixture['top_priority_bucket']}. "
        f"Proof valid: {fixture['proof_valid']}.\n\n"
        "Source-free: categories, buckets, and hashes only. Monitoring is local; exports and "
        "remediation are dry-run and confirm-gated. CodeTrials is not a SIEM/SOAR or ticketing "
        "system, and makes no production/revenue/customer claims.\n")
    for name, text in (
        ("README.md", readme), ("demo-script-3min.md", _DEMO_SCRIPT_3MIN),
        ("demo-script-10min.md", _DEMO_SCRIPT_10MIN),
        ("screenshot-checklist.md", _SCREENSHOT_CHECKLIST)):
        path = out_dir / name
        path.write_text(text, encoding="utf-8")
        written.append(path)

    summary = {
        "scenario": scenario,
        "worst_drift_severity_bucket": fixture["worst_drift_severity_bucket"],
        "top_priority_bucket": fixture["top_priority_bucket"],
        "check_conclusion": fixture["check_conclusion"],
        "proof_valid": fixture["proof_valid"],
        "artifact_count": len(artifacts),
        "label": "local_demo",
    }
    summary_path = out_dir / "demo-pack-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    written.append(summary_path)
    return written
