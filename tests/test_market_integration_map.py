"""v3.1 Public Launch Surface integration map checks."""

from __future__ import annotations

from pathlib import Path


def test_v3_1_market_integration_map_exists_and_reuses_systems() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "docs"
        / "engineering"
        / "v3.1-public-launch-surface-integration-map.md"
    )
    text = path.read_text(encoding="utf-8")

    for required in (
        "codetrials.launch.runtime_store",
        "codetrials.launch.demo_pack",
        "codetrials.console.demo_export",
        "codetrials.sensor.report",
        "codetrials.adr.report",
        "codetrials.trust.evidence",
        "codetrials.pilot.security_review",
        "codetrials.gateway.policy",
        "codetrials.redteam.report",
        "codetrials.risk.scan_and_redact",
        "sdk/python/codetrials_launch/__init__.py",
        "sdk/typescript/src/launch.ts",
        "codetrials.release.v3_0",
    ):
        assert required in text

    assert "Do not rebuild Gateway, ADR, Trust Center" in text
    assert "public page to discovery call to pilot" in text
    assert "source code, raw diffs, raw logs, raw traces, raw prompts" in text
    assert "fake testimonials" in text
    assert "Minimum public launch path" in text


def test_v3_1_market_integration_map_names_architectures() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "docs"
        / "engineering"
        / "v3.1-public-launch-surface-integration-map.md"
    )
    text = path.read_text(encoding="utf-8")

    for required in (
        "Public site architecture",
        "Demo microsite architecture",
        "Sample report gallery architecture",
        "Pipeline architecture",
        "Sales call workflow architecture",
        "Pilot conversion architecture",
        "Privacy and honesty validation boundaries",
        "Test strategy",
    ):
        assert required in text
