"""Deterministic Production Pilot Runtime benchmark suite.

The suite exercises the v2.7 pilot runtime with local synthetic fixtures only. Results are honest
local/demo signals and public artifacts contain categories, hashes, counts, reason-like labels, and
proof status only — never source code, raw diffs, raw prompts, raw logs, secrets, repo names, or
customer data.
"""

from __future__ import annotations

import html
import json
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.pilot.runtime_store import public_safe

BENCHMARK_SCENARIOS: tuple[str, ...] = (
    "github-app-observe-ready",
    "webhook-fixture-ingest",
    "mcp-observe-sensor-ready",
    "mcp-secret-telemetry-rejected",
    "ci-fixture-ingest",
    "agent-session-ingest",
    "privacy-policy-strict",
    "telemetry-normalization",
    "event-store-valid",
    "event-store-tampered",
    "adr-feed-ready",
    "trust-feed-ready",
    "pilot-proof-valid",
    "pilot-proof-tampered",
)

BENCHMARK_GROUPS: dict[str, tuple[str, ...]] = {
    "github-mcp-ci-mvp": (
        "github-app-observe-ready",
        "webhook-fixture-ingest",
        "mcp-observe-sensor-ready",
        "ci-fixture-ingest",
        "agent-session-ingest",
        "telemetry-normalization",
    ),
    "privacy-mvp": (
        "privacy-policy-strict",
        "mcp-secret-telemetry-rejected",
        "event-store-valid",
        "event-store-tampered",
    ),
    "refresh-mvp": (
        "adr-feed-ready",
        "trust-feed-ready",
        "pilot-proof-valid",
        "pilot-proof-tampered",
    ),
    "all": BENCHMARK_SCENARIOS,
}


@dataclass(frozen=True, slots=True)
class PilotBenchmarkCase:
    scenario: str
    matched: bool
    detail: str
    mode: str = "local_demo"

    def to_dict(self) -> dict[str, object]:
        return {
            "scenario": self.scenario,
            "matched": self.matched,
            "detail": self.detail,
            "mode": self.mode,
        }


