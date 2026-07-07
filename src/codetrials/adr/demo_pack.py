"""ADR demo pack (Phase 39).

Generates a polished, deterministic ADR demo pack from a demo fixture. All data is clearly labeled
local/demo; no fake production/customer/revenue claims; no forbidden data in public artifacts.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.adr.demo_fixture import build_demo_fixture
from codetrials.adr.github_artifacts import render_check_run, render_pr_comment
from codetrials.adr.investigate import render_markdown as render_timeline_md
from codetrials.adr.report import build_report_data
from codetrials.adr.report import render_html as render_report_html

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "01-telemetry-manifest.json",
    "02-agent-sessions.json",
    "03-detection-pack.json",
    "04-detection-results.json",
    "05-correlation-graph.json",
    "06-adr-incidents.json",
    "07-risk-score.json",
    "08-investigation-timeline.json",
    "09-response-plan.json",
    "10-response-dry-run.json",
    "11-response-result.json",
    "12-adr-alert.json",
    "13-adr-evidence.json",
    "14-adr-proof.json",
    "15-adr-report.html",
    "16-pr-comment.md",
    "17-check-run.json",
    "18-dashboard-walkthrough.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "architecture.md",
)


def demo_pack_files() -> tuple[str, ...]:
    return DEMO_FILES


def _dump(obj: object) -> str:
    return json.dumps(obj, indent=2, sort_keys=True) + "\n"


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate a full ADR demo pack for ``scenario`` under ``out_dir``."""
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "screenshots").mkdir(parents=True, exist_ok=True)

    report_data = build_report_data({
        "telemetry-manifest.json": {"sources_present": 2, "sources_total": 13},
        "agent-sessions.json": fixture["sessions"],
        "detection-results.json": fixture["detections"],
        "correlation-graph.json": fixture["correlation"],
        "adr-incidents.json": fixture["incidents"],
        "risk-score.json": fixture["score"],
        "response-plan.json": fixture["response_plan"],
        "response-result.json": fixture["response_result"],
        "adr-proof.json": fixture["proof"],
    })

    writes: dict[str, str] = {
        "01-telemetry-manifest.json": _dump({"sources_present": 2, "mode": "local_demo"}),
        "02-agent-sessions.json": _dump(fixture["sessions"]),
        "03-detection-pack.json": _dump(fixture["detection_pack"]),
        "04-detection-results.json": _dump(fixture["detections"]),
        "05-correlation-graph.json": _dump(fixture["correlation"]),
        "06-adr-incidents.json": _dump(fixture["incidents"]),
        "07-risk-score.json": _dump(fixture["score"]),
        "08-investigation-timeline.json": _dump(fixture["timeline"]),
        "09-response-plan.json": _dump(fixture["response_plan"]),
        "10-response-dry-run.json": _dump(fixture["response_dry_run"]),
        "11-response-result.json": _dump(fixture["response_result"]),
        "12-adr-alert.json": _dump(fixture["alert"]),
        "13-adr-evidence.json": _dump(fixture["evidence"]),
        "14-adr-proof.json": _dump(fixture["proof"]),
        "15-adr-report.html": render_report_html(report_data),
        "16-pr-comment.md": render_pr_comment(fixture["alert"]),  # type: ignore[arg-type]
        "17-check-run.json": _dump(render_check_run(fixture["alert"])),  # type: ignore[arg-type]
        "18-dashboard-walkthrough.md": _dashboard_walkthrough(),
        "demo-script-3min.md": _demo_script_3min(scenario),
        "demo-script-10min.md": _demo_script_10min(scenario),
        "architecture.md": _architecture(),
        "README.md": _readme(scenario, fixture),
    }
    for name, text in writes.items():
        (out_dir / name).write_text(text, encoding="utf-8")
    (out_dir / "screenshots" / "README.md").write_text(
        "# Screenshots\n\nAdd dashboard screenshots here. All demo data is local/fixture.\n",
        encoding="utf-8")
    _ = render_timeline_md  # timeline markdown available for callers/tests
    return out_dir


def _readme(scenario: str, fixture: dict[str, object]) -> str:
    return (
        "# CodeTrials Agent Detection & Response — demo pack\n\n"
        f"Scenario: **{scenario}** (local demo data).\n\n"
        "This pack shows CodeTrials detecting a risky AI coding-agent session, correlating it into "
        "one incident, recommending a confirm-gated response, and producing signed incident "
        "evidence and SOC-ready alerts.\n\n"
        f"- Expected incident: `{fixture['expected_incident_category']}`\n"
        f"- Proof verification: {'valid' if fixture['proof_valid'] else 'not verified'}\n\n"
        "All artifacts are public-safe: categories, buckets, hashes, reason codes, and signatures "
        "only. Fixture data only; no production or customer data.\n")


def _dashboard_walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. `/app/adr` — overview.\n"
        "2. `/app/adr/sessions` — normalized agent sessions.\n"
        "3. `/app/adr/incidents` — correlated incidents.\n"
        "4. `/app/adr/investigation` — incident timeline.\n"
        "5. `/app/adr/response` — recommended response plan.\n"
        "6. `/app/adr/proofs` — signed proof.\n")


def _demo_script_3min(scenario: str) -> str:
    return (
        "# 3-minute ADR demo\n\n"
        f"1. Ingest telemetry and build sessions ({scenario}).\n"
        "2. Run detections and correlate into one incident.\n"
        "3. Show the risk score and response plan.\n"
        "4. Dry-run the response, then verify the signed proof.\n")


def _demo_script_10min(scenario: str) -> str:
    return (
        "# 10-minute ADR demo\n\n"
        f"Scenario: {scenario}.\n\n"
        "1. Explain the telemetry sources ADR ingests (Gateway, MCP, CI, Skillchain, WorkGraph, "
        "Red Team).\n"
        "2. Build normalized sessions; show the risky session's signals.\n"
        "3. Run the detection pack; walk through each fired detection.\n"
        "4. Correlate into one incident; show the correlation graph.\n"
        "5. Score risk; generate the investigation timeline.\n"
        "6. Recommend a confirm-gated response; dry-run then apply in fixture mode.\n"
        "7. Export a SOC/SIEM alert (Sigma) and verify the signed proof.\n"
        "8. Open the buyer-ready ADR report.\n")


def _architecture() -> str:
    return (
        "# ADR demo architecture\n\n"
        "Telemetry ingestion -> session normalization -> detection engine -> correlation graph -> "
        "incidents -> risk scoring -> investigation -> response planning -> confirm-gated response "
        "-> signed evidence -> SOC/SIEM export.\n\n"
        "ADR reuses existing CodeTrials controls (Gateway, Skillchain, WorkGraph, Release "
        "Assurance) as actuators; it never rebuilds enforcement.\n")
