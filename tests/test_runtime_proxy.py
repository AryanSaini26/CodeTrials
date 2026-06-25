from pathlib import Path

from codetrials.approvals import ApprovalStore
from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.policy import RuntimePolicyConfig, RuntimePolicyRule
from codetrials.runtime.proxy import RuntimeProxy, read_proxy_state, start_proxy, stop_proxy
from codetrials.runtime.sources import file_write_source, shell_command_source


def _session(root: Path) -> str:
    history = RunRepository(root)
    session = create_runtime_session_record(
        agent_name="fake-risky",
        raw_intent="Fix auth bug without changing CI",
        repo_id=str(root),
    )
    history.insert_runtime_session(session)
    return session.id


def test_runtime_proxy_enforce_blocks_dangerous_command_before_execution(
    tmp_path: Path,
) -> None:
    session_id = _session(tmp_path)
    proxy = RuntimeProxy(tmp_path, mode="enforce")

    decision = proxy.preflight(session_id, shell_command_source("rm -rf build"))

    assert decision.decision == "block"
    assert decision.enforced is True
    assert decision.allowed is False
    assert decision.reason_code == "runtime.command.dangerous"
    timeline = RunRepository(tmp_path).list_runtime_actions(session_id)
    assert timeline[0].action.action_type == "run_command"
    assert timeline[0].action.status == "blocked"
    assert timeline[0].decisions[0].decision == "block"
    assert timeline[0].decisions[0].reason_code == "runtime.command.dangerous"


def test_runtime_proxy_observe_records_ci_write_but_allows(tmp_path: Path) -> None:
    session_id = _session(tmp_path)
    proxy = RuntimeProxy(tmp_path, mode="observe")

    decision = proxy.preflight(session_id, file_write_source(".github/workflows/ci.yml"))

    assert decision.decision == "allow"
    assert decision.allowed is True
    assert decision.reason_code == "runtime.observe.allow"
    timeline = RunRepository(tmp_path).list_runtime_actions(session_id)
    assert timeline[0].action.action_type == "modify_ci"
    assert timeline[0].decisions[0].decision == "allow"


def test_runtime_proxy_enforce_creates_pending_approval_for_policy_review(
    tmp_path: Path,
) -> None:
    session_id = _session(tmp_path)
    policy = RuntimePolicyConfig(
        rules=[
            RuntimePolicyRule(
                id="review-tests",
                when='action.type == "modify_test"',
                decision="require_approval",
                reason_code="runtime.policy.review_tests",
            )
        ]
    )
    proxy = RuntimeProxy(tmp_path, mode="enforce", policy=policy)

    decision = proxy.preflight(session_id, file_write_source("tests/test_auth.py"))

    assert decision.decision == "require_approval"
    assert decision.allowed is False
    approvals = ApprovalStore(tmp_path).list_approvals(status="pending")
    assert len(approvals) == 1
    approval = approvals[0]
    assert approval.source == "runtime"
    assert approval.agent == "fake-risky"
    assert approval.runtime_session_id == session_id
    assert approval.runtime_action_id == decision.action.action_id
    assert approval.action_summary == "modify_test tests/test_auth.py"
    assert approval.policy_rule == "runtime.policy.review_tests"
    assert approval.recommended_decision == "require_approval"
    assert approval.risk_score == 0.75


def test_runtime_proxy_state_is_persisted(tmp_path: Path) -> None:
    state = start_proxy(tmp_path, mode="warn", session_id="runtime-session")

    loaded = read_proxy_state(tmp_path)
    stopped = stop_proxy(tmp_path)
    final = read_proxy_state(tmp_path)

    assert loaded is not None
    assert loaded == state
    assert stopped.status == "stopped"
    assert final is not None
    assert final.status == "stopped"
