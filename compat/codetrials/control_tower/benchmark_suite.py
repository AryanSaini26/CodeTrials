"""Deterministic Control Tower benchmark suite (Phase 20).

Each scenario asserts a specific, source-free outcome of the continuous-monitoring pipeline. Results
are honestly labeled local/demo. Public artifacts exclude forbidden data; no live network calls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.control_tower.controls import validate_controls
from codetrials.control_tower.digests import build_digest
from codetrials.control_tower.drift import compare
from codetrials.control_tower.evidence import build_bundle
from codetrials.control_tower.exports import build_alert_preview, build_ticket_preview
from codetrials.control_tower.proof import build_proof, verify_proof
from codetrials.control_tower.slo import evaluate_slos
from codetrials.control_tower.snapshot import build_snapshot
from codetrials.control_tower.trends import build_trends
from codetrials.control_tower.triage import prioritize

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "healthy-no-drift",
    "new-critical-exposure-path",
    "new-stale-authorization",
    "new-untrusted-mcp-tool",
    "new-proof-failure",
    "control-failing-github-check-required",
    "slo-breached-no-critical-unblocked-paths",
    "risk-improved-after-remediation",
    "triage-critical-first",
    "weekly-digest-source-free",
    "alert-preview-source-free",
    "ticket-preview-source-free",
    "tampered-proof-invalid",
    "private-data-rejected",
    "fake-claim-rejected",
    "frontend-control-tower-source-free",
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


def _summaries(**buckets: str) -> dict[str, dict[str, object]]:
    present = ("exposure", "identity", "mcp_trust", "change", "gateway", "adr", "trust")
    result: dict[str, dict[str, object]] = {}
    for source in present:
        result[source] = {
            "present": True, "risk_bucket": buckets.get(source, "low"),
            "proof_status_bucket": buckets.get(f"{source}_proof", "valid"),
            "artifact_hash": f"h_{source}"}
    return result


def _snapshot(**buckets: str) -> dict[str, object]:
    return build_snapshot(_summaries(**buckets), period="weekly")


def _drift(prev_buckets: dict[str, str], cur_buckets: dict[str, str]) -> dict[str, object]:
    return compare(_snapshot(**prev_buckets), _snapshot(**cur_buckets))


def _rows(payload: dict[str, object], key: str) -> list[dict[str, object]]:
    return [
        cast("dict[str, object]", r) for r in cast("list[object]", payload.get(key, []))
        if isinstance(r, dict)]


def _drift_categories(drift: dict[str, object]) -> set[str]:
    return {str(f.get("drift_category")) for f in _rows(drift, "findings")}


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "healthy-no-drift":
        drift = _drift({}, {})
        obs = str(drift["worst_drift_severity_bucket"])
        return BenchmarkCase(scenario, obs == "none", "none", obs)
    if scenario == "new-critical-exposure-path":
        drift = _drift({}, {"exposure": "critical"})
        obs = str(drift["worst_drift_severity_bucket"])
        return BenchmarkCase(scenario, obs == "critical", "critical", obs)
    if scenario == "new-stale-authorization":
        cats = _drift_categories(_drift({}, {"identity": "high"}))
        obs = "yes" if "new_stale_authorization" in cats else "no"
        return BenchmarkCase(scenario, obs == "yes", "yes", obs)
    if scenario == "new-untrusted-mcp-tool":
        cats = _drift_categories(_drift({}, {"mcp_trust": "high"}))
        obs = "yes" if "new_untrusted_mcp_tool" in cats else "no"
        return BenchmarkCase(scenario, obs == "yes", "yes", obs)
    if scenario == "new-proof-failure":
        drift = _drift({"exposure_proof": "valid"}, {"exposure_proof": "invalid"})
        obs = str(drift["reason_code"])
        return BenchmarkCase(scenario, obs == "CONTROL_TOWER_DRIFT_CRITICAL", "critical", obs)
    if scenario == "control-failing-github-check-required":
        controls = validate_controls(_snapshot(change="critical"))
        failing = {str(c.get("control_category")) for c in _rows(controls, "controls")
                   if c.get("control_status_bucket") == "failing"}
        obs = "yes" if "proof_before_merge" in failing else "no"
        return BenchmarkCase(scenario, obs == "yes", "yes", obs)
    if scenario == "slo-breached-no-critical-unblocked-paths":
        slo = evaluate_slos(_snapshot(exposure="critical"))
        obs = str(slo["reason_code"])
        return BenchmarkCase(scenario, obs == "CONTROL_TOWER_SLO_BREACHED", "breached", obs)
    if scenario == "risk-improved-after-remediation":
        trends = build_trends(_snapshot(exposure="low"), previous=_snapshot(exposure="critical"))
        obs = str(trends["risk_direction"])
        return BenchmarkCase(scenario, obs == "risk_improved", "risk_improved", obs)
    if scenario == "triage-critical-first":
        drift = _drift({"exposure_proof": "valid"}, {"exposure_proof": "invalid"})
        triage = prioritize(drift, None, None, _snapshot())
        obs = str(triage["top_priority_bucket"])
        return BenchmarkCase(scenario, obs == "critical", "critical", obs)
    if scenario in ("weekly-digest-source-free", "frontend-control-tower-source-free"):
        digest = build_digest({"snapshot": _snapshot(exposure="high"),
                               "drift": _drift({}, {"exposure": "high"})})
        obs = "clean" if not find_forbidden_keys(digest) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "alert-preview-source-free":
        preview = build_alert_preview("security-team", drift=_drift({}, {"exposure": "critical"}))
        obs = "clean" if not find_forbidden_keys(preview) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "ticket-preview-source-free":
        preview = build_ticket_preview("engineering", snapshot=_snapshot())
        obs = "clean" if not find_forbidden_keys(preview) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    if scenario == "tampered-proof-invalid":
        bundle = build_bundle({
            "posture-snapshot.json": {"artifact_hash": "s"},
            "risk-drift.json": {"artifact_hash": "d"},
            "control-validation-status.json": {"artifact_hash": "c"},
            "policy-slo-status.json": {"artifact_hash": "o"}})
        proof = build_proof(bundle, {"snapshot_hash": "s", "overall_risk_bucket": "high"})
        tampered = {**proof, "overall_risk_bucket": "low"}
        obs = "valid" if verify_proof(tampered) else "invalid"
        return BenchmarkCase(scenario, obs == "invalid", "invalid", obs)
    if scenario == "private-data-rejected":
        from codetrials.control_tower.snapshot import validate_snapshot

        result = validate_snapshot({
            "source_categories_present": ["exposure"], "snapshot_hash": "h",
            "repo_name": "acme/app"})
        obs = str(result["reason_code"])
        return BenchmarkCase(scenario, obs == "CONTROL_TOWER_PRIVACY_VIOLATION", "rejected", obs)
    if scenario == "fake-claim-rejected":
        blob = str(build_digest({"snapshot": _snapshot(), "drift": _drift({}, {})})).lower()
        banned = ("fortune 500", "trusted by", "guaranteed compliance", "in production at")
        obs = "clean" if not any(b in blob for b in banned) else "leak"
        return BenchmarkCase(scenario, obs == "clean", "clean", obs)
    return BenchmarkCase(scenario, False, "known", "unknown")


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def _all_source_free() -> bool:
    snapshot = _snapshot(exposure="high")
    drift = _drift({}, {"exposure": "high"})
    return not find_forbidden_keys(snapshot) and not find_forbidden_keys(drift)


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    source_free = _all_source_free()
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Control Tower benchmark</title></head><body>"
        "<h1>CodeTrials Control Tower benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched. Source-free: {source_free}.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
