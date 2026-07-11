# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
"""v3.1 Public Launch Surface SDK tests."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _safe_site(root: Path) -> None:
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    (site / "index.html").write_text(
        "<html><body><h1>CodeTrials local_demo sample</h1>"
        "<p>Source-free assessment summary only.</p></body></html>",
        encoding="utf-8",
    )


def test_python_market_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_market import MarketClient

    _safe_site(tmp_path)
    client = MarketClient(repo_root=tmp_path)

    assert client.generate_market_positioning()["state"] == "positioning_ready"
    assert client.generate_landing_page()["state"] == "landing_page_ready"
    assert client.generate_demo_site()["state"] == "demo_site_ready"
    assert client.generate_report_gallery()["state"] == "report_gallery_ready"
    assert client.generate_demo_request_schema()["state"] == "demo_request_schema_ready"
    assert client.init_market_pipeline()["state"] == "pipeline_ready"
    lead = client.add_market_lead(persona="appsec", stage="discovery", source="warm_intro")
    assert lead["state"] == "pipeline_ready"
    assert client.move_market_lead("lead-0001", stage="demo")["state"] == "pipeline_lead_moved"
    assert client.generate_sales_call_plan("appsec")["state"] == "sales_call_plan_ready"
    assert client.generate_pilot_conversion_plan()["state"] == "pilot_conversion_plan_ready"
    assert client.validate_public_assets("site")["state"] == "public_assets_valid"

    readiness = client.get_market_readiness()
    assert readiness["state"] in {"launch_ready", "needs_follow_up"}
    assert int(str(readiness["present_sections"])) >= 8
    assert (tmp_path / ".codetrials" / "market" / "latest" / "pipeline.json").is_file()


def test_python_market_sdk_remote_paths(monkeypatch: object) -> None:
    from codetrials_market import MarketClient

    calls: list[tuple[str, str, dict[str, object] | None]] = []

    def fake_get(self: Any, path: str) -> dict[str, object]:
        calls.append(("GET", path, None))
        return {"path": path}

    def fake_post(
        self: Any,
        path: str,
        payload: dict[str, object] | None = None,
    ) -> dict[str, object]:
        calls.append(("POST", path, payload))
        return {"path": path, "payload": payload or {}}

    monkeypatch_obj = cast(Any, monkeypatch)
    monkeypatch_obj.setattr(MarketClient, "_get", fake_get)
    monkeypatch_obj.setattr(MarketClient, "_post", fake_post)
    client = MarketClient(base_url="http://127.0.0.1:8765")

    client.generate_market_positioning()
    client.generate_landing_page()
    client.generate_demo_site()
    client.generate_report_gallery()
    client.generate_demo_request_schema()
    client.init_market_pipeline()
    client.add_market_lead(persona="appsec", stage="discovery", source="warm_intro")
    client.move_market_lead("lead-0001", stage="demo")
    client.generate_sales_call_plan("appsec")
    client.generate_pilot_conversion_plan()
    client.validate_public_assets("site")
    client.get_market_readiness()

    assert (
        "POST",
        "/api/market/v1/positioning",
        {"offer": "ai-coding-agent-security-assessment"},
    ) in calls
    assert ("POST", "/api/market/v1/landing-page", {"profile": "security-platform"}) in calls
    assert (
        "POST",
        "/api/market/v1/demo-site",
        {"scenario": "ai-coding-agent-security-assessment"},
    ) in calls
    assert ("POST", "/api/market/v1/report-gallery", {"source": ".codetrials"}) in calls
    assert ("POST", "/api/market/v1/demo-request/schema", None) in calls
    assert (
        "POST",
        "/api/market/v1/pipeline",
        {"add_sample_lead": False, "reset": True},
    ) in calls
    assert (
        "POST",
        "/api/market/v1/pipeline",
        {"persona": "appsec", "stage": "discovery", "source": "warm_intro", "reset": False},
    ) in calls
    assert (
        "POST",
        "/api/market/v1/pipeline",
        {"lead_id": "lead-0001", "stage": "demo", "reset": False},
    ) in calls
    assert ("POST", "/api/market/v1/sales-call/plan", {"persona": "appsec"}) in calls
    assert ("POST", "/api/market/v1/pilot-conversion/plan", None) in calls
    assert ("POST", "/api/market/v1/validate-public-assets", {"path": "site"}) in calls
    assert ("GET", "/api/market/v1/readiness", None) in calls


def test_typescript_market_sdk_surface() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "market.ts").read_text(encoding="utf-8")
    for method in (
        "generateMarketPositioning",
        "generateLandingPage",
        "generateDemoSite",
        "generateReportGallery",
        "generateDemoRequestSchema",
        "initMarketPipeline",
        "addMarketLead",
        "moveMarketLead",
        "generateSalesCallPlan",
        "generatePilotConversionPlan",
        "validatePublicAssets",
        "getMarketReadiness",
    ):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./market.js";' in index


def test_market_sdk_examples_exist() -> None:
    assert (_REPO / "examples" / "sdk" / "market_sdk.py").is_file()
    assert (_REPO / "examples" / "sdk" / "market-sdk.ts").is_file()
