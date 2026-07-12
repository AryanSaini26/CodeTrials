# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false
"""Batch 11: v3.4 live API and SDK surfaces."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, cast

from fastapi.testclient import TestClient

from codetrials.change.common import find_forbidden_keys
from codetrials.dashboard import create_dashboard
from codetrials.live.api import create_live_api
from codetrials.risk import scan_and_redact

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _fixture() -> dict[str, object]:
    value = json.loads(
        (_REPO / "fixtures/live/github/pull-request-opened.json").read_text(encoding="utf-8")
    )
    assert isinstance(value, dict)
    return cast("dict[str, object]", value)


_SCANNER: dict[str, object] = {
    "scanners": [
        {
            "scanner": "semgrep",
            "status": "passed",
            "issue_count": 0,
            "highest_severity": "none",
            "freshness": "fresh",
            "scope": "full",
            "blocking": "advisory",
        }
    ]
}


def _assert_public(payload: object) -> None:
    text = json.dumps(payload, sort_keys=True)
    public = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    assert find_forbidden_keys(public) == []
    assert not scan_and_redact(text, "live-api-sdk-test.json").matches
    assert "codetrials-live-fixture-secret" not in text


def test_live_api_dashboard_flow_and_openapi(tmp_path: Path) -> None:
    client = TestClient(create_dashboard(tmp_path))

    normalized = client.post("/api/live/v1/webhook/normalize", json=_fixture())
    assert normalized.status_code == 200, normalized.text
    normalized_body = normalized.json()
    assert normalized_body["schema_version"] == "3.4"
    assert normalized_body["state"] == "webhook_normalized"
    _assert_public(normalized_body)

    assurance = client.post(
        "/api/live/v1/assurance/run",
        json={"event": normalized_body["normalized_event"], "scanner": _SCANNER},
    )
    assert assurance.status_code == 200, assurance.text
    assurance_body = assurance.json()
    assert assurance_body["artifact"] == "assurance_run"
    assert assurance_body["proof_valid"] is True
    _assert_public(assurance_body)

    check = client.post(
        "/api/live/v1/checks/preview",
        json={"assurance": assurance_body["assurance"]},
    )
    assert check.status_code == 200, check.text
    assert check.json()["check"]["state"] == "check_preview_ready"

    comment = client.post(
        "/api/live/v1/comments/preview",
        json={"assurance": assurance_body["assurance"]},
    )
    assert comment.status_code == 200, comment.text
    assert "CodeTrials Agentic Change Assurance" in comment.json()["markdown"]
    _assert_public(comment.json())

    ci = client.post("/api/live/v1/ci/workflow/generate", json={"mode": "strict-gate"})
    assert ci.status_code == 200, ci.text
    assert "codetrials live assurance run" in ci.json()["workflow"]
    _assert_public(ci.json())

    health = client.get("/api/live/v1/health")
    readiness = client.get("/api/live/v1/readiness")
    assert health.status_code == 200
    assert readiness.status_code == 200
    assert readiness.json()["state"] in {"live_readiness_ready", "live_readiness_blocked"}
    assert "/api/live/v1/webhook/normalize" in client.get("/openapi.json").text


def test_live_api_auth_and_raw_secret_boundaries(tmp_path: Path) -> None:
    client = TestClient(create_live_api(tmp_path, token="live-token"))
    assert client.get("/api/live/v1/health").status_code == 401
    assert client.get(
        "/api/live/v1/health",
        headers={"authorization": "Bearer live-token"},
    ).status_code == 200

    normalized = client.post(
        "/api/live/v1/webhook/normalize",
        json=_fixture(),
        headers={"authorization": "Bearer live-token"},
    )
    assert normalized.status_code == 200, normalized.text
    assert "codetrials-live-fixture-secret" not in normalized.text

    rejected = client.post(
        "/api/live/v1/checks/preview",
        json={"raw_diff": "super-secret source goes here"},
        headers={"authorization": "Bearer live-token"},
    )
    assert rejected.status_code == 400
    assert "super-secret source goes here" not in rejected.text


def test_python_live_sdk_local_flow(tmp_path: Path) -> None:
    from codetrials_live import LiveClient

    client = LiveClient(repo_root=tmp_path)
    normalized = client.normalize_webhook_fixture(_fixture())
    assert normalized["state"] == "webhook_normalized"
    event = cast("dict[str, object]", normalized["normalized_event"])

    assurance = client.run_live_assurance(event=event, scanner=_SCANNER)
    assert assurance["state"] == "assurance_run_ready"
    assert assurance["proof_valid"] is True

    check = client.preview_check(assurance)
    assert check["state"] == "check_preview_ready"
    comment = client.preview_pr_comment(assurance)
    assert comment["state"] == "pr_comment_preview_ready"
    assert "markdown" in comment
    health = client.get_live_health()
    assert health["schema_version"] == "3.4"
    workflow = client.generate_ci_workflow("comment-only")
    assert workflow["state"] == "ci_template_ready"
    assert "pull-requests: write" in str(workflow["workflow"])

    for payload in (normalized, assurance, check, comment, health, workflow):
        _assert_public(payload)


def test_python_live_sdk_remote_paths(monkeypatch: object) -> None:
    from codetrials_live import LiveClient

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
    monkeypatch_obj.setattr(LiveClient, "_get", fake_get)
    monkeypatch_obj.setattr(LiveClient, "_post", fake_post)
    client = LiveClient(base_url="http://127.0.0.1:8765")

    client.normalize_webhook_fixture(_fixture())
    client.run_live_assurance({"state": "webhook_normalized"}, _SCANNER)
    client.preview_check({"state": "assurance_run_ready"})
    client.preview_pr_comment({"state": "assurance_run_ready"})
    client.get_live_health()
    client.generate_ci_workflow("check-required")

    assert ("POST", "/api/live/v1/webhook/normalize", _fixture()) in calls
    assert (
        "POST",
        "/api/live/v1/assurance/run",
        {"event": {"state": "webhook_normalized"}, "scanner": _SCANNER},
    ) in calls
    assert (
        "POST",
        "/api/live/v1/checks/preview",
        {"assurance": {"state": "assurance_run_ready"}},
    ) in calls
    assert (
        "POST",
        "/api/live/v1/comments/preview",
        {"assurance": {"state": "assurance_run_ready"}},
    ) in calls
    assert ("GET", "/api/live/v1/health", None) in calls
    assert (
        "POST",
        "/api/live/v1/ci/workflow/generate",
        {"mode": "check-required"},
    ) in calls


def test_typescript_live_sdk_surface() -> None:
    ts = (_REPO / "sdk" / "typescript" / "src" / "live.ts").read_text(encoding="utf-8")
    for method in (
        "normalizeWebhookFixture",
        "runLiveAssurance",
        "previewCheck",
        "previewPrComment",
        "getLiveHealth",
        "getLiveReadiness",
        "generateCiWorkflow",
    ):
        assert method in ts
    index = (_REPO / "sdk" / "typescript" / "src" / "index.ts").read_text(encoding="utf-8")
    assert 'export * from "./live.js";' in index
