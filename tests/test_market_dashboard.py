# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""v3.1 Public Launch Surface dashboard tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard


def _write(root: Path, relative: str, text: str = "source-free\n") -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _market_workspace(root: Path, *, private_contents: bool = False) -> Path:
    latest = root / ".codetrials" / "market" / "latest"
    content = (
        "buyer@example.invalid https://buyer.example token AKIA1234567890ABCDEF "
        "private artifact contents"
        if private_contents
        else "local_demo sample source-free market artifact"
    )
    for relative in (
        "positioning.json",
        "landing-page.md",
        "landing-page.html",
        "demo-request-schema.json",
        "discovery-call-plan.md",
        "call-notes-template.md",
        "pilot-conversion-plan.md",
        "market-report.html",
        "public-launch-checklist.md",
    ):
        _write(latest, relative, content)
    _write(latest, "reports/index.html", content)
    _write(
        latest,
        "pipeline.json",
        "{\n"
        '  "schema_version": "1.0",\n'
        '  "label": "local_demo / sample",\n'
        '  "leads": [\n'
        "    {\n"
        '      "lead_id": "lead-0001",\n'
        '      "persona_category": "appsec",\n'
        '      "company_size_bucket": "unknown",\n'
        '      "industry_bucket": "unknown",\n'
        '      "source_category": "warm_intro",\n'
        '      "stage": "discovery",\n'
        '      "qualification_bucket": "high",\n'
        '      "last_touch_bucket": "this_week",\n'
        '      "next_action_category": "schedule_discovery",\n'
        '      "notes_hash": null,\n'
        '      "artifact_links": []\n'
        "    }\n"
        "  ]\n"
        "}\n",
    )
    _write(
        latest,
        "public-asset-validation.json",
        "{\n"
        '  "schema_version": "1.0",\n'
        '  "state": "public_assets_valid",\n'
        '  "root": "site",\n'
        '  "checked_files": ["index.html"],\n'
        '  "skipped_files": [],\n'
        '  "issues": [],\n'
        '  "summary": "Public assets valid: checked 1 text file(s)."\n'
        "}\n",
    )
    return latest


def test_market_dashboard_routes_load_and_show_workflow_summaries(tmp_path: Path) -> None:
    _market_workspace(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    routes = (
        "/app/market",
        "/app/market/positioning",
        "/app/market/site",
        "/app/market/demo",
        "/app/market/reports",
        "/app/market/pipeline",
        "/app/market/sales-calls",
        "/app/market/launch-checklist",
        "/app/market/readiness",
    )

    for route in routes:
        response = client.get(route)
        assert response.status_code == 200
        assert "Public Launch Surface" in response.text
        assert "Privacy boundary" in response.text

    overview = client.get("/app/market")
    assert "CodeTrials Public Launch Surface" in overview.text
    assert "Pipeline summary" in overview.text
    assert "Total source-free leads: 1" in overview.text
    assert "discovery: 1" in overview.text
    assert "Launch checklist" in overview.text
    assert "launch_ready" in overview.text
    for label in (
        "Positioning",
        "Site",
        "Demo",
        "Reports",
        "Pipeline",
        "Sales calls",
        "Launch checklist",
        "Readiness",
    ):
        assert label in overview.text


def test_market_dashboard_does_not_render_artifact_contents(tmp_path: Path) -> None:
    _market_workspace(tmp_path, private_contents=True)
    client = TestClient(create_dashboard(tmp_path))

    forbidden = (
        "buyer@example.invalid",
        "https://buyer.example",
        "token",
        "AKIA1234567890ABCDEF",
        "private artifact contents",
    )

    for route in (
        "/app/market",
        "/app/market/positioning",
        "/app/market/site",
        "/app/market/demo",
        "/app/market/reports",
        "/app/market/pipeline",
        "/app/market/sales-calls",
        "/app/market/launch-checklist",
        "/app/market/readiness",
    ):
        response = client.get(route)
        assert response.status_code == 200
        for value in forbidden:
            assert value not in response.text


def test_market_dashboard_handles_missing_workspace(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))

    overview = client.get("/app/market")
    pipeline = client.get("/app/market/pipeline")

    assert overview.status_code == 200
    assert "Workspace: missing" in overview.text
    assert "incomplete" in overview.text
    assert "Pipeline summary: unavailable" in overview.text
    assert pipeline.status_code == 200
    assert "Status: missing" in pipeline.text
