# pyright: reportUnknownArgumentType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false
"""v3.0 Launch Kit API tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.launch.api import create_launch_api


def test_launch_api_generates_workflow_artifacts(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))

    endpoints: tuple[tuple[str, dict[str, object]], ...] = (
        ("/api/launch/v1/intake", {"profile": "appsec"}),
        ("/api/launch/v1/intake/score", {}),
        ("/api/launch/v1/scope", {"profile": "github-mcp-ci"}),
        ("/api/launch/v1/map", {"profile": "14-day"}),
        ("/api/launch/v1/success-criteria", {"profile": "github-mcp-ci"}),
        ("/api/launch/v1/assessment", {}),
        ("/api/launch/v1/proposal", {"tier": "design-partner"}),
        ("/api/launch/v1/outreach/email", {"persona": "appsec"}),
        ("/api/launch/v1/outreach/linkedin", {"persona": "platform_lead"}),
        ("/api/launch/v1/pilot-summary", {}),
        ("/api/launch/v1/case-study", {"label": "local_demo"}),
    )

    states: list[str] = []
    for route, payload in endpoints:
        response = client.post(route, json=payload)
        assert response.status_code == 200, response.text
        body = response.json()
        states.append(str(body["state"]))
        assert body["schema_version"] == "3.0"
        assert body["label"] == "local_demo"
        assert str(body["path"]).startswith(".codetrials/launch/latest")
        assert "source-free" in body["privacy"]

    readiness = client.get("/api/launch/v1/readiness")
    assert readiness.status_code == 200
    readiness_body = readiness.json()
    assert readiness_body["state"] == "launch_ready"
    assert readiness_body["present_count"] == readiness_body["total_count"]
    assert "intake_created" in states
    assert "proposal_ready" in states

    latest = tmp_path / ".codetrials" / "launch" / "latest"
    for relative in (
        "intake.json",
        "qualification-score.json",
        "pilot-scope.md",
        "mutual-action-plan.md",
        "success-criteria.json",
        "assessment/executive-summary.md",
        "proposal.md",
        "outreach/appsec-email.md",
        "outreach/platform_lead-linkedin.md",
        "pilot-summary.md",
        "case-study-draft.md",
    ):
        assert (latest / relative).is_file()


def test_launch_api_rejects_private_input_and_does_not_echo_it(tmp_path: Path) -> None:
    client = TestClient(create_launch_api(tmp_path))
    secret_input = {
        "profile": "appsec",
        "email": "buyer@example.invalid",
        "success_goal": "look at https://private.example/repo",
    }

    rejected = client.post("/api/launch/v1/intake", json=secret_input)
    ok = client.post("/api/launch/v1/intake", json={"profile": "appsec"})

    assert rejected.status_code == 400
    assert ok.status_code == 200
    rendered = ok.text + rejected.text
    assert "buyer@example.invalid" not in rendered
    assert "https://private.example/repo" not in rendered


def test_launch_api_openapi_and_auth(tmp_path: Path) -> None:
    client = TestClient(create_launch_api(tmp_path, token="launch-token"))

    openapi = client.get("/openapi.json")
    missing_auth = client.post("/api/launch/v1/intake", json={"profile": "appsec"})
    authorized = client.post(
        "/api/launch/v1/intake",
        json={"profile": "appsec"},
        headers={"authorization": "Bearer launch-token"},
    )

    assert openapi.status_code == 200
    assert "/api/launch/v1/intake" in openapi.text
    assert missing_auth.status_code == 401
    assert authorized.status_code == 200
