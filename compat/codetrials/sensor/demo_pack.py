"""Sensor demo pack generator (Phase 27).

Writes a polished, deterministic, source-free demo pack for a scenario: schema, privacy policy,
per-source events, traces, privacy check, event store, exports, replay, feeds, proof, report, plus
walkthrough, demo scripts, and architecture notes. Demo data is clearly labeled; no fabricated
production, customer, or revenue claims.
"""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.sensor.demo_fixture import build_demo_fixture
from codetrials.sensor.proof import proof_from_dict, verify_proof
from codetrials.sensor.report import build_report_data, render_html

DEMO_FILES: tuple[str, ...] = (
    "README.md",
    "01-agent-telemetry-schema.json",
    "02-sensor-privacy-policy.yaml",
    "03-github-events.json",
    "04-github-signature-check.json",
    "05-mcp-events.json",
    "06-mcp-auth-check.json",
    "07-ci-events.json",
    "08-local-agent-events.json",
    "09-agent-traces.jsonl",
    "10-privacy-check.json",
    "11-sensor-event-store.jsonl",
    "12-otel-export.json",
    "13-replay-result.json",
    "14-gateway-sensor-feed.json",
    "15-adr-sensor-feed.json",
    "16-trust-sensor-feed.json",
    "17-sensor-proof.json",
    "18-sensor-report.html",
    "19-dashboard-walkthrough.md",
    "demo-script-3min.md",
    "demo-script-10min.md",
    "architecture.md",
    "screenshots/README.md",
)


def demo_pack_files() -> tuple[str, ...]:
    return DEMO_FILES


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(payload, str):
        path.write_text(payload, encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def generate_demo_pack(scenario: str, out_dir: Path) -> Path:
    """Generate a sensor demo pack for a scenario into ``out_dir``."""
    fixture = build_demo_fixture(scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    proof = fixture["proof"]
    proof_valid = verify_proof(proof_from_dict(proof))  # type: ignore[arg-type]

    _write(out_dir / "01-agent-telemetry-schema.json",
           {"schema": "codetrials-agent-telemetry", "schema_version": "1.0"})
    _write(out_dir / "02-sensor-privacy-policy.yaml", "profile: source_free\n")
    _write(out_dir / "03-github-events.json", fixture["sources"]["github"])  # type: ignore[index]
    _write(out_dir / "04-github-signature-check.json", {"valid": True, "note": "demo"})
    _write(out_dir / "05-mcp-events.json", fixture["sources"]["mcp"])  # type: ignore[index]
    _write(out_dir / "06-mcp-auth-check.json", {"risk_bucket": "low", "note": "demo"})
    _write(out_dir / "07-ci-events.json", fixture["sources"]["ci"])  # type: ignore[index]
    _write(out_dir / "08-local-agent-events.json",
           fixture["sources"]["local_agent"])  # type: ignore[index]
    _write(out_dir / "09-agent-traces.jsonl", fixture["traces"])
    _write(out_dir / "10-privacy-check.json", fixture["privacy_check"])
    _write(out_dir / "11-sensor-event-store.jsonl", fixture["event_store"])
    _write(out_dir / "12-otel-export.json", fixture["otlp_export"])
    _write(out_dir / "13-replay-result.json", fixture["replay_result"])
    _write(out_dir / "14-gateway-sensor-feed.json", fixture["gateway_feed"])
    _write(out_dir / "15-adr-sensor-feed.json", fixture["adr_feed"])
    _write(out_dir / "16-trust-sensor-feed.json", fixture["trust_feed"])
    _write(out_dir / "17-sensor-proof.json", proof)
    report_data = build_report_data({
        "privacy-check.json": fixture["privacy_check"],
        "sensor-event-store.jsonl": fixture["event_store"],
        "replay-result.json": fixture["replay_result"],
    }, proof_valid=proof_valid)
    _write(out_dir / "18-sensor-report.html", render_html(report_data))
    _write(out_dir / "19-dashboard-walkthrough.md", _walkthrough())
    _write(out_dir / "demo-script-3min.md", _script_3min(scenario))
    _write(out_dir / "demo-script-10min.md", _script_10min(scenario))
    _write(out_dir / "architecture.md", _architecture())
    _write(out_dir / "screenshots/README.md",
           "# Screenshots\n\nAdd dashboard screenshots here (none are bundled).\n")
    _write(out_dir / "README.md", _readme(scenario, proof_valid))
    return out_dir


def _readme(scenario: str, proof_valid: bool) -> str:
    return (
        "# CodeTrials sensor demo pack\n\n"
        f"Scenario: **{scenario}**. Local demo data only — not production, customer, or real "
        "telemetry.\n\n"
        f"Proof verification: **{'valid' if proof_valid else 'INVALID'}**.\n\n"
        "This pack shows the source-free pipeline: ingest GitHub/MCP/CI/local-agent events, "
        "enforce privacy, normalize into canonical traces, store with integrity, export "
        "(OTLP/JSONL/Elastic), replay through Gateway/ADR/Trust, and prove — without storing code, "
        "prompts, diffs, logs, or secrets.\n\n"
        "Files are numbered in pipeline order.\n"
    )


def _walkthrough() -> str:
    return (
        "# Dashboard walkthrough\n\n"
        "1. `/app/sensor` — runtime overview.\n"
        "2. `/app/sensor/privacy` — privacy rejections.\n"
        "3. `/app/sensor/store` — event-store integrity.\n"
        "4. `/app/sensor/replay` — replay routing.\n"
        "5. `/app/sensor/proofs` — signed sensor proof.\n"
    )


def _script_3min(scenario: str) -> str:
    return (
        "# 3-minute demo\n\n"
        f"Scenario: {scenario}.\n\n"
        "1. Ingest GitHub + MCP + CI + local-agent events.\n"
        "2. Normalize into one source-free trace stream.\n"
        "3. Show the privacy check rejecting forbidden content.\n"
        "4. Store, export OTLP, and verify the proof.\n"
    )


def _script_10min(scenario: str) -> str:
    return (
        "# 10-minute demo\n\n"
        f"Scenario: {scenario}.\n\n"
        "Walk the full pipeline end to end, then replay the sanitized trace through Gateway, ADR, "
        "and Trust feeds, and finish on the signed proof and buyer report.\n"
    )


def _architecture() -> str:
    return (
        "# Architecture\n\n"
        "ingest -> privacy -> normalize -> store -> export -> replay -> feed -> proof -> report\n\n"
        "Source-free by construction: every artifact carries only categories, buckets, hashes, "
        "labels, and signatures.\n"
    )
