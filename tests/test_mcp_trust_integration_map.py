"""Batch 1: v3.5 MCP Trust Fabric integration map."""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOC = REPO / "docs/engineering/v3.5-mcp-trust-integration-map.md"


def _text() -> str:
    assert DOC.is_file()
    return " ".join(DOC.read_text(encoding="utf-8").lower().split())


def test_mcp_trust_integration_map_exists_and_names_reuse() -> None:
    text = _text()

    for marker in (
        "src/codetrials/gateway/tools.py",
        "src/codetrials/gateway/dataflow.py",
        "src/codetrials/enterprise/mcp.py",
        "src/codetrials/sensor/mcp.py",
        "src/codetrials/context_firewall/tools.py",
        "src/codetrials/context_firewall/tool_attestation.py",
        "src/codetrials/skillchain/tools.py",
        "src/codetrials/skillchain/sbom.py",
        "src/codetrials/adr/detectors/mcp.py",
        "src/codetrials/change/context.py",
        "src/codetrials/live/privacy.py",
        "src/codetrials/trust/inventory.py",
        "frontend/lib/privacy.ts",
    ):
        assert marker in text
    assert "src/codetrials/mcp_trust/" in text
    assert "composition layer" in text


def test_mcp_trust_boundaries_are_source_free_and_no_live_scanning() -> None:
    text = _text()

    for forbidden in (
        "raw tool descriptions",
        "raw tool parameters",
        "raw mcp messages",
        "raw tool outputs",
        "server locators",
        "hostnames",
        "tokens",
        "secrets",
        "fake compliance claims",
    ):
        assert forbidden in text
    assert "source-free mcp privacy model" in text
    assert "no-unauthorized-live-scanning boundary" in text
    assert "must not scan random third-party mcp servers" in text
    assert "require `--confirm`" in text
    assert "dry-run" in text


def test_mcp_trust_duplicate_risks_and_north_star_path() -> None:
    text = _text()

    assert "must not create a second gateway" in text
    assert "must not create a second" in text
    assert "descriptor-risk fixtures" in text
    for command in (
        "codetrials mcp-trust init",
        "codetrials mcp-trust inventory ingest-fixture",
        "codetrials mcp-trust auth assess",
        "codetrials mcp-trust oauth assess",
        "codetrials mcp-trust descriptors scan",
        "codetrials mcp-trust drift compare",
        "codetrials mcp-trust permissions analyze",
        "codetrials mcp-trust attest generate-fixture",
        "codetrials mcp-trust policy evaluate",
        "codetrials mcp-trust mcp-bom build",
        "codetrials mcp-trust proof verify",
        "codetrials mcp-trust privacy check",
        "codetrials mcp-trust demo pack",
        "codetrials mcp-trust benchmark run all",
        "codetrials v3.5 readiness",
    ):
        assert command in text
