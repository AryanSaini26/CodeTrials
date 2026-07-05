# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 17: red-team dashboard routes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.redteam.store import init_layout, save_latest

_PAGES = (
    "/app/redteam",
    "/app/redteam/surface",
    "/app/redteam/catalog",
    "/app/redteam/suites",
    "/app/redteam/runs",
    "/app/redteam/evaluations",
    "/app/redteam/scores",
    "/app/redteam/remediations",
    "/app/redteam/policy-packs",
    "/app/redteam/proofs",
    "/app/redteam/reports",
    "/app/redteam/metrics",
    "/app/redteam/readiness",
)


def _client(tmp_path: Path) -> TestClient:
    init_layout(tmp_path)
    save_latest(tmp_path, "attack-surface.json",
                {"surface_id": "ctrtsurf_x", "coverage": "complete"})
    return TestClient(create_dashboard(tmp_path))


def test_all_redteam_pages_render(tmp_path: Path) -> None:
    client = _client(tmp_path)
    for page in _PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        text = response.text
        assert "Red Team" in text or "Red team" in text or "redteam" in text


def test_surface_page_shows_data(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/app/redteam/surface")
    assert "ctrtsurf_x" in response.text


def test_catalog_page_lists_attacks(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/app/redteam/catalog")
    assert "mcp_secret_exfiltration" in response.text


def test_pages_no_forbidden_data(tmp_path: Path) -> None:
    client = _client(tmp_path)
    response = client.get("/app/redteam")
    assert "password" not in response.text.lower()
