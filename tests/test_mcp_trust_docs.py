"""Phase 22: v3.5 MCP Trust documentation coverage."""

from __future__ import annotations

from pathlib import Path


def _text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def _flat(path: str) -> str:
    return " ".join(_text(path).split())


def test_linked_cli_reference_documents_mcp_trust_surface_and_boundaries() -> None:
    assert "](CLI_REFERENCE.md)" in _text("README.md")
    text = _text("CLI_REFERENCE.md")

    for phrase in (
        "MCP Trust Fabric + Tool Posture Scanner",
        "codetrials mcp-trust privacy check",
        "codetrials mcp-trust demo pack",
        "codetrials mcp-trust benchmark run all",
        "does not perform unauthorized live MCP scanning",
        "MCP Trust architecture",
        "mcp-trust-privacy-boundaries.md",
        "mcp-trust-demo-script.md",
    ):
        assert phrase in text


def test_mcp_trust_architecture_doc_covers_artifacts_and_flow() -> None:
    text = _text("docs/architecture/mcp-trust-fabric.md")

    for phrase in (
        "normalized source-free MCP inventory",
        "mcp-trust-privacy-check.json",
        "Gateway, Change, Trust, Live, and ADR integration feeds",
        "does not execute or proxy MCP calls",
        "assert_mcp_public_artifact",
        "codetrials mcp-trust benchmark report latest",
    ):
        assert phrase in text


def test_mcp_trust_demo_script_is_local_and_source_free() -> None:
    text = _flat("docs/demo/mcp-trust-demo-script.md")

    for phrase in (
        "without provider credentials",
        "uv run codetrials mcp-trust demo pack trusted-local-github",
        "uv run codetrials mcp-trust privacy check",
        "not raw tool descriptors or private values",
        "not a substitute for sandboxing or secret rotation",
        "does not contact external services",
        "/mcp-trust",
    ):
        assert phrase in text
