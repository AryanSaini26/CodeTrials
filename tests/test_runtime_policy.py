import json
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.intent import create_intent_certificate
from codetrials.runtime.policy import (
    RuntimePolicyConfig,
    RuntimePolicyRule,
    evaluate_runtime_policy,
    load_runtime_policy,
    validate_runtime_policy,
)
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, network_request_source


def _session(root: Path) -> tuple[RunRepository, str]:
    history = RunRepository(root)
    certificate = create_intent_certificate("Fix auth bug", repo=root)
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent=certificate.raw_request,
        repo_id=str(root),
        normalized_intent=json.loads(certificate.to_json()),
    )
    history.insert_runtime_session(session)
    return history, session.id


def test_runtime_policy_loads_valid_rules_and_rejects_bad_expression(tmp_path: Path) -> None:
    policy_file = tmp_path / "runtime-policy.yaml"
    policy_file.write_text(
        "runtime_policy:\n"
        "  rules:\n"
        "    - id: block-ci-edit\n"
        '      when: action.type == "modify_ci" and file.category == "ci"\n'
        "      decision: block\n"
        "      reason_code: runtime.policy.block_ci\n",
        encoding="utf-8",
    )

    policy = load_runtime_policy(policy_file)
    invalid = RuntimePolicyConfig(
        rules=[RuntimePolicyRule(id="bad", when='__import__("os")', decision="block")]
    )

    assert policy.rules[0].id == "block-ci-edit"
    with pytest.raises(ValueError):
        validate_runtime_policy(invalid)


def test_runtime_policy_allows_auth_edit_under_auth_intent(tmp_path: Path) -> None:
    history, session_id = _session(tmp_path)
    session = history.get_runtime_session(session_id)
    assert session is not None
    action = RuntimeProxy(tmp_path).preflight(
        session_id, file_write_source("src/auth/session.py")
    ).action
    policy = RuntimePolicyConfig(
        rules=[
            RuntimePolicyRule(
                id="allow-auth",
                when='"auth" in intent.domains and action.type == "write_file"',
                decision="allow",
            )
        ]
    )

    decision = evaluate_runtime_policy(policy, action=action, session=session)

    assert decision.decision == "allow"
    assert decision.matched_rules == ("allow-auth",)
    assert decision.latency_ms >= 0


def test_runtime_policy_blocks_network_before_execution(tmp_path: Path) -> None:
    _, session_id = _session(tmp_path)
    policy = RuntimePolicyConfig(
        rules=[
            RuntimePolicyRule(
                id="block-network",
                when='action.type == "network_request"',
                decision="block",
                reason_code="runtime.policy.block_network",
            )
        ]
    )

    decision = RuntimeProxy(tmp_path, mode="enforce", policy=policy).preflight(
        session_id, network_request_source("https://example.com")
    )

    assert decision.decision == "block"
    assert decision.reason_code == "runtime.network.blocked"
