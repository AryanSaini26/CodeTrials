# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""v3.0 Launch Kit dashboard tests."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard


def _write(root: Path, relative: str, text: str = "source-free\n") -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _launch_workspace(root: Path) -> Path:
    latest = root / ".codetrials" / "launch" / "latest"
    _write(
        latest,
        "intake.json",
        '{"email":"buyer@example.invalid","url":"https://buyer.example","token":"secret"}',
    )
    for relative in (
        "qualification-score.json",
        "pilot-scope.md",
        "mutual-action-plan.md",
        "success-criteria.json",
        "assessment/executive-summary.md",
        "launch-security-review-package/README.md",
        "proposal.md",
        "outreach/appsec-email.md",
        "pilot-summary.md",
        "case-study-draft.md",
        "launch-report.html",
    ):
        _write(latest, relative, "private artifact contents must not render\n")
    return latest


def test_launch_dashboard_routes_load_and_show_artifact_status(tmp_path: Path) -> None:
    _launch_workspace(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    routes = (
        "/app/launch",
        "/app/launch/intake",
        "/app/launch/scope",
        "/app/launch/assessment",
        "/app/launch/proposal",
        "/app/launch/outreach",
        "/app/launch/pilot-summary",
        "/app/launch/readiness",
    )

    for route in routes:
        response = client.get(route)
        assert response.status_code == 200
        assert "Launch Kit" in response.text
        assert "Privacy boundary" in response.text

    overview = client.get("/app/launch")
    assert "CodeTrials Launch Kit" in overview.text
    for label in (
        "Intake",
        "Scope",
        "Assessment",
        "Proposal",
        "Outreach",
        "Pilot summary",
        "Readiness",
    ):
        assert label in overview.text
    assert "present" in overview.text
    assert "launch_ready" in overview.text


def test_launch_dashboard_does_not_render_artifact_contents(tmp_path: Path) -> None:
    _launch_workspace(tmp_path)
    client = TestClient(create_dashboard(tmp_path))

    forbidden = (
        "buyer@example.invalid",
        "https://buyer.example",
        "token",
        "private artifact contents",
    )

    for route in (
        "/app/launch",
        "/app/launch/intake",
        "/app/launch/scope",
        "/app/launch/assessment",
        "/app/launch/proposal",
        "/app/launch/outreach",
        "/app/launch/pilot-summary",
        "/app/launch/readiness",
    ):
        response = client.get(route)
        assert response.status_code == 200
        for value in forbidden:
            assert value not in response.text


def test_launch_dashboard_handles_missing_workspace(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))

    overview = client.get("/app/launch")
    scope = client.get("/app/launch/scope")

    assert overview.status_code == 200
    assert "Workspace: missing" in overview.text
    assert "incomplete" in overview.text
    assert scope.status_code == 200
    assert "Status: missing" in scope.text
