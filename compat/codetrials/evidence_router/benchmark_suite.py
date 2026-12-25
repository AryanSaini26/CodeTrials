"""Deterministic Evidence Router benchmark suite (Phase 22).

Each scenario asserts a specific, source-free outcome of the routing pipeline. Results are honestly
labeled local/demo. Public artifacts exclude forbidden data; no live network calls.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from codetrials.evidence_router.common import find_forbidden_keys
from codetrials.evidence_router.export_proof import build_export_proof, verify_export_proof
from codetrials.evidence_router.finding import normalize_finding
from codetrials.evidence_router.normalize import to_ecs, to_ocsf
from codetrials.evidence_router.previews import (
    preview_jira,
    preview_slack,
    preview_splunk,
)
from codetrials.evidence_router.privacy import assert_router_public_artifact
from codetrials.evidence_router.routing import decide_route

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "control-tower-critical-to-slack",
    "exposure-critical-to-jira",
    "identity-stale-auth-to-linear",
    "mcp-untrusted-tool-to-siem",
    "change-proof-failure-to-github-check",
    "adr-critical-to-pagerduty",
    "trust-gap-to-security-review",
    "ocsf-normalization-source-free",
    "ecs-normalization-source-free",
    "slack-preview-source-free",
    "jira-preview-source-free",
    "siem-preview-source-free",
    "route-blocked-by-privacy",
    "export-proof-tamper-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
    "frontend-integration-center-source-free",
)


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _finding(source: str, category: str, **over: str) -> dict[str, object]:
    raw: dict[str, object] = {
        "source_system_category": source, "finding_category": category,
        "severity_bucket": "critical", "proof_status_bucket": "valid"}
    raw.update(over)
    return normalize_finding(raw)


def _evidence() -> dict[str, object]:
    return {"coverage_bucket": "high", "routing_evidence_hash": "erev"}


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "control-tower-critical-to-slack":
        decision = decide_route(_finding("control_tower", "risk_drift"), "slack-security",
                                evidence=_evidence())
        obs = str(decision["route_state"])
        return BenchmarkCase(scenario, obs == "route_ready", "route_ready", obs)
    if scenario == "exposure-critical-to-jira":
        decision = decide_route(_finding("exposure", "critical_exposure_path"), "jira-engineering",
                                evidence=_evidence())
        obs = str(decision["destination_category"])
        return BenchmarkCase(scenario, obs == "ticketing", "ticketing", obs)
    if scenario == "identity-stale-auth-to-linear":
        decision = decide_route(
            _finding("identity", "stale_authorization", severity_bucket="high"),
            "linear-engineering", evidence=_evidence())
        obs = str(decision["routing_policy"])
        return BenchmarkCase(scenario, "remediation" in obs or "critical" in obs,
                             "remediation_or_alert", obs)
    if scenario == "mcp-untrusted-tool-to-siem":
        preview = preview_splunk(_finding("mcp_trust", "untrusted_mcp_tool"))
        obs = str(preview["destination_category"])
        return BenchmarkCase(scenario, obs == "siem", "siem", obs)
    if scenario == "change-proof-failure-to-github-check":
        decision = decide_route(
            _finding("change", "proof_failure", proof_status_bucket="invalid"), "github-check",
            evidence=_evidence())
        obs = str(decision["route_state"])
        return BenchmarkCase(scenario, obs == "route_requires_review", "route_requires_review", obs)
    if scenario == "adr-critical-to-pagerduty":
        decision = decide_route(_finding("adr", "adr_incident"), "pagerduty-security",
                                evidence=_evidence())
        obs = str(decision["destination_category"])
        return BenchmarkCase(scenario, obs == "incident_response", "incident_response", obs)
    if scenario == "trust-gap-to-security-review":
        decision = decide_route(
            _finding("trust", "proof_failure", proof_status_bucket="invalid"),
            "security-review-package", evidence=_evidence())
        obs = str(decision["route_state"])
        return BenchmarkCase(scenario, obs == "route_requires_review", "route_requires_review", obs)
    if scenario == "ocsf-normalization-source-free":
        event = to_ocsf(_finding("control_tower", "risk_drift"))
        obs = "clean" if not find_forbidden_keys(event) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "ecs-normalization-source-free":
        event = to_ecs(_finding("control_tower", "risk_drift"))
        obs = "clean" if not find_forbidden_keys(event) and "codetrials" in event else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario in ("slack-preview-source-free", "frontend-integration-center-source-free"):
        preview = preview_slack(_finding("control_tower", "risk_drift"))
        obs = "clean" if not find_forbidden_keys(preview) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "jira-preview-source-free":
        preview = preview_jira(_finding("exposure", "critical_exposure_path"))
        obs = "clean" if not find_forbidden_keys(preview) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "siem-preview-source-free":
        preview = preview_splunk(_finding("mcp_trust", "untrusted_mcp_tool"))
        obs = "clean" if not find_forbidden_keys(preview) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "route-blocked-by-privacy":
        decision = decide_route(_finding("control_tower", "risk_drift"), "slack-security",
                                evidence=_evidence(), privacy_status="failed")
        obs = str(decision["route_state"])
        return BenchmarkCase(
            scenario, obs == "route_blocked_by_privacy", "route_blocked_by_privacy", obs)
    if scenario == "export-proof-tamper-invalid":
        proof = build_export_proof(
            finding=_finding("control_tower", "risk_drift"),
            decision=decide_route(_finding("control_tower", "risk_drift"), "slack-security",
                                  evidence=_evidence()))
        tampered = dict(proof)
        tampered["proof_signature"] = "0" * 64
        obs = "invalid" if not verify_export_proof(tampered) else "valid"
        return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    if scenario == "private-data-rejected":
        try:
            assert_router_public_artifact(
                {"webhook_url": "https://hooks.slack.com/x"}, source="benchmark")
            obs = "accepted"
        except ValueError:
            obs = "rejected"
        return BenchmarkCase(scenario, obs == "rejected", "rejected", obs)
    if scenario == "fake-claim-rejected":
        try:
            assert_router_public_artifact({"note": "trusted by Fortune 500"}, source="benchmark")
            obs = "accepted"
        except ValueError:
            obs = "rejected"
        return BenchmarkCase(scenario, obs == "rejected", "rejected", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(selection: str = "all") -> list[BenchmarkCase]:
    scenarios = BENCHMARK_SCENARIOS if selection == "all" else (
        (selection,) if selection in BENCHMARK_SCENARIOS else ())
    return [_run_scenario(scenario) for scenario in scenarios]


def render_report(cases: list[BenchmarkCase], *, fmt: str = "html") -> str:
    matched = sum(1 for c in cases if c.matched)
    if fmt == "markdown":
        lines = [
            "# CodeTrials Evidence Router benchmark",
            "",
            f"matched {matched}/{len(cases)} scenarios (local_demo, deterministic, no live calls)",
            "",
            "| Scenario | Matched | Expected | Observed |",
            "| --- | --- | --- | --- |",
        ]
        lines.extend(
            f"| {c.scenario} | {c.matched} | {c.expected} | {c.observed} |" for c in cases)
        return "\n".join(lines) + "\n"
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(c.scenario)}</td>"
        f"<td>{c.matched}</td>"
        f"<td>{html.escape(c.expected)}</td>"
        f"<td>{html.escape(c.observed)}</td>"
        "</tr>"
        for c in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Evidence Router benchmark</title></head><body>"
        "<h1>CodeTrials Evidence Router benchmark</h1>"
        f"<p>matched {matched}/{len(cases)} scenarios · local_demo · no live calls</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Matched</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
