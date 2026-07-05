# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 20: enterprise dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.enterprise.store import init_layout, save_latest

_PAGES = (
    "/app/enterprise",
    "/app/enterprise/integrations",
    "/app/enterprise/inventory",
    "/app/enterprise/github",
    "/app/enterprise/mcp",
    "/app/enterprise/ci",
    "/app/enterprise/secrets",
    "/app/enterprise/policies",
    "/app/enterprise/evaluations",
    "/app/enterprise/audit",
    "/app/enterprise/proofs",
    "/app/enterprise/reports",
    "/app/enterprise/deploy",
    "/app/enterprise/health",
)


def _client(tmp_path: Path) -> TestClient:
    init_layout(tmp_path)
    save_latest(tmp_path, "enterprise-inventory.json",
                {"inventory_id": "ctentinv_x", "coverage": "complete"})
    return TestClient(create_dashboard(tmp_path))


def test_all_enterprise_pages_render(tmp_path: Path) -> None:
    client = _client(tmp_path)
    for page in _PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        assert "Enterprise Agent Security Gateway" in response.text or "Enterprise" in response.text


def test_inventory_page_shows_data(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/app/enterprise/inventory")
    assert "ctentinv_x" in response.text
    assert "complete" in response.text


def test_pages_have_no_forbidden_data(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/app/enterprise")
    assert "password" not in response.text.lower()
    assert "secret_value" not in response.text.lower()
