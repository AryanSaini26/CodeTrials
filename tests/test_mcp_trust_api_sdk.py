# pyright: reportMissingParameterType=false, reportPrivateUsage=false
# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
"""Phase 18: v3.5 MCP Trust Fabric API and SDK surfaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.mcp_trust.api import create_mcp_trust_api
from codetrials.mcp_trust.privacy import find_raw_mcp_keys
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository
from tests.test_mcp_trust_report_artifacts import (
    _inventory,
    _raw_inventory,
    _write_complete_latest,
)

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _root_with_latest(tmp_path: Path) -> Path:
    root = create_repository(tmp_path / "repo")
    inventory = _inventory(tmp_path, _raw_inventory(), "api-sdk")
    _write_complete_latest(root, inventory)
    return root


def _assert_public(payload: object) -> None:
    text = json.dumps(payload, sort_keys=True)
    public = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    assert find_raw_mcp_keys(public) == []
    assert not scan_and_redact(text, "mcp-trust-api-sdk-test.json").matches
    assert "private-report" not in text
    assert "Fixture report metadata" not in text


def test_mcp_trust_api_dashboard_flow_and_openapi(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(_root_with_latest(tmp_path)))

    health = client.get("/api/mcp-trust/v1/health")
    report = client.get("/api/mcp-trust/v1/report")
    latest = client.get("/api/mcp-trust/v1/latest/normalized-mcp-inventory.json")
    feed = client.post("/api/mcp-trust/v1/feeds/gateway")
    proof = client.get("/api/mcp-trust/v1/proof/verify")
    unknown = client.get("/api/mcp-trust/v1/latest/not-allowlisted.json")

    assert health.status_code == 200, health.text
    assert report.status_code == 200, report.text
    assert latest.status_code == 200, latest.text
    assert feed.status_code == 200, feed.text
    assert proof.status_code == 200, proof.text
    assert unknown.status_code == 404
    assert health.json()["schema_version"] == "3.5"
    assert report.json()["policy_decision"] == "mcp_trusted"
    assert latest.json()["artifact_name"] == "normalized-mcp-inventory.json"
    assert feed.json()["target"] == "gateway"
    assert proof.json()["verification"]["proof_status"] == "mcp_proof_valid"
    assert "/api/mcp-trust/v1/health" in client.get("/openapi.json").text
    for response in (health, report, latest, feed, proof):
        _assert_public(response.json())


def test_mcp_trust_api_auth_and_unknown_targets(tmp_path: Path) -> None:
    client = TestClient(create_mcp_trust_api(_root_with_latest(tmp_path), token="mcp-token"))

    assert client.get("/api/mcp-trust/v1/health").status_code == 401
    authorized = client.get(
        "/api/mcp-trust/v1/health",
        headers={"authorization": "Bearer mcp-token"},
    )
    bad_feed = client.post(
        "/api/mcp-trust/v1/feeds/unknown",
        headers={"authorization": "Bearer mcp-token"},
    )

    assert authorized.status_code == 200, authorized.text
    assert bad_feed.status_code == 404
    _assert_public(authorized.json())


def test_python_mcp_trust_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_mcp_trust import McpTrustClient

    root = _root_with_latest(tmp_path)
    client = McpTrustClient(repo_root=root)

    health = client.get_health()
    report = client.get_report()
    latest = client.get_latest("normalized-mcp-inventory.json")
    feed = client.build_feed("gateway")
    proof = client.verify_proof()

    assert health["schema_version"] == "3.5"
    assert cast("dict[str, object]", report["report"])["report_status"] == "ready"
    assert latest["artifact_name"] == "normalized-mcp-inventory.json"
    assert feed["target"] == "gateway"
    assert cast("dict[str, object]", proof["verification"])["proof_status"] == "mcp_proof_valid"
    for payload in (health, report, latest, feed, proof):
        _assert_public(payload)


def test_python_mcp_trust_sdk_remote_paths(monkeypatch: object) -> None:
    from codetrials_mcp_trust import McpTrustClient

    calls: list[tuple[str, str]] = []

    def fake_get(self: Any, path: str) -> dict[str, object]:
        calls.append(("GET", path))
        return {"path": path}

    def fake_post(self: Any, path: str) -> dict[str, object]:
        calls.append(("POST", path))
        return {"path": path}

    monkeypatch_obj = cast(Any, monkeypatch)
    monkeypatch_obj.setattr(McpTrustClient, "_get", fake_get)
    monkeypatch_obj.setattr(McpTrustClient, "_post", fake_post)
    client = McpTrustClient(base_url="http://127.0.0.1:8765")

    client.get_health()
    client.get_report()
    client.get_latest("normalized-mcp-inventory.json")
    client.build_feed("gateway")
    client.verify_proof()

    assert ("GET", "/api/mcp-trust/v1/health") in calls
    assert ("GET", "/api/mcp-trust/v1/report") in calls
    assert ("GET", "/api/mcp-trust/v1/latest/normalized-mcp-inventory.json") in calls
    assert ("POST", "/api/mcp-trust/v1/feeds/gateway") in calls
    assert ("GET", "/api/mcp-trust/v1/proof/verify") in calls


def test_typescript_mcp_trust_sdk_surface() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "mcp-trust.ts").read_text(
        encoding="utf-8"
    )
    for method in ("getHealth", "getReport", "getLatest", "buildFeed", "verifyProof"):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./mcp-trust.js";' in index
