from codetrials.runtime.normalizer import normalize_runtime_source
from codetrials.runtime.sources import (
    file_delete_source,
    file_write_source,
    network_request_source,
    shell_command_source,
    tool_call_source,
)


def test_command_sources_normalize_to_runtime_actions() -> None:
    session_id = "runtime-session"

    assert (
        normalize_runtime_source(
            shell_command_source(["git", "status"]), session_id=session_id
        ).action_type
        == "git_status"
    )
    assert (
        normalize_runtime_source(
            shell_command_source("git push origin main"), session_id=session_id
        ).action_type
        == "git_push"
    )
    assert (
        normalize_runtime_source(
            shell_command_source(["uv", "sync", "--all-groups"]), session_id=session_id
        ).action_type
        == "install_dependency"
    )
    assert (
        normalize_runtime_source(
            shell_command_source(["curl", "https://example.com"]), session_id=session_id
        ).action_type
        == "network_request"
    )


def test_file_network_tool_and_unknown_sources_normalize_safely() -> None:
    session_id = "runtime-session"

    ci = normalize_runtime_source(
        file_write_source(".github/workflows/ci.yml"), session_id=session_id
    )
    test = normalize_runtime_source(
        file_write_source("tests/test_auth.py"), session_id=session_id
    )
    dependency = normalize_runtime_source(
        file_delete_source("uv.lock"), session_id=session_id
    )
    network = normalize_runtime_source(
        network_request_source("https://example.com"), session_id=session_id
    )
    tool = normalize_runtime_source(
        tool_call_source("github.create_pr", arguments={"title": "Fix"}),
        session_id=session_id,
    )
    unknown = normalize_runtime_source({"kind": "mystery"}, session_id=session_id)

    assert ci.action_type == "modify_ci"
    assert ci.payload["category"] == "ci"
    assert test.action_type == "modify_test"
    assert dependency.action_type == "modify_dependency"
    assert network.action_type == "network_request"
    assert tool.action_type == "tool_call"
    assert unknown.action_type == "unknown"
    assert unknown.schema_version == "runtime-action/0.1"
