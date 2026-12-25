"""Demo state generator (Phase 13).

Generates deterministic, ``local_demo``-labeled console states from the v2.8 sensor demo fixture
plus synthetic ADR/Trust slices — no disk scan, no external calls. Every scenario validates and is
byte-stable given the same inputs.
"""

from __future__ import annotations

from typing import cast

from codetrials.console.config import parse_config
from codetrials.console.state import Artifacts, assemble_state
from codetrials.sensor.demo_fixture import build_demo_fixture

DEMO_SCENARIOS: tuple[str, ...] = (
    "github-mcp-ci-agent-trace",
    "risky-agent-session",
    "trust-governance-review",
    "privacy-rejection",
    "proof-tamper",
)


def sensor_area_from_fixture(fixture: dict[str, object]) -> dict[str, object]:
    return {
        "sensor-privacy-policy.yaml": "profile: source_free\n",
        "github-events.json": cast("dict[str, object]", fixture["sources"])["github"],
        "mcp-events.json": cast("dict[str, object]", fixture["sources"])["mcp"],
        "ci-events.json": cast("dict[str, object]", fixture["sources"])["ci"],
        "privacy-check.json": fixture["privacy_check"],
        "sensor-event-store.jsonl": fixture["event_store"],
        "otel-export.json": {"resourceSpans": []},
        "replay-result.json": fixture["replay_result"],
        "gateway-sensor-feed.json": fixture["gateway_feed"],
        "adr-sensor-feed.json": fixture["adr_feed"],
        "trust-sensor-feed.json": fixture["trust_feed"],
        "sensor-proof.json": fixture["proof"],
    }


def _synthetic_trust(*, strong: bool) -> dict[str, object]:
    if strong:
        return {
            "trust-score.json": {"overall_bucket": "high"},
            "gap-analysis.json": {"gaps": []},
            "framework-map.json": {"framework_category": "iso_42001"},
            "governance-inventory.json": {"coverage_bucket": "high"},
            "evidence-freshness.json": {"overall_bucket": "high"},
            "questionnaire-answers.md": "answered",
            "trust-center.html": "<html></html>",
        }
    return {
        "trust-score.json": {"overall_bucket": "low"},
        "gap-analysis.json": {"gaps": [
            {"severity": "critical", "gap_category": "control_gap"},
            {"severity": "high", "gap_category": "framework_gap"}]},
        "framework-map.json": {"framework_category": "iso_42001"},
        "governance-inventory.json": {"coverage_bucket": "low"},
    }


def _synthetic_adr_incident(severity: str) -> dict[str, object]:
    return {
        "adr-incidents.json": {"incidents": [{
            "incident_id": "ctinc_demo1",
            "incident_category": "suspicious_tool_use",
            "severity": severity,
            "status": "open",
            "detection_categories": ["network_exfil_pattern"],
            "session_hashes": ["demo-session"],
            "timeline_event_count": 3,
        }]},
        "response-plan.json": {"status": "proposed"},
        "adr-proof.json": {},
    }


def build_demo_state(scenario: str) -> dict[str, object]:
    """Build a deterministic demo console state for a scenario."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    base_scenario = "privacy-rejection" if scenario == "privacy-rejection" else (
        "github-mcp-ci-agent-trace")
    fixture = build_demo_fixture(base_scenario)
    sensor_area = sensor_area_from_fixture(fixture)

    area_files: Artifacts = {
        "sensor": sensor_area,
        "pilot": {"pilot-proof.json": {}},
        "readiness": {"present": True},
        "enterprise": {"github-app-manifest.json": {}, "integrations.json": {}},
    }

    if scenario == "risky-agent-session":
        area_files["adr"] = _synthetic_adr_incident("critical")
    elif scenario == "trust-governance-review":
        area_files["trust"] = _synthetic_trust(strong=False)
        area_files["adr"] = _synthetic_adr_incident("medium")
    elif scenario == "proof-tamper":
        tampered = dict(cast("dict[str, object]", fixture["proof"]))
        tampered["event_store_hash"] = "deadbeef"
        sensor_area["sensor-proof.json"] = tampered
    elif scenario == "github-mcp-ci-agent-trace":
        area_files["trust"] = _synthetic_trust(strong=True)

    settings = parse_config(None)
    state = assemble_state(
        area_files, warnings=[], mode="local_demo", scenario=scenario, settings=settings,
        reports=[{"area": "sensor", "report": "sensor-report.html", "status": "available"}])
    state["mode"] = "local_demo"
    return state
