from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.context_firewall.tool_attestation import (
    ToolAttestationError,
    apply_attestation,
    attestation_matches_tool,
    attestation_to_json,
    create_tool_attestation,
    get_tool_attestation,
    list_tool_attestations,
    load_tool_attestation,
    save_tool_attestation,
    verify_tool_attestation,
)
from codetrials.context_firewall.tools import discover_from_mcp_config

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _tool():  # type: ignore[no-untyped-def]
    return discover_from_mcp_config(_FIXTURES / "mcp.json")[0]


def test_create_and_verify() -> None:
    attestation = create_tool_attestation(_tool())
    assert verify_tool_attestation(attestation) is True
    assert attestation.issuer == "local-dev"


def test_rejects_unknown_issuer() -> None:
    with pytest.raises(ToolAttestationError):
        create_tool_attestation(_tool(), issuer="hacker")


def test_tampered_schema_fails() -> None:
    attestation = create_tool_attestation(_tool())
    spoofed = replace(attestation, schema_hash="0" * 64)
    assert verify_tool_attestation(spoofed) is False


def test_tampered_description_fails() -> None:
    attestation = create_tool_attestation(_tool())
    spoofed = replace(attestation, description_hash="0" * 64)
    assert verify_tool_attestation(spoofed) is False


def test_attestation_matches_tool() -> None:
    tool = _tool()
    attestation = create_tool_attestation(tool)
    assert attestation_matches_tool(attestation, tool) is True
    # A drifted schema must not match.
    drifted = replace(tool, schema_hash="deadbeef")
    assert attestation_matches_tool(attestation, drifted) is False


def test_apply_attestation_upgrades_trust() -> None:
    tool = _tool()
    assert tool.trust_status == "unverified"
    upgraded = apply_attestation(tool, create_tool_attestation(tool))
    assert upgraded.trust_status == "verified"
    assert upgraded.attestation_hash is not None


def test_unattested_tool_cannot_be_trusted() -> None:
    tool = _tool()
    # An attestation for a different tool must not upgrade this one.
    other = discover_from_mcp_config(_FIXTURES / "mcp.json")[1]
    attestation = create_tool_attestation(other)
    assert apply_attestation(tool, attestation).trust_status == "unverified"


def test_roundtrip_and_store(tmp_path: Path) -> None:
    tool = _tool()
    attestation = create_tool_attestation(tool)
    path = tmp_path / "att.json"
    path.write_text(attestation_to_json(attestation), encoding="utf-8")
    assert verify_tool_attestation(load_tool_attestation(path)) is True
    save_tool_attestation(tmp_path, attestation)
    assert len(list_tool_attestations(tmp_path)) == 1
    assert get_tool_attestation(tmp_path, tool.tool_id) is not None
