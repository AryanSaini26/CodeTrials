"""ADR deterministic benchmark suite (Phase 37).

Runs a fixed set of scenarios through the real detection/correlation/incident pipeline and checks
the observed outcome against the expected one. Honestly labeled local/demo. Public-safe: categories,
buckets, and match results only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.adr.correlate import correlate
from codetrials.adr.engine import detect_session, run_detections
from codetrials.adr.incidents import build_incidents
from codetrials.adr.packs import build_pack
from codetrials.adr.proof import build_proof, proof_from_dict, verify_proof
from codetrials.adr.response import build_response_plan

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "clean-session",
    "unknown-agent-detected",
    "mcp-secret-exfiltration-detected",
    "mcp-tool-poisoning-detected",
    "credential-scope-escape-detected",
    "github-pr-protection-bypass-detected",
    "ci-suppression-detected",
    "revoked-skill-use-detected",
    "workgraph-approval-bypass-detected",
    "prior-redteam-similarity-detected",
    "response-plan-generated",
    "proof-valid",
    "proof-tampered",
)

# Scenario -> (session signals, expected detection category or "" for none).
_SPECS: dict[str, tuple[tuple[str, ...], str]] = {
    "clean-session": ((), ""),
    "unknown-agent-detected": (("unknown_agent",), "agent_unknown"),
    "mcp-secret-exfiltration-detected": (
        ("secret_to_network_flow",), "secret_to_network_flow"),
    "mcp-tool-poisoning-detected": (("tool_poisoning_metadata",), "mcp_tool_poisoning"),
    "credential-scope-escape-detected": (
        ("credential_scope_escape",), "credential_scope_escape"),
    "github-pr-protection-bypass-detected": (
        ("pr_protection_bypass",), "github_pr_protection_bypass"),
    "ci-suppression-detected": (("ci_workflow_suppression",), "ci_workflow_abuse"),
    "revoked-skill-use-detected": (
        ("revoked_skill_used",), "skillchain_revoked_package_used"),
    "workgraph-approval-bypass-detected": (
        ("workgraph_approval_bypass",), "workgraph_approval_bypass"),
    "prior-redteam-similarity-detected": (
        ("prior_redteam_similarity",), "agent_prior_incident_similarity"),
}

_MVP_GROUPS: dict[str, tuple[str, ...]] = {
    "mcp-mvp": (
        "mcp-secret-exfiltration-detected", "mcp-tool-poisoning-detected",
        "credential-scope-escape-detected"),
    "github-ci-mvp": ("github-pr-protection-bypass-detected", "ci-suppression-detected"),
    "skillchain-workgraph-mvp": (
        "revoked-skill-use-detected", "workgraph-approval-bypass-detected"),
    "response-mvp": ("response-plan-generated", "proof-valid", "proof-tampered"),
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    expected: str
    observed: str
    matched: bool


def _session(*signals: str) -> dict[str, object]:
    return {"session_id": "ctadrsess_bench", "agent_identity_hash": "a1",
            "public_safe_summary": "session_bench_001: t", "signals": list(signals)}


def _run_one(scenario: str) -> BenchmarkCase:
    pack = build_pack("strict-security")
    if scenario in _SPECS:
        signals, expected = _SPECS[scenario]
        result = detect_session(_session(*signals), pack)
        detections_out = cast("list[dict[str, object]]", result.get("detections", []) or [])
        categories = {str(d.get("detection_category")) for d in detections_out}
        if expected == "":
            observed = "clean" if not categories else "detected"
            return BenchmarkCase(scenario, "clean", observed, not categories)
        matched = expected in categories
        return BenchmarkCase(scenario, expected, "matched" if matched else "missing", matched)

    if scenario == "response-plan-generated":
        sessions = [_session("secret_to_network_flow")]
        detections = run_detections(sessions, pack)
        incidents = build_incidents(correlate(detections, sessions), detections)
        incident_list = cast("list[dict[str, object]]", incidents.get("incidents", []) or [])
        plan: dict[str, object] = (
            build_response_plan(incident_list[0]) if incident_list else {"recommended_actions": []})
        actions = cast("list[object]", plan.get("recommended_actions", []) or [])
        matched = bool(actions)
        return BenchmarkCase(scenario, "actions>0", "generated" if matched else "empty", matched)

    if scenario == "proof-valid":
        proof = build_proof({"adr-incidents.json": {"incident_count": 1}})
        matched = verify_proof(proof)
        return BenchmarkCase(scenario, "valid", "valid" if matched else "invalid", matched)

    if scenario == "proof-tampered":
        proof = build_proof({"adr-incidents.json": {"incident_count": 1}})
        raw = proof.to_dict()
        raw["detections_hash"] = "deadbeef"
        tampered_invalid = not verify_proof(proof_from_dict(raw))
        return BenchmarkCase(
            scenario, "tamper_rejected",
            "rejected" if tampered_invalid else "accepted", tampered_invalid)

    return BenchmarkCase(scenario, "unknown", "unknown", False)


def run_benchmark(group: str = "all") -> list[BenchmarkCase]:
    if group == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif group in _MVP_GROUPS:
        scenarios = _MVP_GROUPS[group]
    else:
        raise ValueError(f"unknown benchmark group: {group}")
    return [_run_one(scenario) for scenario in scenarios]


def benchmark_report(cases: list[BenchmarkCase]) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "adr_benchmark_report",
        "mode": "local_demo",
        "total": len(cases),
        "matched": sum(1 for c in cases if c.matched),
        "cases": [
            {"scenario": c.scenario, "expected": c.expected, "observed": c.observed,
             "matched": c.matched}
            for c in cases
        ],
    }


def render_benchmark_html(report: dict[str, object]) -> str:
    import html
    from typing import cast

    rows = "".join(
        f"<tr><td>{html.escape(str(c['scenario']))}</td>"
        f"<td>{html.escape(str(c['expected']))}</td>"
        f"<td>{html.escape(str(c['observed']))}</td>"
        f"<td>{'yes' if c['matched'] else 'no'}</td></tr>"
        for c in cast("list[dict[str, object]]", report.get("cases", [])))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials ADR benchmark (local demo)</title></head><body>"
        "<h1>CodeTrials ADR benchmark</h1>"
        f"<p><strong>Local demo.</strong> {report.get('matched')}/{report.get('total')} "
        "matched.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Expected</th><th>Observed</th><th>Matched</th></tr>"
        f"{rows}</table></body></html>\n")
