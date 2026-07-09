# pyright: reportMissingParameterType=false, reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false
"""Phase 31: Production Pilot Runtime SDKs."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))


def _event() -> dict[str, object]:
    return {
        "event_type": "mcp_tool_call",
        "tool_category": "github",
        "permission_category": "github_pr_create",
        "input_label": "repo_internal",
        "output_label": "public",
        "decision_category": "allowed",
    }


def test_python_pilot_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_pilot import PilotClient

    client = PilotClient(repo_root=tmp_path)
    assert client.init_pilot()["initialized"] is True

    deploy = client.generate_pilot_deploy_bundle(tmp_path / "bundle")
    assert deploy["valid"] is True
    assert (tmp_path / "bundle" / "compose.yaml").is_file()

    manifest = client.generate_pilot_github_manifest(profile="observe-only")
    assert manifest["private_key_present"] is False

    mcp = client.ingest_pilot_mcp_event(_event())
    assert mcp["event_count"] == 1
    assert client.ingest_pilot_github_event({"event_type": "pull_request"})["event_count"] == 1
    assert client.ingest_pilot_ci_event({"event_type": "workflow_run"})["event_count"] == 1
    assert client.ingest_pilot_agent_event({"event_type": "agent_session"})["event_count"] == 1

    telemetry = client.normalize_pilot_telemetry()
    assert telemetry["event_count"] == 4
    privacy = client.check_pilot_privacy(telemetry)
    assert privacy["valid"] is True
    refresh = client.run_pilot_refresh()
    assert refresh["kind"] == "pilot_refresh_result"
    assert client.get_pilot_health()["schema_version"] == "2.7"
    assert client.get_pilot_proof()["schema_version"] == "2.7"
    assert client.verify_pilot_proof()["valid"] is False
    assert client.get_pilot_metrics()["kind"] == "pilot_metrics"


def test_python_pilot_sdk_rejects_forbidden_event(tmp_path: Path) -> None:
    from codetrials_pilot import PilotClient, PilotSDKError

    client = PilotClient(repo_root=tmp_path)
    client.init_pilot()
    with pytest.raises(PilotSDKError):
        client.ingest_pilot_agent_event({"raw_prompt": "do the private thing"})


def test_python_pilot_sdk_remote_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    from codetrials_pilot import PilotClient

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

    monkeypatch.setattr(PilotClient, "_get", fake_get)
    monkeypatch.setattr(PilotClient, "_post", fake_post)
    client = PilotClient(base_url="http://127.0.0.1:8765")

    client.init_pilot()
    client.get_pilot_status()
    client.ingest_pilot_github_event({"event_type": "pull_request"})
    client.ingest_pilot_mcp_event(_event())
    client.ingest_pilot_ci_event({"event_type": "workflow_run"})
    client.ingest_pilot_agent_event({"event_type": "agent_session"})
    client.normalize_pilot_telemetry()
    client.check_pilot_privacy({"events": []})
    client.run_pilot_refresh()
    client.get_pilot_health()
    client.get_pilot_proof()
    client.verify_pilot_proof()
    client.get_pilot_metrics()

    assert ("POST", "/api/pilot/v1/init", None) in calls
    assert ("GET", "/api/pilot/v1/status", None) in calls
    assert (
        "POST",
        "/api/pilot/v1/github/events",
        {"events": [{"event_type": "pull_request"}]},
    ) in calls
    privacy_call = next(call for call in calls if call[1] == "/api/pilot/v1/privacy/check")
    payload = cast(dict[str, object], privacy_call[2])
    assert payload["profile"] == "source-free"
    assert ("GET", "/api/pilot/v1/metrics", None) in calls


def test_typescript_pilot_sdk_surface() -> None:
    repo = Path(__file__).resolve().parents[1]
    ts = (repo / "sdk" / "typescript" / "src" / "pilot.ts").read_text(encoding="utf-8")
    for method in (
        "initPilot",
        "getPilotStatus",
        "generatePilotDeployBundle",
        "generatePilotGithubManifest",
        "ingestPilotGithubEvent",
        "ingestPilotMcpEvent",
        "ingestPilotCiEvent",
        "ingestPilotAgentEvent",
        "normalizePilotTelemetry",
        "checkPilotPrivacy",
        "runPilotRefresh",
        "getPilotHealth",
        "getPilotProof",
        "verifyPilotProof",
        "getPilotMetrics",
    ):
        assert method in ts
    index = (repo / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./pilot.js";' in index


def test_pilot_sdk_examples_exist() -> None:
    repo = Path(__file__).resolve().parents[1]
    assert (repo / "examples" / "sdk" / "pilot_sdk.py").is_file()
    assert (repo / "examples" / "sdk" / "pilot-sdk.ts").is_file()
