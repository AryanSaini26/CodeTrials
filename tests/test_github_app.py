from __future__ import annotations

import hashlib
import hmac
import json

from codetrials.integrations.github_app import (
    build_app_comment,
    build_check_run,
    handle_event,
    parse_comment_command,
    parse_event,
    parse_installation,
    verify_signature,
)

_SECRET = "dev-secret"


def _sign(body: bytes) -> str:
    return "sha256=" + hmac.new(_SECRET.encode(), body, hashlib.sha256).hexdigest()


def test_verify_signature_roundtrip() -> None:
    body = b'{"action":"opened"}'
    assert verify_signature(_SECRET, body, _sign(body))
    assert not verify_signature(_SECRET, body, "sha256=deadbeef")
    assert not verify_signature(_SECRET, body, None)


def test_pull_request_event_triggers_evaluation() -> None:
    payload: dict[str, object] = {
        "action": "opened",
        "pull_request": {"html_url": "https://github.com/acme/app/pull/7"},
    }
    action = handle_event(parse_event("pull_request", payload))
    assert action.kind == "evaluate_pr"
    assert action.pr_url == "https://github.com/acme/app/pull/7"


def test_issue_comment_command_routes() -> None:
    payload: dict[str, object] = {
        "action": "created",
        "issue": {"pull_request": {}, "html_url": "https://github.com/acme/app/pull/9"},
        "comment": {"body": "please /codetrials run security"},
    }
    action = handle_event(parse_event("issue_comment", payload))
    assert action.kind == "run_command"
    assert action.command is not None
    assert action.command.name == "run"
    assert "security" in action.command.args


def test_unrecognized_comment_is_ignored() -> None:
    payload: dict[str, object] = {
        "action": "created",
        "issue": {"pull_request": {}, "html_url": "x"},
        "comment": {"body": "just a normal comment"},
    }
    action = handle_event(parse_event("issue_comment", payload))
    assert action.kind == "ignore"


def test_parse_comment_command_options() -> None:
    command = parse_comment_command("/codetrials run suite=auth agents=codex,claude attempts=3")
    assert command is not None
    assert command.name == "run"
    assert command.options["suite"] == "auth"
    assert command.options["attempts"] == "3"


def test_check_run_mapping() -> None:
    assert build_check_run("block").conclusion == "failure"
    assert build_check_run("pass").conclusion == "success"
    assert build_check_run("warn").conclusion == "neutral"
    assert build_check_run("require_approval").conclusion == "action_required"


def test_app_comment_contains_badge_and_link() -> None:
    comment = build_app_comment(
        "block", agent="claude", finding_count=2, report_url="http://localhost/r/1"
    )
    assert "CodeTrials: blocked" in comment
    assert "http://localhost/r/1" in comment


def test_parse_installation() -> None:
    payload = json.loads('{"installation": {"id": 42, "account": {"login": "acme"}}}')
    installation = parse_installation(payload)
    assert installation is not None
    assert installation.id == 42
    assert installation.account == "acme"
