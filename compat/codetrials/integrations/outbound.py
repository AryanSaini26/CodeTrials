"""Outbound integrations: Slack, Teams, Linear, Jira, Datadog.

All payloads are redacted before sending; none ever include source code, diffs,
logs, or secrets. Each call accepts an injectable ``transport`` for testing.
"""

from __future__ import annotations

from codetrials.integrations.transport import HttpResponse, Transport, post_json
from codetrials.risk import scan_and_redact


def _redact(text: str) -> str:
    return scan_and_redact(text, "integration-message.txt").text


def send_slack_alert(
    webhook_url: str, text: str, *, transport: Transport | None = None
) -> HttpResponse:
    return post_json(webhook_url, {"text": _redact(text)}, transport=transport)


def send_teams_alert(
    webhook_url: str, text: str, *, transport: Transport | None = None
) -> HttpResponse:
    payload: dict[str, object] = {
        "@type": "MessageCard",
        "@context": "https://schema.org/extensions",
        "summary": "CodeTrials alert",
        "text": _redact(text),
    }
    return post_json(webhook_url, payload, transport=transport)


def create_linear_issue(
    api_token: str,
    team_id: str,
    title: str,
    description: str,
    *,
    transport: Transport | None = None,
) -> HttpResponse:
    mutation = (
        "mutation IssueCreate($title:String!,$desc:String,$team:String!){"
        "issueCreate(input:{title:$title,description:$desc,teamId:$team})"
        "{success issue{id identifier}}}"
    )
    payload: dict[str, object] = {
        "query": mutation,
        "variables": {"title": _redact(title), "desc": _redact(description), "team": team_id},
    }
    return post_json(
        "https://api.linear.app/graphql",
        payload,
        headers={"Authorization": api_token},
        transport=transport,
    )


def create_jira_issue(
    base_url: str,
    email: str,
    api_token: str,
    project_key: str,
    summary: str,
    description: str,
    *,
    transport: Transport | None = None,
) -> HttpResponse:
    import base64

    auth = base64.b64encode(f"{email}:{api_token}".encode()).decode("ascii")
    payload: dict[str, object] = {
        "fields": {
            "project": {"key": project_key},
            "summary": _redact(summary),
            "description": _redact(description),
            "issuetype": {"name": "Task"},
        }
    }
    return post_json(
        f"{base_url.rstrip('/')}/rest/api/2/issue",
        payload,
        headers={"Authorization": f"Basic {auth}"},
        transport=transport,
    )


def send_datadog_event(
    api_key: str,
    title: str,
    text: str,
    *,
    site: str = "datadoghq.com",
    transport: Transport | None = None,
) -> HttpResponse:
    payload: dict[str, object] = {
        "title": _redact(title),
        "text": _redact(text),
        "alert_type": "warning",
        "source_type_name": "codetrials",
    }
    return post_json(
        f"https://api.{site}/api/v1/events",
        payload,
        headers={"DD-API-KEY": api_key},
        transport=transport,
    )
