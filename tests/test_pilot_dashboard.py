# pyright: reportMissingParameterType=false, reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard.app import create_dashboard
from codetrials.pilot.runtime_store import init_runtime_layout

_PAGES = (
    "/app/pilot",
    "/app/pilot/config",
    "/app/pilot/deploy",
    "/app/pilot/github",
    "/app/pilot/webhooks",
    "/app/pilot/mcp",
    "/app/pilot/ci",
    "/app/pilot/agents",
    "/app/pilot/telemetry",
    "/app/pilot/privacy",
    "/app/pilot/events",
    "/app/pilot/refresh",
    "/app/pilot/health",
    "/app/pilot/reports",
    "/app/pilot/proofs",
    "/app/pilot/metrics",
    "/app/pilot/readiness",
)


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _seed(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_json(latest / "github-webhook-events.json", {"event_count": 2, "events": []})
    _write_json(latest / "mcp-events.json", {"event_count": 3, "events": []})
    _write_json(latest / "ci-events.json", {"event_count": 4, "events": []})
    _write_json(latest / "agent-events.json", {"event_count": 5, "events": []})
    _write_json(
        latest / "normalized-telemetry.json",
        {
            "event_count": 14,
            "source_counts": {"github": 2, "mcp": 3},
            "privacy": "source-free",
            "events": [],
        },
    )
    _write_json(latest / "privacy-check.json", {"valid": False, "finding_count": 1})
    _write_json(latest / "refresh-result.json", {"state": "refresh_complete"})
    _write_json(latest / "pilot-proof.json", {"kind": "pilot_proof", "artifact_count": 3})
    (latest / "pilot-report.html").write_text("<html>pilot report</html>\n", encoding="utf-8")


def test_all_pilot_dashboard_pages_render(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    for page in _PAGES:
        response = client.get(page)
        assert response.status_code == 200, page
        assert "pilot" in response.text.lower()


def test_pilot_dashboard_shows_key_summaries(tmp_path: Path) -> None:
    _seed(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    assert "github_app" in client.get("/app/pilot/config").text
    assert "Events: 3" in client.get("/app/pilot/mcp").text
    assert "source_counts" in client.get("/app/pilot/telemetry").text
    assert "refresh_complete" in client.get("/app/pilot/refresh").text
    assert "artifact_count" in client.get("/app/pilot/proofs").text
    assert "integrations_configured" in client.get("/app/pilot/metrics").text
    assert "Blocking issues" in client.get("/app/pilot/readiness").text


def test_pilot_dashboard_hides_forbidden_artifact_content(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_json(
        latest / "normalized-telemetry.json",
        {"event_count": 1, "raw_prompt": "do not show this", "events": []},
    )
    client = TestClient(create_dashboard(tmp_path))

    telemetry = client.get("/app/pilot/telemetry")
    privacy = client.get("/app/pilot/privacy")

    assert telemetry.status_code == 200
    assert "do not show this" not in telemetry.text
    assert "raw_prompt" not in telemetry.text
    assert "raw_prompt" not in privacy.text
