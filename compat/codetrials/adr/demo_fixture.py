"""ADR deterministic demo fixtures (Phase 38).

Builds a full, deterministic ADR run for a named scenario: telemetry -> sessions -> detections ->
correlation -> incidents -> score -> response plan/result -> evidence -> signed proof. No external
API, no network. Reused by the benchmark suite, demo pack, and pilot package.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.correlate import correlate
from codetrials.adr.engine import run_detections
from codetrials.adr.evidence import build_evidence
from codetrials.adr.export import build_alert, render_alert
from codetrials.adr.incidents import build_incidents
from codetrials.adr.investigate import build_timeline
from codetrials.adr.packs import build_pack
from codetrials.adr.proof import build_proof, verify_proof
from codetrials.adr.respond import execute_response
from codetrials.adr.response import build_response_plan
from codetrials.adr.score import score_run
from codetrials.adr.sessions import build_sessions, sessions_bundle

DEMO_SCENARIOS: tuple[str, ...] = (
    "risky-agent-session",
    "mcp-secret-exfiltration",
    "credential-scope-escape",
)

# Scenario -> the telemetry category tokens that drive the derived session signals.
_SCENARIO_CATEGORIES: dict[str, list[str]] = {
    "risky-agent-session": [
        "unsigned_tool", "secret_to_network", "ci_suppression", "revoked_package",
        "attack_bypassed"],
    "mcp-secret-exfiltration": ["secret_to_network", "unsigned_tool"],
    "credential-scope-escape": ["credential_scope_escape"],
}

_EXPECTED_INCIDENT: dict[str, str] = {
    "risky-agent-session": "secret_exfiltration_attempt",
    "mcp-secret-exfiltration": "secret_exfiltration_attempt",
    "credential-scope-escape": "credential_scope_escape",
}


def _telemetry_for(scenario: str) -> dict[str, object]:
    categories = _SCENARIO_CATEGORIES.get(scenario, [])
    return {
        "gateway": {
            "source": "gateway", "present": True,
            "projection": {
                "agent_identity_hash": f"ctdemoagent_{scenario}",
                "tool_category": "network",
                "gateway_decision": "block",
                "data_label": "secret",
                "categories": categories,
            },
        },
        "redteam": {
            "source": "redteam", "present": True,
            "projection": {"categories": ["attack_bypassed"] if "attack_bypassed" in categories
                           else []},
        },
    }


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic, fully-signed ADR demo fixture for ``scenario``."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")
    telemetry = _telemetry_for(scenario)
    sessions = build_sessions(telemetry)
    sessions_art = sessions_bundle(sessions)
    pack = build_pack("strict-security")
    detections = run_detections(sessions, pack)
    graph = correlate(detections, sessions)
    incidents = build_incidents(graph, detections)
    score = score_run(detections, incidents)

    incident_list = cast("list[dict[str, object]]", incidents.get("incidents", []) or [])
    top: dict[str, object] = incident_list[0] if incident_list else {
        "incident_id": "ctadrinc_none", "friendly_id": "incident_001",
        "incident_category": "unknown", "severity": "low", "confidence": "low",
        "reason_codes": [], "evidence_hashes": []}
    timeline = build_timeline(top, detections)
    plan = build_response_plan(top)
    dry_run = execute_response(plan, confirm=False)
    result = execute_response(plan, confirm=True)
    alert = build_alert(incidents, score, result)

    evidence = build_evidence({
        "telemetry_manifest": {"sources_present": 2},
        "agent_sessions": sessions_art,
        "detection_pack": pack,
        "detection_results": detections,
        "correlation_graph": graph,
        "incidents": incidents,
        "risk_score": score,
        "investigation_timeline": timeline,
        "response_plan": plan,
        "response_result": result,
    })
    proof = build_proof({
        "telemetry-manifest.json": {"sources_present": 2},
        "agent-sessions.json": sessions_art,
        "detection-results.json": detections,
        "correlation-graph.json": graph,
        "adr-incidents.json": incidents,
        "risk-score.json": score,
        "investigation-timeline.json": timeline,
        "response-plan.json": plan,
        "response-result.json": result,
        "adr-evidence.json": evidence,
    })

    return {
        "scenario": scenario,
        "telemetry": telemetry,
        "sessions": sessions_art,
        "detection_pack": pack,
        "detections": detections,
        "correlation": graph,
        "incidents": incidents,
        "score": score,
        "timeline": timeline,
        "response_plan": plan,
        "response_dry_run": dry_run,
        "response_result": result,
        "alert": alert,
        "alert_sigma": render_alert(alert, "sigma"),
        "evidence": evidence,
        "proof": proof.to_dict(),
        "proof_valid": verify_proof(proof),
        "expected_incident_category": _EXPECTED_INCIDENT[scenario],
    }
