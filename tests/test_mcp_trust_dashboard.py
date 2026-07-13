# pyright: reportPrivateUsage=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Phase 17: v3.5 MCP Trust Fabric dashboard pages."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.mcp_trust.privacy import find_raw_mcp_keys
from tests.git_helpers import create_repository
from tests.test_mcp_trust_report_artifacts import (
    _inventory,
    _raw_inventory,
    _write_complete_latest,
)


def _client_with_latest(tmp_path: Path) -> TestClient:
    root = create_repository(tmp_path / "repo")
    inventory = _inventory(tmp_path, _raw_inventory(), "dashboard")
    _write_complete_latest(root, inventory)
    return TestClient(create_dashboard(root))


def test_mcp_trust_dashboard_index_and_sections_are_source_free(tmp_path: Path) -> None:
    client = _client_with_latest(tmp_path)

    index = client.get("/mcp-trust")
    app_index = client.get("/app/mcp-trust")
    risk = client.get("/mcp-trust/risk")
    feeds = client.get("/mcp-trust/feeds")

    assert index.status_code == 200, index.text
    assert app_index.status_code == 200, app_index.text
    assert risk.status_code == 200, risk.text
    assert feeds.status_code == 200, feeds.text
    assert "MCP Trust Fabric" in index.text
    assert "mcp_trusted" in index.text
    assert "tool-descriptor-risk.json" in risk.text
    assert "gateway-mcp-feed.json" in feeds.text

    combined = "\n".join([index.text, app_index.text, risk.text, feeds.text])
    assert "private-report" not in combined
    assert "Fixture report metadata" not in combined
    assert find_raw_mcp_keys({"dashboard": combined}) == []


def test_mcp_trust_dashboard_serves_only_allowlisted_latest_artifacts(
    tmp_path: Path,
) -> None:
    client = _client_with_latest(tmp_path)

    artifact = client.get("/mcp-trust/artifacts/normalized-mcp-inventory.json")
    app_artifact = client.get("/app/mcp-trust/artifacts/normalized-mcp-inventory.json")
    unknown = client.get("/mcp-trust/artifacts/not-allowlisted.json")
    traversal = client.get("/mcp-trust/artifacts/..%2F..%2FCHANGELOG.md")

    assert artifact.status_code == 200, artifact.text
    assert app_artifact.status_code == 200, app_artifact.text
    assert artifact.json()["schema_version"] == "3.5"
    assert "private-report" not in artifact.text
    assert "Fixture report metadata" not in artifact.text
    assert unknown.status_code == 404
    assert traversal.status_code == 404
