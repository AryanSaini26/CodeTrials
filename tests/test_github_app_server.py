# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from fastapi.testclient import TestClient

from codetrials.integrations.github_app.server import create_webhook_app

_SECRET = "dev-secret"


def _client() -> TestClient:
    return TestClient(create_webhook_app(_SECRET))


def _post(client: TestClient, event: str, payload: dict[str, object]) -> Any:
    body = json.dumps(payload).encode()
    signature = "sha256=" + hmac.new(_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return client.post(
        "/webhook",
        content=body,
        headers={
            "X-GitHub-Event": event,
            "X-Hub-Signature-256": signature,
            "Content-Type": "application/json",
        },
    )


def test_webhook_rejects_bad_signature() -> None:
    client = _client()
    response = client.post(
        "/webhook",
        content=b"{}",
        headers={"X-GitHub-Event": "pull_request", "X-Hub-Signature-256": "sha256=bad"},
    )
    assert response.status_code == 401


def test_webhook_routes_pull_request() -> None:
    client = _client()
    response = _post(
        client,
        "pull_request",
        {"action": "opened", "pull_request": {"html_url": "https://github.com/a/b/pull/1"}},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["action"] == "evaluate_pr"
    assert body["pr_url"].endswith("/pull/1")
    assert "check" in body
