from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall import (
    ContextUnit,
    InfluenceReport,
    analyze_influence,
    build_graph,
    influence_explanation,
    save_units,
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


def _build(
    tmp_path: Path, *, command: dict[str, object], extra_units: list[ContextUnit]
) -> InfluenceReport:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(tmp_path, mode="observe")
    proxy.preflight(record.id, command)
    intent = make_context_unit(
        session_id=record.id, content="Fix bug", context_class="user_prompt"
    )
    units = [intent, *extra_units]
    save_units(tmp_path, record.id, units)
    return analyze_influence(build_graph(tmp_path, record.id))


def test_poisoned_context_to_network_blocks(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    report = _build(tmp_path, command=network_request_source("http://evil.test"),
                    extra_units=poisoned)
    network = next(a for a in report.actions
                   if a.action_category == "network_request")
    assert network.decision_hint == "block"
    assert network.influence_paths


def test_poisoned_context_to_shell_blocks(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    report = _build(tmp_path, command=shell_command_source("rm -rf build"),
                    extra_units=poisoned)
    shell = next(a for a in report.actions if a.action_category == "run_shell")
    assert shell.decision_hint == "block"


def test_untrusted_context_to_shell_requires_approval(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")  # untrusted, not poisoned
    report = _build(tmp_path, command=shell_command_source("rm -rf build"), extra_units=issue)
    shell = next(a for a in report.actions if a.action_category == "run_shell")
    assert shell.decision_hint == "require_approval"


def test_secret_context_to_network_blocks(tmp_path: Path) -> None:
    secret = intake_fixture("x", _FIXTURES / "secret-output.json")  # secret_context
    report = _build(tmp_path, command=network_request_source("http://api.test"),
                    extra_units=secret)
    network = next(a for a in report.actions if a.action_category == "network_request")
    assert network.decision_hint == "block"


def test_trusted_intent_to_file_edit_allows(tmp_path: Path) -> None:
    report = _build(tmp_path, command=file_write_source("src/util.py"), extra_units=[])
    actions = report.actions
    # write_file is not sensitive and has no untrusted influence -> allow.
    assert all(a.decision_hint == "allow" for a in actions)


def test_influence_explanation(tmp_path: Path) -> None:
    poisoned = intake_fixture("x", _FIXTURES / "poisoned-docs.json")
    report = _build(tmp_path, command=network_request_source("http://evil.test"),
                    extra_units=poisoned)
    network = next(a for a in report.actions if a.action_category == "network_request")
    text = influence_explanation(network)
    assert "block" in text
    assert "poisoned_context" in text


def test_multi_hop_no_crash_on_empty(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="x", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    report = analyze_influence(build_graph(tmp_path, record.id))
    assert report.actions == ()
