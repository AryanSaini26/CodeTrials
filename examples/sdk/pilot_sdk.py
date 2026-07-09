"""Minimal Production Pilot Runtime SDK example.

Run from a repository checkout:

    PYTHONPATH=sdk/python:src python examples/sdk/pilot_sdk.py

The example records one source-free MCP-style event, normalizes telemetry, checks
privacy, and prints a health/metrics summary. It never stores raw prompts, logs,
diffs, source code, or secrets.
"""

from __future__ import annotations

from pathlib import Path

from codetrials_pilot import PilotClient


def main() -> None:
    pilot = PilotClient(repo_root=Path.cwd())
    pilot.init_pilot()
    pilot.ingest_pilot_mcp_event({
        "event_type": "mcp_tool_call",
        "tool_category": "github",
        "permission_category": "github_pr_create",
        "input_label": "repo_internal",
        "output_label": "public",
        "decision_category": "allowed",
    })
    telemetry = pilot.normalize_pilot_telemetry()
    privacy = pilot.check_pilot_privacy(telemetry)
    health = pilot.get_pilot_health()
    metrics = pilot.get_pilot_metrics()
    print({
        "event_count": telemetry["event_count"],
        "privacy_valid": privacy["valid"],
        "health_state": health["state"],
        "metrics_mode": metrics["mode"],
    })


if __name__ == "__main__":
    main()
