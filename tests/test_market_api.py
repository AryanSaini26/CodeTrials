# pyright: reportUnknownArgumentType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
"""v3.1 Public Launch Surface API tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.market.api import create_market_api


def _safe_site(root: Path) -> None:
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    (site / "index.html").write_text(
        "<html><body><h1>CodeTrials local_demo sample</h1>"
        "<p>Source-free assessment summary only.</p></body></html>",
        encoding="utf-8",
    )


def test_market_api_generates_workflow_artifacts(tmp_path: Path) -> None:
    _safe_site(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    endpoints: tuple[tuple[str, dict[str, object]], ...] = (
        (
            "/api/market/v1/positioning",
            {"offer": "ai-coding-agent-security-assessment"},
        ),
        ("/api/market/v1/landing-page", {"profile": "security-platform"}),
        (
            "/api/market/v1/demo-site",
            {"scenario": "ai-coding-agent-security-assessment"},
        ),
        ("/api/market/v1/report-gallery", {"source": ".codetrials"}),
        ("/api/market/v1/demo-request/schema", {}),
        (
            "/api/market/v1/pipeline",
            {"persona": "appsec", "stage": "discovery", "source": "warm_intro"},
        ),
        ("/api/market/v1/sales-call/plan", {"persona": "appsec"}),
        ("/api/market/v1/pilot-conversion/plan", {}),
        ("/api/market/v1/validate-public-assets", {"path": "site"}),
    )

    states: list[str] = []
    for route, payload in endpoints:
        response = client.post(route, json=payload)
        assert response.status_code == 200, response.text
        body = response.json()
        states.append(str(body["state"]))
        assert body["schema_version"] == "3.1"
        assert body["label"] == "local_demo"
        assert "source-free" in body["privacy"]
        assert "sha256" in body

    pipeline = client.get("/api/market/v1/pipeline")
    readiness = client.get("/api/market/v1/readiness")

    assert pipeline.status_code == 200, pipeline.text
    assert pipeline.json()["lead_count"] == 1
    assert readiness.status_code == 200
    assert readiness.json()["state"] in {"launch_ready", "needs_follow_up"}
    assert readiness.json()["present_sections"] >= 8
    assert "positioning_ready" in states
    assert "public_assets_valid" in states

    latest = tmp_path / ".codetrials" / "market" / "latest"
    for relative in (
        "positioning.json",
        "landing-page.md",
        "landing-page.html",
        "demo-request-schema.json",
        "pipeline.json",
        "discovery-call-plan.md",
        "call-notes-template.md",
        "pilot-conversion-plan.md",
        "public-asset-validation.json",
    ):
        assert (latest / relative).is_file()
    assert (tmp_path / "site" / "demo" / "index.html").is_file()
    assert (tmp_path / "site" / "reports" / "index.html").is_file()


def test_market_api_rejects_private_input_and_does_not_echo_it(tmp_path: Path) -> None:
    client = TestClient(create_market_api(tmp_path))
    secret_input = {
        "profile": "security-platform",
        "email": "buyer@example.invalid",
        "notes": "look at https://private.example/repo",
    }

    rejected = client.post("/api/market/v1/landing-page", json=secret_input)
    ok = client.post("/api/market/v1/landing-page", json={"profile": "security-platform"})

    assert rejected.status_code == 400
    assert ok.status_code == 200
    rendered = rejected.text + ok.text
    assert "buyer@example.invalid" not in rendered
    assert "https://private.example/repo" not in rendered


def test_market_api_openapi_auth_and_path_validation(tmp_path: Path) -> None:
    client = TestClient(create_market_api(tmp_path, token="market-token"))

    openapi = client.get("/openapi.json")
    missing_auth = client.post("/api/market/v1/positioning", json={})
    authorized = client.post(
        "/api/market/v1/positioning",
        json={},
        headers={"authorization": "Bearer market-token"},
    )
    escape = client.post(
        "/api/market/v1/validate-public-assets",
        json={"path": "../outside"},
        headers={"authorization": "Bearer market-token"},
    )

    assert openapi.status_code == 200
    assert "/api/market/v1/positioning" in openapi.text
    assert missing_auth.status_code == 401
    assert authorized.status_code == 200
    assert escape.status_code == 400
