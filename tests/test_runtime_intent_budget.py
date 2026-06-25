import json
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.budget import evaluate_budget
from codetrials.runtime.intent import create_intent_certificate, load_intent_certificate
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, shell_command_source


def test_intent_certificate_extracts_forbidden_scope(tmp_path: Path) -> None:
    certificate = create_intent_certificate(
        "Fix the auth token expiry bug without changing CI or dependencies",
        repo=tmp_path,
    )
    path = tmp_path / "intent.json"
    path.write_text(certificate.to_json(), encoding="utf-8")

    loaded = load_intent_certificate(path)

    assert loaded.raw_request.startswith("Fix the auth")
    assert loaded.task_type == "bugfix"
    assert "auth" in loaded.allowed_domains
    assert "ci" in loaded.forbidden_domains
    assert "dependencies" in loaded.forbidden_domains
    assert ".github/workflows/**" in loaded.forbidden_paths


def test_proxy_blocks_actions_forbidden_by_intent(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    certificate = create_intent_certificate(
        "Fix the auth bug without changing CI or payments", repo=tmp_path
    )
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent=certificate.raw_request,
        repo_id=str(tmp_path),
        normalized_intent=json.loads(certificate.to_json()),
    )
    history.insert_runtime_session(session)

    decision = RuntimeProxy(tmp_path, mode="enforce").preflight(
        session.id, file_write_source("payments/checkout.py")
    )

    assert decision.decision == "block"
    assert decision.reason_code == "runtime.intent.forbidden"


def test_budget_tracks_commands_and_blocks_excess(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    certificate = create_intent_certificate("Fix auth bug", repo=tmp_path)
    certificate.max_scope["max_commands"] = 1
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent=certificate.raw_request,
        repo_id=str(tmp_path),
        normalized_intent=json.loads(certificate.to_json()),
    )
    history.insert_runtime_session(session)
    proxy = RuntimeProxy(tmp_path, mode="enforce")

    first = proxy.preflight(session.id, shell_command_source("python -m pytest"))
    second = proxy.preflight(session.id, shell_command_source("python -m pytest"))
    status = evaluate_budget(history, session.id)

    assert first.decision == "allow"
    assert second.decision == "block"
    assert second.reason_code == "runtime.budget.exceeded"
    assert status.usage.commands == 2
