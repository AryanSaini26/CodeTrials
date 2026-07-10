# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
"""v3.0 Launch Kit SDK tests."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def test_python_launch_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_launch import LaunchClient

    client = LaunchClient(repo_root=tmp_path)

    assert client.create_launch_intake("appsec")["state"] == "intake_created"
    assert str(client.score_launch_intake()["state"]).startswith("lead_")
    assert client.generate_launch_scope("github-mcp-ci")["state"] == "pilot_scope_ready"
    assert client.generate_mutual_action_plan("14-day")["state"] == "mutual_action_plan_ready"
    assert client.generate_success_criteria("github-mcp-ci")["state"] == "success_criteria_ready"
    assert client.build_launch_assessment()["state"] == "assessment_package_ready"
    assert client.generate_launch_proposal("design-partner")["state"] == "proposal_ready"
    assert client.generate_launch_email("appsec")["state"] == "outreach_ready"
    assert client.generate_launch_linkedin("platform_lead")["state"] == "outreach_ready"
    assert client.generate_pilot_summary()["state"] == "pilot_summary_ready"
    assert client.draft_case_study("local_demo")["state"] == "case_study_draft_ready"

    readiness = client.get_launch_readiness()
    assert readiness["state"] == "launch_ready"
    assert readiness["present_count"] == readiness["total_count"]
    assert (tmp_path / ".codetrials" / "launch" / "latest" / "proposal.md").is_file()


def test_python_launch_sdk_remote_paths(monkeypatch: object) -> None:
    from codetrials_launch import LaunchClient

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
    monkeypatch_obj.setattr(LaunchClient, "_get", fake_get)
    monkeypatch_obj.setattr(LaunchClient, "_post", fake_post)
    client = LaunchClient(base_url="http://127.0.0.1:8765")

    client.create_launch_intake("appsec")
    client.score_launch_intake(profile="appsec")
    client.generate_launch_scope("github-mcp-ci")
    client.generate_mutual_action_plan("14-day")
    client.generate_success_criteria("github-mcp-ci")
    client.build_launch_assessment()
    client.generate_launch_proposal("design-partner")
    client.generate_launch_email("appsec")
    client.generate_launch_linkedin("platform_lead")
    client.generate_pilot_summary()
    client.draft_case_study("local_demo")
    client.get_launch_readiness()

    assert ("POST", "/api/launch/v1/intake", {"profile": "appsec"}) in calls
    assert ("POST", "/api/launch/v1/intake/score", {"profile": "appsec"}) in calls
    assert ("POST", "/api/launch/v1/scope", {"profile": "github-mcp-ci"}) in calls
    assert ("POST", "/api/launch/v1/map", {"profile": "14-day"}) in calls
    assert ("POST", "/api/launch/v1/success-criteria", {"profile": "github-mcp-ci"}) in calls
    assert ("POST", "/api/launch/v1/assessment", None) in calls
    assert ("POST", "/api/launch/v1/proposal", {"tier": "design-partner"}) in calls
    assert ("POST", "/api/launch/v1/outreach/email", {"persona": "appsec"}) in calls
    assert (
        "POST",
        "/api/launch/v1/outreach/linkedin",
        {"persona": "platform_lead"},
    ) in calls
    assert ("POST", "/api/launch/v1/pilot-summary", None) in calls
    assert ("POST", "/api/launch/v1/case-study", {"label": "local_demo"}) in calls
    assert ("GET", "/api/launch/v1/readiness", None) in calls


def test_typescript_launch_sdk_surface() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "launch.ts").read_text(encoding="utf-8")
    for method in (
        "createLaunchIntake",
        "scoreLaunchIntake",
        "generateLaunchScope",
        "generateMutualActionPlan",
        "generateSuccessCriteria",
        "buildLaunchAssessment",
        "generateLaunchProposal",
        "generateLaunchEmail",
        "generateLaunchLinkedin",
        "generatePilotSummary",
        "draftCaseStudy",
        "getLaunchReadiness",
    ):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./launch.js";' in index


def test_launch_sdk_examples_exist() -> None:
    assert (_REPO / "examples" / "sdk" / "launch_sdk.py").is_file()
    assert (_REPO / "examples" / "sdk" / "launch-sdk.ts").is_file()
