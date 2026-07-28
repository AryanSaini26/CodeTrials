from __future__ import annotations

import sqlite3

import pytest

from codetrials.transactions.protocols import (
    A2ATransactionExtension,
    HttpParticipantAdapter,
    HttpParticipantConfig,
    McpTransactionExtension,
    McpTransactionTask,
)
from codetrials.transactions.protocols.ci import fixture_ci_run
from codetrials.transactions.protocols.deployment import preview_deployment
from codetrials.transactions.protocols.github import preview_github_operation
from codetrials.transactions.protocols.mcp import McpStateHandle, attach_extension
from codetrials.transactions.protocols.messaging import FixtureMessageParticipant
from codetrials.transactions.protocols.object_store import FixtureObjectStore
from codetrials.transactions.protocols.sql import FixtureSqlParticipant


def test_optional_mcp_and_a2a_extensions_preserve_core_payload() -> None:
    extension = McpTransactionExtension(
        transaction_id="transaction-1",
        plan_step_id="step-1",
        idempotency_fingerprint="sha256:fingerprint",
        resource_precondition_hash="sha256:precondition",
        request_kind="prepare",
    )
    core = {"method": "tools/call", "params": {"name": "fixture"}}
    extended = attach_extension(core, extension)
    assert extended["method"] == core["method"]
    assert "_meta" not in core
    handle = McpStateHandle(
        handle="state-1",
        transaction_id="transaction-1",
        step_id="step-1",
        state_version_hash="sha256:version",
        expires_at="2026-08-01T13:00:00Z",
    )
    task = McpTransactionTask(
        task_id="task-1",
        transaction_id="transaction-1",
        step_id="step-1",
        status="working",
        state_handle=handle,
    )
    assert task.state_handle == handle
    a2a = A2ATransactionExtension(
        task_id="a2a-task",
        transaction_id="sub-1",
        transaction_role="sub_transaction",
        parent_transaction_id="parent-1",
        plan_step_id="step-1",
        permit_hash="sha256:permit",
    )
    assert a2a.parent_transaction_id == "parent-1"


def test_http_adapter_is_conditional_idempotent_and_never_redirects() -> None:
    config = HttpParticipantConfig(
        participant_id="http",
        base_url="https://participant.invalid",
        probe_path="/outcome",
        compensation_path="/compensate",
    )
    adapter = HttpParticipantAdapter(config)
    request = adapter.request(
        method="post",
        path="/effects",
        body={"category": "fixture"},
        idempotency_fingerprint="sha256:fingerprint",
        precondition='"v1"',
    )
    assert request.headers["Idempotency-Key"] == "sha256:fingerprint"
    assert request.headers["If-Match"] == '"v1"'
    assert not request.follow_redirects
    assert adapter.probe_request("sha256:fingerprint").method == "GET"
    assert adapter.compensation_request("sha256:fingerprint", '"v2"').method == "POST"
    with pytest.raises(ValueError, match="redirects"):
        HttpParticipantAdapter(config.model_copy(update={"follow_redirects": True}))


def test_github_ci_and_deployment_are_fixture_or_preview_only() -> None:
    github = preview_github_operation(
        "merge_preview",
        base_sha="abc",
        expected_sha="abc",
        arguments={"pr_bucket": "approved"},
    )
    assert github.precondition_passed and not github.applied
    assert fixture_ci_run("sha256:commit").status == "passed"
    deployment = preview_deployment("sha256:env", "sha256:v1", "sha256:v1")
    assert deployment.precondition_passed and not deployment.mutation_applied


def test_sql_object_store_and_messaging_transaction_primitives() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE state (id TEXT PRIMARY KEY, value TEXT, version INTEGER)"
    )
    connection.execute("INSERT INTO state VALUES ('one', 'old', 1)")
    sql = FixtureSqlParticipant(connection)
    assert sql.compare_and_set("state", "one", 1, "new")
    sql.record_effect_and_outbox("fp", "result", "message-1", "payload")
    assert sql.reconcile("fp") == "result"

    objects = FixtureObjectStore()
    first = objects.put("sha256:key", "sha256:value")
    second = objects.put(
        "sha256:key", "sha256:new", expected_etag=first.etag, expected_generation=1
    )
    assert second.generation == 2
    with pytest.raises(ValueError, match="ETag"):
        objects.put("sha256:key", "sha256:bad", expected_etag=first.etag)

    messages = FixtureMessageParticipant()
    assert messages.produce("message-1", "sha256:payload") == messages.produce(
        "message-1", "sha256:payload"
    )
    assert messages.consume_once("message-1")
    assert not messages.consume_once("message-1")
    assert messages.confirm("message-1").delivery_confirmed