def _write_json(path: Path, payload: dict[str, object]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _workspace() -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
    temp = tempfile.TemporaryDirectory(prefix="codetrials-pilot-benchmark-")
    root = Path(temp.name)
    latest = root / ".codetrials" / "pilot" / "latest"
    from codetrials.pilot.runtime_store import init_runtime_layout

    init_runtime_layout(root)
    return temp, root, latest


def _github_fixture(path: Path) -> Path:
    return _write_json(path, {
        "event": "pull_request",
        "action": "opened",
        "delivery_id": "delivery-bucket-demo",
        "payload": {
            "sender": {"type": "Bot"},
            "repository": {"visibility": "private"},
        },
    })


def _mcp_fixture(path: Path, *, secret: bool = False) -> Path:
    return _write_json(path, {
        "events": [
            {
                "event_type": "mcp_tool_call",
                "tool_category": "github",
                "server_category": "local",
                "permission_category": "github_pr_create",
                "input_label": "secret_like" if secret else "repo_internal",
                "output_label": "public",
            }
        ]
    })


def _ci_fixture(path: Path) -> Path:
    return _write_json(path, {
        "events": [
            {
                "event_type": "workflow_run",
                "status": "success",
                "workflow": "ci",
                "trigger": "pull_request",
                "actor": {"type": "Bot"},
            }
        ]
    })


def _agent_fixture(path: Path) -> Path:
    return _write_json(path, {
        "sessions": [
            {
                "agent": "codex",
                "outcome": "success",
                "mode": "assistant",
                "duration_seconds": 42,
                "file_count": 2,
                "command_count": 1,
            }
        ]
    })


def _prepare_sources(root: Path, latest: Path) -> dict[str, object]:
    from codetrials.pilot.agent_events import ingest_fixture as ingest_agent
    from codetrials.pilot.ci_events import connect_fixture
    from codetrials.pilot.github_ingest import ingest_webhook_fixture, normalize_events
    from codetrials.pilot.mcp_events import ingest_fixture, normalize_events as normalize_mcp
    from codetrials.pilot.telemetry_normalizer import SOURCE_FILENAMES, normalize_sources

    fixtures = root / "fixtures"
    github_events = ingest_webhook_fixture(
        _github_fixture(fixtures / "github.json"), latest / "github-webhook-events.json")
    normalize_events(latest / "github-webhook-events.json", latest / "github-normalized.json")
    mcp_events = ingest_fixture(_mcp_fixture(fixtures / "mcp.json"), latest / "mcp-events.json")
    normalize_mcp(latest / "mcp-events.json", latest / "mcp-normalized.json")
    ci_events = connect_fixture(_ci_fixture(fixtures / "ci.json"), latest / "ci-events.json")
    agent_events = ingest_agent(_agent_fixture(fixtures / "agent.json"), latest / "agent-events.json")
    _write_json(latest / "agent-normalized.json", agent_events)
    sources = {
        source: latest / filename
        for source, filename in SOURCE_FILENAMES.items()
        if (latest / filename).is_file()
    }
    telemetry = normalize_sources(sources, latest / "normalized-telemetry.json")
    return {
        "github": github_events,
        "mcp": mcp_events,
        "ci": ci_events,
        "agent": agent_events,
        "telemetry": telemetry,
    }


def _scenario_github_app_observe_ready() -> PilotBenchmarkCase:
    from codetrials.pilot.github_app import build_manifest, validate_manifest

    manifest = build_manifest("observe-only")
    errors = validate_manifest(manifest)
    return PilotBenchmarkCase(
        "github-app-observe-ready",
        not errors and manifest.get("least_privilege") is True,
        "observe-only manifest valid and least-privilege",
    )


def _scenario_webhook_fixture_ingest() -> PilotBenchmarkCase:
    with _workspace() as (_temp, _root, latest):
        from codetrials.pilot.github_ingest import ingest_webhook_fixture

        result = ingest_webhook_fixture(_github_fixture(latest / "fixture.json"),
                                        latest / "github-webhook-events.json")
    return PilotBenchmarkCase(
        "webhook-fixture-ingest",
        result.get("event_count") == 1,
        "GitHub webhook fixture ingested as source-free buckets",
    )


def _scenario_mcp_observe_sensor_ready() -> PilotBenchmarkCase:
    from codetrials.pilot.mcp import build_sensor_config, validate_sensor_config

    config = build_sensor_config("observe")
    errors = validate_sensor_config(config)
    return PilotBenchmarkCase(
        "mcp-observe-sensor-ready",
        not errors and config.get("raw_tool_inputs") == "forbidden",
        "MCP observe sensor forbids raw tool inputs/outputs",
    )


def _scenario_mcp_secret_telemetry_rejected() -> PilotBenchmarkCase:
    rejected = False
    with _workspace() as (_temp, _root, latest):
        from codetrials.pilot.mcp_events import ingest_fixture

        try:
            ingest_fixture(_mcp_fixture(latest / "secret-mcp.json", secret=True),
                           latest / "mcp-events.json")
        except ValueError:
            rejected = True
    return PilotBenchmarkCase(
        "mcp-secret-telemetry-rejected",
        rejected,
        "secret-like MCP telemetry rejected before persistence",
    )


def _scenario_ci_fixture_ingest() -> PilotBenchmarkCase:
    with _workspace() as (_temp, _root, latest):
        from codetrials.pilot.ci_events import connect_fixture

        result = connect_fixture(_ci_fixture(latest / "ci.json"), latest / "ci-events.json")
    return PilotBenchmarkCase(
        "ci-fixture-ingest",
        result.get("event_count") == 1,
        "GitHub Actions-style CI fixture ingested",
    )


def _scenario_agent_session_ingest() -> PilotBenchmarkCase:
    with _workspace() as (_temp, _root, latest):
        from codetrials.pilot.agent_events import ingest_fixture

        result = ingest_fixture(_agent_fixture(latest / "agent.json"), latest / "agent-events.json")
    return PilotBenchmarkCase(
        "agent-session-ingest",
        result.get("event_count") == 1,
        "agent session fixture ingested without raw prompts/logs",
    )


def _scenario_privacy_policy_strict() -> PilotBenchmarkCase:
    from codetrials.pilot.privacy import build_policy, check_telemetry

    safe = {"events": [{"data_labels": ["public"], "risk_bucket": "low"}]}
    unsafe = {"events": [{"data_labels": ["unknown_sensitive"], "risk_bucket": "high"}]}
    safe_result = check_telemetry(safe, build_policy("strict"))
    unsafe_result = check_telemetry(unsafe, build_policy("strict"))
    return PilotBenchmarkCase(
        "privacy-policy-strict",
        safe_result.get("valid") is True and unsafe_result.get("valid") is False,
        "strict privacy allows public labels and rejects unknown_sensitive",
    )


def _scenario_telemetry_normalization() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        prepared = _prepare_sources(root, latest)
        telemetry = cast(dict[str, object], prepared["telemetry"])
    return PilotBenchmarkCase(
        "telemetry-normalization",
        telemetry.get("event_count") == 4 and public_safe(telemetry),
        "GitHub, MCP, CI, and agent telemetry normalized into public-safe schema",
    )


def _scenario_event_store_valid() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.event_store import store_events, verify_store

        _prepare_sources(root, latest)
        store_events(latest / "normalized-telemetry.json", latest / "pilot-events.jsonl")
        result = verify_store(latest / "pilot-events.jsonl")
    return PilotBenchmarkCase(
        "event-store-valid",
        result.get("valid") is True,
        "event store hash chain verifies",
    )


def _scenario_event_store_tampered() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.event_store import store_events, verify_store

        _prepare_sources(root, latest)
        store_path = latest / "pilot-events.jsonl"
        store_events(latest / "normalized-telemetry.json", store_path)
        text = store_path.read_text(encoding="utf-8").replace('"risk_bucket": "low"', '"risk_bucket": "high"', 1)
        store_path.write_text(text, encoding="utf-8")
        result = verify_store(store_path)
    return PilotBenchmarkCase(
        "event-store-tampered",
        result.get("valid") is False,
        "event store tampering detected",
    )


def _scenario_adr_feed_ready() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.adr_feed import write_adr_projection

        _prepare_sources(root, latest)
        result = write_adr_projection(latest, latest / "adr-pilot-feed.json")
    return PilotBenchmarkCase(
        "adr-feed-ready",
        result.get("kind") == "adr_pilot_telemetry" and result.get("event_count") == 4,
        "ADR pilot feed projection generated from normalized telemetry",
    )


def _scenario_trust_feed_ready() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.trust_feed import build_trust_feed

        _prepare_sources(root, latest)
        result = build_trust_feed(root, latest / "trust-pilot-feed.json")
    return PilotBenchmarkCase(
        "trust-feed-ready",
        result.get("kind") == "trust_pilot_feed" and public_safe(result),
        "Trust pilot feed generated from public-safe evidence",
    )


def _build_valid_proof_workspace(root: Path, latest: Path) -> Path:
    from codetrials.pilot.event_store import store_events
    from codetrials.pilot.proof import build_pilot_proof

    _prepare_sources(root, latest)
    store_events(latest / "normalized-telemetry.json", latest / "pilot-events.jsonl")
    package = root / "pilot-security-review-package"
    package.mkdir(parents=True, exist_ok=True)
    (package / "README.md").write_text(
        "Synthetic local/demo security review package. No customer data.\n",
        encoding="utf-8",
    )
    return Path(build_pilot_proof(root, latest / "pilot-proof.json")["proof_hash"]).parent


def _scenario_pilot_proof_valid() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.proof import build_pilot_proof, verify_pilot_proof

        _build_valid_proof_workspace(root, latest)
        proof = build_pilot_proof(root, latest / "pilot-proof.json")
        result = verify_pilot_proof(root, latest / "pilot-proof.json")
    return PilotBenchmarkCase(
        "pilot-proof-valid",
        result.get("valid") is True and public_safe(proof),
        "pilot proof verifies against hashed local/demo artifacts",
    )


def _scenario_pilot_proof_tampered() -> PilotBenchmarkCase:
    with _workspace() as (_temp, root, latest):
        from codetrials.pilot.proof import build_pilot_proof, verify_pilot_proof

        _build_valid_proof_workspace(root, latest)
        build_pilot_proof(root, latest / "pilot-proof.json")
        (latest / "pilot-report.html").write_text(
            "<!doctype html><html><body>Tampered local/demo report.</body></html>\n",
            encoding="utf-8",
        )
        result = verify_pilot_proof(root, latest / "pilot-proof.json")
    return PilotBenchmarkCase(
        "pilot-proof-tampered",
        result.get("valid") is False,
        "pilot proof detects artifact tampering",
    )


_SCENARIO_RUNNERS: dict[str, Callable[[], PilotBenchmarkCase]] = {
    "github-app-observe-ready": _scenario_github_app_observe_ready,
    "webhook-fixture-ingest": _scenario_webhook_fixture_ingest,
    "mcp-observe-sensor-ready": _scenario_mcp_observe_sensor_ready,
    "mcp-secret-telemetry-rejected": _scenario_mcp_secret_telemetry_rejected,
    "ci-fixture-ingest": _scenario_ci_fixture_ingest,
    "agent-session-ingest": _scenario_agent_session_ingest,
    "privacy-policy-strict": _scenario_privacy_policy_strict,
    "telemetry-normalization": _scenario_telemetry_normalization,
    "event-store-valid": _scenario_event_store_valid,
    "event-store-tampered": _scenario_event_store_tampered,
    "adr-feed-ready": _scenario_adr_feed_ready,
    "trust-feed-ready": _scenario_trust_feed_ready,
    "pilot-proof-valid": _scenario_pilot_proof_valid,
    "pilot-proof-tampered": _scenario_pilot_proof_tampered,
}


def run_pilot_benchmark(scenario: str = "all") -> list[PilotBenchmarkCase]:
    names = BENCHMARK_GROUPS.get(scenario, (scenario,))
    unknown = [name for name in names if name not in _SCENARIO_RUNNERS]
    if unknown:
        raise ValueError(f"unknown pilot benchmark scenario: {', '.join(unknown)}")
    return [_SCENARIO_RUNNERS[name]() for name in names]


def results_payload(scenario: str, cases: list[PilotBenchmarkCase]) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": "2.7",
        "kind": "pilot_benchmark_results",
        "scenario": scenario,
        "mode": "local_demo",
        "case_count": len(cases),
        "matched_count": sum(1 for case in cases if case.matched),
        "cases": [case.to_dict() for case in cases],
        "privacy": (
            "public-safe local/demo results; scenarios, pass/fail, and redacted details only"
        ),
    }
    if not public_safe(payload):  # pragma: no cover - defensive
        raise ValueError("pilot benchmark results contain forbidden private fields")
    return payload


