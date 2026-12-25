"""Deterministic sensor benchmark suite (Phase 25).

Each scenario asserts a specific, source-free outcome of the sensor pipeline and reports whether the
observed outcome matched the expected one. Results are honestly labeled local/demo. Public
artifacts exclude forbidden data.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.sensor import ci, github, mcp
from codetrials.sensor.common import find_forbidden_keys
from codetrials.sensor.demo_fixture import build_demo_fixture
from codetrials.sensor.event_store import build_store, verify_store
from codetrials.sensor.export import export_events, validate_export
from codetrials.sensor.privacy import check_privacy, default_policy
from codetrials.sensor.proof import proof_from_dict, verify_proof
from codetrials.sensor.replay import replay

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "github-webhook-valid-signature",
    "github-webhook-invalid-signature",
    "github-duplicate-delivery",
    "mcp-tool-call-source-free",
    "mcp-secret-raw-input-rejected",
    "ci-workflow-event-normalized",
    "local-agent-command-captured",
    "privacy-source-code-rejected",
    "event-store-valid",
    "event-store-tampered",
    "otlp-export-valid",
    "replay-deterministic",
    "gateway-feed-ready",
    "adr-feed-ready",
    "trust-feed-ready",
    "sensor-proof-valid",
    "sensor-proof-tampered",
)

_MVP_GROUPS: dict[str, tuple[str, ...]] = {
    "github-mvp": (
        "github-webhook-valid-signature", "github-webhook-invalid-signature",
        "github-duplicate-delivery"),
    "mcp-mvp": ("mcp-tool-call-source-free", "mcp-secret-raw-input-rejected"),
    "privacy-mvp": ("privacy-source-code-rejected", "event-store-tampered"),
    "replay-mvp": ("replay-deterministic", "gateway-feed-ready", "adr-feed-ready",
                   "trust-feed-ready"),
}


@dataclass(frozen=True, slots=True)
class BenchmarkCase:
    scenario: str
    matched: bool
    expected: str
    observed: str

    def to_dict(self) -> dict[str, object]:
        return {"scenario": self.scenario, "matched": self.matched,
                "expected": self.expected, "observed": self.observed}


def _demo_events() -> list[dict[str, object]]:
    fixture = build_demo_fixture("github-mcp-ci-agent-trace")
    return list(fixture["events"])  # type: ignore[arg-type]


def _run_scenario(scenario: str) -> BenchmarkCase:
    if scenario == "github-webhook-valid-signature":
        payload = github.signed_fixture({"delivery_id": "b1", "event_type": "pull_request"})
        observed = "valid" if github.verify_fixture_signature(payload)["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "github-webhook-invalid-signature":
        payload = github.signed_fixture({"delivery_id": "b2", "event_type": "pull_request"})
        payload["signature"] = "sha256=deadbeef"
        observed = "valid" if github.verify_fixture_signature(payload)["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "invalid", "invalid", observed)
    if scenario == "github-duplicate-delivery":
        result = github.ingest_fixture({"events": [
            {"delivery_id": "dup", "event_type": "push"},
            {"delivery_id": "dup", "event_type": "push"}]})
        observed = str(result["duplicate_count"])
        return BenchmarkCase(scenario, observed == "1", "1", observed)
    if scenario == "mcp-tool-call-source-free":
        result = mcp.ingest_fixture({"calls": [{"call_id": "b", "tool": "http_fetch"}]})
        observed = "clean" if find_forbidden_keys(result) == [] else "leak"
        return BenchmarkCase(scenario, observed == "clean", "clean", observed)
    if scenario == "mcp-secret-raw-input-rejected":
        result = mcp.privacy_check({"calls": [{"call_id": "b", "tool_response": "sk-secret"}]})
        observed = str(result["rejected_count"])
        return BenchmarkCase(scenario, observed == "1", "1", observed)
    if scenario == "ci-workflow-event-normalized":
        result = ci.ingest_fixture({"runs": [{"run_id": "b", "ci_category": "workflow_run"}]})
        observed = str(result["event_count"])
        return BenchmarkCase(scenario, observed == "1", "1", observed)
    if scenario == "local-agent-command-captured":
        fixture = build_demo_fixture("github-mcp-ci-agent-trace")
        systems = {str(e.get("source_system")) for e in _events(fixture)}
        observed = "captured" if "local_agent" in systems else "missing"
        return BenchmarkCase(scenario, observed == "captured", "captured", observed)
    if scenario == "privacy-source-code-rejected":
        result = check_privacy(
            [{"source_system": "mcp", "source_code": "def x(): pass"}], default_policy())
        observed = str(result["rejected_count"])
        return BenchmarkCase(scenario, observed == "1", "1", observed)
    if scenario == "event-store-valid":
        observed = "valid" if verify_store(build_store(_demo_events()))["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "event-store-tampered":
        store = build_store(_demo_events())
        lines = store.strip().split("\n")
        import json
        record = json.loads(lines[0])
        record["event"]["risk_bucket"] = "critical"
        lines[0] = json.dumps(record, sort_keys=True)
        observed = "valid" if verify_store("\n".join(lines) + "\n")["valid"] else "invalid"
        return BenchmarkCase(scenario, observed == "invalid", "invalid", observed)
    if scenario == "otlp-export-valid":
        text, _ = export_events(_demo_events(), "otlp-json")
        observed = "valid" if validate_export(text, "otlp-json") else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "replay-deterministic":
        events = _demo_events()
        observed = "same" if replay(events)["replay_hash"] == replay(events)[
            "replay_hash"] else "diff"
        return BenchmarkCase(scenario, observed == "same", "same", observed)
    if scenario in ("gateway-feed-ready", "adr-feed-ready", "trust-feed-ready"):
        from codetrials.sensor.feeds import build_feed

        target = scenario.split("-")[0]
        observed = str(build_feed(_demo_events(), target)["state"])
        return BenchmarkCase(scenario, observed == "sensor_feed_ready", "sensor_feed_ready",
                             observed)
    if scenario == "sensor-proof-valid":
        fixture = build_demo_fixture("github-mcp-ci-agent-trace")
        observed = "valid" if verify_proof(proof_from_dict(_proof(fixture))) else "invalid"
        return BenchmarkCase(scenario, observed == "valid", "valid", observed)
    if scenario == "sensor-proof-tampered":
        fixture = build_demo_fixture("github-mcp-ci-agent-trace")
        proof = _proof(fixture)
        proof["event_store_hash"] = "deadbeef"
        observed = "valid" if verify_proof(proof_from_dict(proof)) else "invalid"
        return BenchmarkCase(scenario, observed == "invalid", "invalid", observed)
    return BenchmarkCase(scenario, False, "known", "unknown")


def _events(fixture: dict[str, object]) -> list[dict[str, object]]:
    from typing import cast

    return cast("list[dict[str, object]]", fixture.get("events", []))


def _proof(fixture: dict[str, object]) -> dict[str, object]:
    from typing import cast

    return cast("dict[str, object]", fixture.get("proof", {}))


def run_benchmark(target: str = "all") -> list[BenchmarkCase]:
    if target in _MVP_GROUPS:
        scenarios = _MVP_GROUPS[target]
    elif target == "all":
        scenarios = BENCHMARK_SCENARIOS
    elif target in BENCHMARK_SCENARIOS:
        scenarios = (target,)
    else:
        return []
    return [_run_scenario(scenario) for scenario in scenarios]


def render_report(cases: list[BenchmarkCase]) -> str:
    matched = sum(1 for case in cases if case.matched)
    rows = "".join(
        f"<tr><td>{case.scenario}</td><td>{'match' if case.matched else 'MISS'}</td>"
        f"<td>{case.expected}</td><td>{case.observed}</td></tr>"
        for case in cases)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Sensor benchmark</title></head><body>"
        "<h1>CodeTrials sensor benchmark (local demo)</h1>"
        f"<p>{matched}/{len(cases)} scenarios matched.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Expected</th><th>Observed</th></tr>"
        f"{rows}</table></body></html>\n"
    )
