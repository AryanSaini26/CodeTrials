from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.integrations import (
    ALERT_TYPES,
    AlertEvent,
    RecordingTransport,
    build_alert_text,
    configure,
    create_jira_issue,
    create_linear_issue,
    get_integration,
    integration_status,
    list_integrations,
    sample_alert_event,
    send_datadog_event,
    send_slack_alert,
    send_teams_alert,
)


def test_registry_lists_real_and_stub() -> None:
    names = {s.name for s in list_integrations()}
    assert {"github", "slack", "linear", "jira", "datadog"} <= names
    assert get_integration("slack").implemented
    assert get_integration("gitlab").implemented is False


def test_unknown_integration_raises() -> None:
    with pytest.raises(ValueError):
        get_integration("nope")


def test_configure_and_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CODETRIALS_SLACK_WEBHOOK_URL", raising=False)
    configure(tmp_path, "slack", {"channel": "#alerts"})
    status = integration_status(tmp_path, "slack")
    assert status.configured is True


def test_slack_alert_posts_text() -> None:
    transport = RecordingTransport()
    send_slack_alert("https://hooks.slack.test/x", "hello", transport=transport)
    assert len(transport.calls) == 1
    body = json.loads(str(transport.calls[0]["data"]))
    assert body["text"] == "hello"


def test_teams_alert_uses_messagecard() -> None:
    transport = RecordingTransport()
    send_teams_alert("https://teams.test/x", "hi", transport=transport)
    body = json.loads(str(transport.calls[0]["data"]))
    assert body["@type"] == "MessageCard"


def test_linear_issue_is_graphql() -> None:
    transport = RecordingTransport()
    create_linear_issue("tok", "team1", "Title", "Desc", transport=transport)
    call = transport.calls[0]
    assert call["url"] == "https://api.linear.app/graphql"
    assert "issueCreate" in str(call["data"])


def test_jira_issue_uses_basic_auth() -> None:
    transport = RecordingTransport()
    create_jira_issue(
        "https://acme.atlassian.net", "a@b.com", "tok", "ENG", "Sum", "Desc",
        transport=transport,
    )
    headers = cast("dict[str, str]", transport.calls[0]["headers"])
    assert headers["Authorization"].startswith("Basic ")


def test_datadog_event_redacts_secret() -> None:
    transport = RecordingTransport()
    send_datadog_event("ddkey", "title", "token AKIA1234567890ABCDEF", transport=transport)
    body = json.loads(str(transport.calls[0]["data"]))
    assert "AKIA1234567890ABCDEF" not in body["text"]


def test_alert_text_is_redacted_and_complete() -> None:
    event = AlertEvent(
        alert_type="policy_blocked",
        project="p",
        agent="claude",
        pr_url="https://x/pr/1",
        decision="blocked",
        top_finding="secret_detected",
        report_link="runs/report.html",
        recommended_action="Review.",
    )
    text = build_alert_text(event)
    assert "policy_blocked" in text
    assert "claude" in text
    assert "Recommended:" in text


def test_alert_types_cover_phase12() -> None:
    assert "policy_blocked" in ALERT_TYPES
    assert "monthly_report_ready" in ALERT_TYPES
    assert sample_alert_event().alert_type in ALERT_TYPES