def write_pilot_benchmark_results(scenario: str, cases: list[PilotBenchmarkCase], out: Path) -> Path:
    payload = results_payload(scenario, cases)
    target = out / "benchmark-results.json" if out.suffix == "" else out
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    latest = Path(".codetrials/pilot-benchmarks/latest/benchmark-results.json")
    if target.resolve() != latest.resolve():
        latest.parent.mkdir(parents=True, exist_ok=True)
        latest.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def load_pilot_benchmark_results(identifier: str | Path = "latest") -> dict[str, object]:
    path = Path(identifier)
    if str(identifier) == "latest":
        path = Path(".codetrials/pilot-benchmarks/latest/benchmark-results.json")
    elif path.is_dir():
        path = path / "benchmark-results.json"
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError("pilot benchmark results must be a JSON object")
    payload = cast(dict[str, object], payload_obj)
    if not public_safe(payload):
        raise ValueError("pilot benchmark results contain forbidden private fields")
    return payload


def benchmark_report_html(payload: dict[str, object]) -> str:
    cases_obj = payload.get("cases", [])
    cases = cast(list[dict[str, object]], cases_obj if isinstance(cases_obj, list) else [])
    rows = "".join(
        "<tr>"
        f"<td>{html.escape(str(case.get('scenario', 'unknown')))}</td>"
        f"<td>{'match' if case.get('matched') is True else 'MISS'}</td>"
        f"<td>{html.escape(str(case.get('detail', '')))}</td>"
        f"<td>{html.escape(str(case.get('mode', 'local_demo')))}</td>"
        "</tr>"
        for case in cases
    ) or "<tr><td colspan='4'>No benchmark cases</td></tr>"
    matched = html.escape(str(payload.get("matched_count", 0)))
    total = html.escape(str(payload.get("case_count", 0)))
    scenario = html.escape(str(payload.get("scenario", "latest")))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials pilot benchmark</title></head><body>"
        "<h1>Production Pilot Runtime benchmark</h1>"
        f"<p>Scenario: {scenario}. Matched {matched}/{total} local/demo checks.</p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Scenario</th><th>Result</th><th>Detail</th><th>Mode</th></tr>"
        f"{rows}</table>"
        "<p><em>Deterministic local/demo benchmark. Public artifacts contain no source code, "
        "raw diffs, raw prompts, raw logs, secrets, repo names, customer data, or private data."
        "</em></p></body></html>\n"
    )
