from __future__ import annotations

from pathlib import Path

from codetrials.context_firewall import ContextUnit, save_units
from codetrials.context_firewall.approvals import (
    context_approval_explanation,
    create_context_approvals,
    get_context_approval,
    list_context_approvals,
    resolve_context_approval,
)
from codetrials.context_firewall.intake import intake_fixture, make_context_unit
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, shell_command_source

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "context"


def _session(tmp_path: Path, command: dict[str, object], extra: list[ContextUnit]) -> str:
    history = RunRepository(tmp_path)
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix bug", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    RuntimeProxy(tmp_path, mode="observe").preflight(record.id, command)
    intent = make_context_unit(session_id=record.id, content="Fix bug",
                               context_class="user_prompt")
    save_units(tmp_path, record.id, [intent, *extra])
    return record.id


def test_approval_generated_for_untrusted_shell(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    approvals = create_context_approvals(tmp_path, sid)
    assert approvals
    approval = approvals[0]
    assert approval.action_category == "run_shell"
    assert "untrusted_context" in approval.trust_levels_involved
    assert approval.recommended_reviewer == "security"


def test_approval_includes_influence_reason(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    approval = create_context_approvals(tmp_path, sid)[0]
    text = context_approval_explanation(approval)
    assert "context trust involved" in text
    assert "CODEOWNERS route" in text


def test_no_approval_for_safe_action(tmp_path: Path) -> None:
    sid = _session(tmp_path, file_write_source("src/util.py"), [])
    assert create_context_approvals(tmp_path, sid) == []


def test_approval_lifecycle(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    approval = create_context_approvals(tmp_path, sid)[0]
    assert get_context_approval(tmp_path, approval.approval_id) is not None
    approved = resolve_context_approval(tmp_path, approval.approval_id, "approved")
    assert approved is not None
    assert approved.status == "approved"
    rejected = resolve_context_approval(tmp_path, approval.approval_id, "rejected")
    assert rejected is not None
    assert rejected.status == "rejected"


def test_approval_feeds_feedback(tmp_path: Path) -> None:
    from codetrials.intelligence import feedback_stats

    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    approval = create_context_approvals(tmp_path, sid)[0]
    resolve_context_approval(tmp_path, approval.approval_id, "approved")
    stats = feedback_stats(tmp_path)
    assert stats.get("useful", 0) >= 1


def test_list_approvals(tmp_path: Path) -> None:
    issue = intake_fixture("x", _FIXTURES / "clean-issue.json")
    sid = _session(tmp_path, shell_command_source("rm -rf build"), issue)
    create_context_approvals(tmp_path, sid)
    assert len(list_context_approvals(tmp_path)) >= 1
