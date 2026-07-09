"""v3.0 Launch Kit integration map checks."""

from __future__ import annotations

from pathlib import Path


def test_v3_launch_integration_map_exists_and_reuses_systems() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "docs"
        / "engineering"
        / "v3.0-design-partner-launch-kit-integration-map.md"
    )
    text = path.read_text(encoding="utf-8")

    for required in (
        "codetrials.console.state",
        "codetrials.pilot.runtime_store",
        "codetrials.adr.report",
        "codetrials.trust.evidence",
        "codetrials.gateway.policy",
        "codetrials.redteam.report",
        "codetrials.crm.store",
        "codetrials.risk.scan_and_redact",
        "Do not duplicate Pilot Runtime telemetry ingestion",
        "Minimum sales-demo path",
    ):
        assert required in text

    assert "source code, raw diffs, raw logs" in text
    assert "demo call to a pilot proposal" in text
