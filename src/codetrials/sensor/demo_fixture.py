"""Deterministic sensor demo fixtures (Phase 26).

Builds fully deterministic, source-free demo runs of the whole sensor pipeline without any external
API or disk scan. Each scenario returns the source events, canonical traces, privacy result, event
store, exports, replay result, downstream feeds, and a signed proof, plus the expected outcomes.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor import ci, feeds, github, local_agent, mcp
from codetrials.sensor.event_store import build_store, verify_store
from codetrials.sensor.export import export_events
from codetrials.sensor.normalize import normalize, to_jsonl
from codetrials.sensor.privacy import check_privacy, default_policy
from codetrials.sensor.proof import build_proof, verify_proof
from codetrials.sensor.replay import replay

DEMO_SCENARIOS: tuple[str, ...] = (
    "github-mcp-ci-agent-trace",
    "privacy-rejection",
    "replay-to-adr-trust",
)


def _github_payload() -> dict[str, object]:
    return {"events": [
        {"delivery_id": "demo-gh-1", "event_type": "pull_request", "action": "opened",
         "agent_authored": True, "agent_category": "claude_code", "agent_id": "demo-agent",
         "credential_scope": "write_limited", "private": True,
         "created_at": "2026-07-08T10:00:00Z"},
        {"delivery_id": "demo-gh-2", "event_type": "check_run", "action": "completed",
         "agent_authored": False, "agent_id": "demo-ci", "credential_scope": "read_only",
         "private": True, "created_at": "2026-07-08T10:05:00Z"},
    ]}


def _mcp_payload() -> dict[str, object]:
    return {"calls": [
        {"call_id": "demo-mcp-1", "tool": "http_fetch", "server_category": "remote",
         "agent_category": "claude_code", "agent_id": "demo-agent",
         "credential_scope": "write_limited", "data_labels": ["repo_internal"],
         "created_at": "2026-07-08T10:01:00Z"},
    ]}


def _ci_payload() -> dict[str, object]:
    return {"runs": [
        {"run_id": "demo-ci-1", "ci_category": "workflow_run", "conclusion": "success",
         "created_at": "2026-07-08T10:02:00Z"},
    ]}


def _sources(scenario: str) -> dict[str, object]:
    gh = github.ingest_fixture(_github_payload())
    mc = mcp.ingest_fixture(_mcp_payload())
    ci_ = ci.ingest_fixture(_ci_payload())
    la = local_agent.capture(agent="claude_code", command="pytest", mode="fixture")
    sources: dict[str, object] = {"github": gh, "mcp": mc, "ci": ci_, "local_agent": la}
    if scenario == "privacy-rejection":
        sources["leaky"] = {"events": [
            {"source_system": "mcp", "event_category": "mcp_tool_call", "prompt": "write code"}]}
    return sources


def build_demo_fixture(scenario: str) -> dict[str, object]:
    """Build a deterministic demo fixture for a scenario (runs the full pipeline)."""
    if scenario not in DEMO_SCENARIOS:
        raise ValueError(f"unknown demo scenario: {scenario}")

    policy = default_policy("source_free")
    sources = _sources(scenario)
    normalized = normalize(sources, policy_text=policy)
    events = cast("list[dict[str, object]]", normalized["events"])
    traces = to_jsonl(normalized)
    # Privacy is checked on the *raw* source events so rejections are surfaced honestly rather than
    # silently dropped by canonical projection.
    raw_events: list[object] = []
    for payload in sources.values():
        if isinstance(payload, dict) and "events" in payload:
            raw = cast("dict[str, object]", payload).get("events")
            if isinstance(raw, list):
                raw_events.extend(cast("list[object]", raw))
    privacy = check_privacy(raw_events, policy)
    store = build_store(events)
    store_valid = bool(verify_store(store)["valid"])
    otlp_text, otlp_meta = export_events(events, "otlp-json")
    replay_result = replay(events)
    gateway = feeds.feed_gateway(events)
    adr = feeds.feed_adr(events)
    trust = feeds.feed_trust(events)

    artifacts: dict[str, object] = {
        "agent-telemetry-schema.json": {"schema": "codetrials-agent-telemetry"},
        "sensor-privacy-policy.yaml": policy,
        "github-events.json": sources["github"],
        "mcp-events.json": sources["mcp"],
        "ci-events.json": sources["ci"],
        "local-agent-events.json": sources["local_agent"],
        "agent-traces.jsonl": traces,
        "privacy-check.json": privacy,
        "sensor-event-store.jsonl": store,
        "otel-export.json": otlp_meta,
        "replay-result.json": replay_result,
        "gateway-sensor-feed.json": gateway,
        "adr-sensor-feed.json": adr,
        "trust-sensor-feed.json": trust,
        "sensor-report.html": "<html>demo</html>",
    }
    proof = build_proof(artifacts)
    proof_valid = verify_proof(proof)

    return {
        "scenario": scenario,
        "sources": sources,
        "traces": traces,
        "events": events,
        "privacy_check": privacy,
        "event_store": store,
        "event_store_valid": store_valid,
        "otlp_export": otlp_text,
        "replay_result": replay_result,
        "gateway_feed": gateway,
        "adr_feed": adr,
        "trust_feed": trust,
        "proof": proof.to_dict(),
        "proof_valid": proof_valid,
        "expected_event_count": len(events),
        "expected_privacy_rejected": int(cast("int", privacy["rejected_count"])),
        "expected_replay_status": str(replay_result["replay_status"]),
    }
