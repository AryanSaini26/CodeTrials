# pyright: reportUnknownMemberType=false
"""Batch 3: v3.5 source-free MCP inventory and local discovery scaffold."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.inventory import (
    discovery_explanation,
    ingest_fixture,
    local_discovery_scaffold,
    validate_inventory_file,
)
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from tests.git_helpers import create_repository

runner = CliRunner()
FIXTURE = Path("fixtures/mcp_trust/servers/source-free-sample.json")


def _json(path: Path) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))


def test_inventory_fixture_ingests_normalizes_and_stays_source_free() -> None:
    artifact = ingest_fixture(FIXTURE)
    payload = artifact.to_public_dict()
    text = json.dumps(payload, sort_keys=True)

    assert payload["schema_version"] == "3.5"
    assert payload["server_category"] == "code_hosting"
    assert payload["transport_category"] == "http"
    assert len(cast("list[str]", payload["tool_hashes"])) == 2
    assert "repository_read" in cast("list[str]", payload["tool_categories"])
    assert "pull_request_write" in cast("list[str]", payload["declared_permission_categories"])
    assert "repo_write" in cast("list[str]", payload["credential_scope_categories"])
    assert find_raw_mcp_keys(payload) == []
    assert "github-mcp-private" not in text
    assert "create_pull_request" not in text
    assert "Create a pull request" not in text
    assert "parameters" not in text
    assert_mcp_public_artifact(payload, source="normalized-mcp-inventory.json")


def test_inventory_cli_ingest_normalize_validate_explain_and_discover(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    source = Path.cwd().parent.parent / FIXTURE
    if not source.exists():
        source = Path(__file__).resolve().parents[1] / FIXTURE
    ingest_out = root / "mcp-inventory.json"
    normalized_out = root / "normalized-mcp-inventory.json"

    runner.invoke(app, ["mcp-trust", "init"])
    ingest = runner.invoke(
        app,
        [
            "mcp-trust",
            "inventory",
            "ingest-fixture",
            "--from",
            str(source),
            "--out",
            str(ingest_out),
        ],
    )
    normalize = runner.invoke(
        app,
        [
            "mcp-trust",
            "inventory",
            "normalize",
            "--from",
            str(ingest_out),
            "--out",
            str(normalized_out),
        ],
    )
    validate = runner.invoke(app, ["mcp-trust", "inventory", "validate", str(normalized_out)])
    explain = runner.invoke(app, ["mcp-trust", "inventory", "explain", str(normalized_out)])
    dry = runner.invoke(app, ["mcp-trust", "inventory", "discover-local", "--dry-run"])
    confirmed = runner.invoke(app, ["mcp-trust", "inventory", "discover-local", "--confirm"])
    explained_discovery = runner.invoke(
        app,
        ["mcp-trust", "inventory", "discover-local", "explain"],
    )

    assert ingest.exit_code == 0, ingest.stdout
    assert normalize.exit_code == 0, normalize.stdout
    assert validate.exit_code == 0, validate.stdout
    assert explain.exit_code == 0, explain.stdout
    assert dry.exit_code == 0, dry.stdout
    assert confirmed.exit_code == 0, confirmed.stdout
    assert explained_discovery.exit_code == 0, explained_discovery.stdout
    assert _json(ingest_out)["server_category"] == "code_hosting"
    assert validate_inventory_file(normalized_out).server_category == "code_hosting"
    latest = root / ".codetrials" / "mcp-trust" / "latest"
    assert (latest / "mcp-inventory.json").is_file()
    assert (latest / "normalized-mcp-inventory.json").is_file()
    assert (latest / "mcp-local-discovery.json").is_file()
    assert "No external network scanning" in dry.stdout
    assert "mcp_local_discovery_ready" in confirmed.stdout
    assert "no_external_network_scanning" in explained_discovery.stdout
    assert str(root) not in confirmed.stdout


def test_inventory_rejects_missing_malformed_and_duplicate_tools(tmp_path: Path) -> None:
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        ingest_fixture(malformed)

    not_object = tmp_path / "not-object.json"
    not_object.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="must be a JSON object"):
        ingest_fixture(not_object)

    bad_tools = tmp_path / "bad-tools.json"
    bad_tools.write_text(json.dumps({"server": {}, "tools": {"bad": True}}), encoding="utf-8")
    with pytest.raises(ValueError, match="tools must be a list"):
        ingest_fixture(bad_tools)

    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text(
        json.dumps({
            "server": {"category": "code", "transport": "stdio"},
            "tools": [
                {"name": "same", "category": "read", "description": "x"},
                {"name": "same", "category": "read", "description": "x"},
            ],
        }),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate"):
        ingest_fixture(duplicate)


def test_inventory_validation_rejects_raw_or_tampered_artifacts(tmp_path: Path) -> None:
    artifact = ingest_fixture(FIXTURE).to_public_dict()
    raw_key = dict(artifact)
    raw_key["url"] = "https://example.invalid/mcp"
    raw_path = tmp_path / "raw-key.json"
    raw_path.write_text(json.dumps(raw_key), encoding="utf-8")
    with pytest.raises(ValueError, match="raw MCP/private keys rejected"):
        validate_inventory_file(raw_path)

    tampered = dict(artifact)
    tampered["server_category"] = "changed"
    tampered_path = tmp_path / "tampered.json"
    tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="artifact_hash"):
        validate_inventory_file(tampered_path)


def test_local_discovery_scaffold_is_confirm_gated_and_source_free() -> None:
    dry_run = local_discovery_scaffold(confirm=False)
    confirmed = local_discovery_scaffold(confirm=True)
    explanation = discovery_explanation()

    assert dry_run["state"] == "mcp_local_discovery_dry_run"
    assert dry_run["confirmed"] is False
    assert dry_run["confirm_required"] is True
    assert confirmed["state"] == "mcp_local_discovery_ready"
    assert confirmed["confirmed"] is True
    assert confirmed["external_network_scanning"] is False
    assert explanation["default_behavior"] == "dry_run"
    for payload in (dry_run, confirmed, explanation):
        assert find_raw_mcp_keys(payload) == []
        assert_mcp_public_artifact(payload, source="mcp-local-discovery.json")
