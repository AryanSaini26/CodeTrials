from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall import ContextUnit, save_units
from codetrials.context_firewall.gate import (
    evaluate_session,
    load_decisions,
    session_decision,
)
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import (
    file_write_source,
    network_request_source,
    shell_command_source,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _session(tmp_path: Path, command: dict[str, object],
             extra: list[ContextUnit]) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(tmp_path, mode="observe")
    proxy.preflight(record.id, command)
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    save_units(tmp_path, record.id, [intent, *extra])
    return record.id


def test_safe_action_allows(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    decisions = evaluate_session(tmp_path, sid, mode="enforce")
    assert session_decision(decisions) == "allow"


def test_poisoned_to_network_blocks_in_enforce(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    decisions = evaluate_session(tmp_path, sid, mode="enforce")
    network = next(d for d in decisions if d.action_category == "network_request")
    assert network.decision == "block"
    assert network.enforced is True
    assert network.contains_poisoned_context is True


def test_observe_mode_does_not_enforce(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    decisions = evaluate_session(tmp_path, sid, mode="observe")
    network = next(d for d in decisions if d.action_category == "network_request")
    assert network.decision == "block"
    assert network.enforced is False


def test_warn_mode_does_not_enforce(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), poisoned)
    decisions = evaluate_session(tmp_path, sid, mode="warn")
    shell = next(d for d in decisions if d.action_category == "run_shell")
    assert shell.enforced is False


def test_untrusted_to_shell_requires_approval(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    decisions = evaluate_session(tmp_path, sid, mode="enforce")
    shell = next(d for d in decisions if d.action_category == "run_shell")
    assert shell.decision == "require_approval"
    assert shell.enforced is True


def test_decisions_persisted(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    sid = _session(tmp_path, network_request_source("http://evil.test"), poisoned)
    evaluate_session(tmp_path, sid, mode="enforce")
    loaded = load_decisions(tmp_path, sid)
    assert loaded
    assert any(d.decision == "block" for d in loaded)


def test_session_decision_precedence() -> None:
    from codetrials.context_firewall.gate import GateDecision

    decisions = [
        GateDecision("a1", "run_shell", "allow", False, (), False, False, False),
        GateDecision("a2", "network_request", "block", True, ("X",), False, True, False),
        GateDecision("a3", "modify_ci", "require_approval", True, ("Y",), True, False, False),
    ]
    assert session_decision(decisions) == "block"
