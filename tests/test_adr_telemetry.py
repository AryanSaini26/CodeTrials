# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 3-8: telemetry manifest and ingest framework."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.adr.common import find_forbidden_keys
from codetrials.adr.ingest import (
    SOURCE_LOCATIONS,
    extract_categories,
    ingest_all,
    ingest_source,
    project_public,
)
from codetrials.adr.reasons import TELEMETRY_SOURCES
from codetrials.adr.telemetry import build_manifest, is_valid_manifest, validate_manifest


def _seed_gateway(base: Path) -> None:
    gw = base / "gateway" / "latest"
    gw.mkdir(parents=True, exist_ok=True)
    (gw / "call-decisions.json").write_text(json.dumps({
        "gateway_decision": "block",
        "tool_category": "network",
        "agent_identity_hash": "abc123",
        "artifact_hash": "def456",
        # forbidden data that MUST be stripped:
        "password": "hunter2",
        "file_path": "/home/user/secret.py",
        "repo_name": "acme/private",
    }), encoding="utf-8")


def test_project_public_strips_forbidden() -> None:
    raw = {
        "tool_category": "network",
        "gateway_decision": "block",
        "password": "hunter2",
        "email": "a@b.com",
        "raw_log": "secret trace",
    }
    projected = project_public(raw)
    assert projected == {"tool_category": "network", "gateway_decision": "block"}
    assert find_forbidden_keys(projected) == []


def test_ingest_missing_source(tmp_path: Path) -> None:
    result = ingest_source("gateway", tmp_path / "gateway" / "latest")
    assert result["present"] is False
    assert result["status"] == "missing"
    assert find_forbidden_keys(result) == []


def test_ingest_malformed_source(tmp_path: Path) -> None:
    path = tmp_path / "mcp-inventory.json"
    path.write_text("{not json", encoding="utf-8")
    result = ingest_source("mcp", path)
    assert result["status"] == "malformed"
    assert result["present"] is False


def test_ingest_present_source_extracts_categories(tmp_path: Path) -> None:
    _seed_gateway(tmp_path)
    result = ingest_source("gateway", tmp_path / "gateway" / "latest")
    assert result["present"] is True
    assert "network" in result["categories"]
    assert find_forbidden_keys(result) == []
    dumped = json.dumps(result)
    assert "hunter2" not in dumped
    assert "secret.py" not in dumped
    assert "acme/private" not in dumped


def test_extract_categories_from_file() -> None:
    cats = extract_categories({"detection_category": "mcp_unsigned_tool", "nested": [
        {"attack_category": "mcp_tool_poisoning"},
    ]})
    assert "mcp_unsigned_tool" in cats
    assert "mcp_tool_poisoning" in cats


def test_ingest_all_covers_every_source(tmp_path: Path) -> None:
    _seed_gateway(tmp_path)
    projections = ingest_all(tmp_path, tmp_path)
    assert set(projections) == set(TELEMETRY_SOURCES)
    assert projections["gateway"]["present"] is True
    assert projections["skillchain"]["present"] is False


def test_manifest_build_and_validate(tmp_path: Path) -> None:
    _seed_gateway(tmp_path)
    manifest = build_manifest(tmp_path, tmp_path)
    assert manifest["sources_total"] == len(TELEMETRY_SOURCES)
    assert manifest["sources_present"] == 1
    assert is_valid_manifest(manifest)
    assert find_forbidden_keys(manifest) == []


def test_manifest_rejects_bad() -> None:
    ok, errors = validate_manifest({"kind": "wrong"})
    assert not ok
    assert errors


def test_source_locations_cover_all() -> None:
    assert set(SOURCE_LOCATIONS) == set(TELEMETRY_SOURCES)
