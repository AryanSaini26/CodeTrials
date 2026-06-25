import sys
from pathlib import Path

import pytest
import yaml
from click import unstyle
from typer.testing import CliRunner

from codetrials.approvals import ApprovalStore
from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import RuntimeActionRecord, RuntimeDecisionRecord, SuiteRunRecord
from codetrials.runtime import utc_now
from tests.git_helpers import create_repository, git

FIXTURES = Path(__file__).parent / "fixtures"
runner = CliRunner()


def test_help_lists_validate_command() -> None:
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "validate" in result.stdout

    run_help = runner.invoke(app, ["run", "--help"])
    assert run_help.exit_code == 0
    help_text = unstyle(run_help.stdout)
    assert "--trace" in help_text
    assert "--no-trace" in help_text


def test_validate_accepts_valid_suite() -> None:
    result = runner.invoke(app, ["validate", str(FIXTURES / "valid-suite.yaml")])

    assert result.exit_code == 0
    assert "Suite is valid" in result.stdout
    assert "validation-fixture" in result.stdout


def test_validate_rejects_invalid_suite(tmp_path: Path) -> None:
    suite_path = tmp_path / "invalid.yaml"
    suite_path.write_text("version: '0.1'\nname: broken\n", encoding="utf-8")

    result = runner.invoke(app, ["validate", str(suite_path)])

    assert result.exit_code == 2
    assert "Invalid suite" in result.stderr


def test_run_executes_suite_and_prints_report(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    (root / "agent.py").write_text(
        "from pathlib import Path\nPath('tracked.txt').write_text('fixed\\n')\n",
        encoding="utf-8",
    )
    git(root, "add", ".")
    git(root, "commit", "-m", "agent")
    suite_path = tmp_path / "suite.yaml"
    suite_path.write_text(
        yaml.safe_dump(
            {
                "version": "0.1",
                "name": "cli-integration",
                "repo": {"path": str(root)},
                "agents": [
                    {
                        "name": "good",
                        "command_template": [sys.executable, "agent.py", "{task_file}"],
                    }
                ],
                "tasks": [
                    {
                        "id": "fix",
                        "title": "Fix file",
                        "prompt": "Fix it",
                        "verify": [
                            {
                                "name": "check",
                                "command": [
                                    sys.executable,
                                    "-c",
                                    "from pathlib import Path; "
                                    "assert Path('tracked.txt').read_text() == 'fixed\\n'",
                                ],
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["run", str(suite_path)])

    assert result.exit_code == 0
    assert "cli-integration" in result.stdout
    assert "passed" in result.stdout
    assert any(root.glob(".codetrials/runs/*/agents/*/*/attempt-*/report.html"))
    assert any(root.glob(".codetrials/runs/*/agents/*/*/attempt-*/trace.jsonl"))


def test_list_and_show_read_sqlite_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    history = RunRepository(root)
    record = SuiteRunRecord(
        id="suite-demo",
        suite_name="Demo",
        suite_path="suite.yaml",
        repo_root=str(root),
        base_commit="abc",
        started_at="2026-01-01T00:00:00+00:00",
        finished_at="2026-01-01T00:01:00+00:00",
        status="passed",
        total_runs=2,
        passed_runs=2,
        failed_runs=0,
        blocked_runs=0,
        error_runs=0,
        average_score=95,
        artifact_directory=str(root / ".codetrials/runs/suite-demo"),
        report_json_path="suite-report.json",
        report_html_path="suite-report.html",
    )
    history.insert_suite_run(record)
    monkeypatch.chdir(root)

    listed = runner.invoke(app, ["list", "runs"])
    shown = runner.invoke(app, ["show", "latest"])

    assert listed.exit_code == 0
    assert "suite-demo" in listed.stdout
    assert shown.exit_code == 0
    assert "Average score: 95.00" in shown.stdout


def test_runtime_session_cli_creates_lists_shows_and_closes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    initialized = runner.invoke(app, ["runtime", "init"])
    created = runner.invoke(
        app,
        [
            "runtime",
            "session",
            "create",
            "--agent",
            "claude-code",
            "--intent",
            "Fix auth bug without changing CI",
            "--requester",
            "Aryan",
        ],
    )

    assert initialized.exit_code == 0
    assert created.exit_code == 0
    session_id = created.stdout.strip().split()[-1]
    history = RunRepository(root)
    session = history.get_runtime_session(session_id)
    assert session is not None
    history.insert_runtime_action(
        RuntimeActionRecord(
            id="action-1",
            session_id=session.id,
            sequence_number=1,
            action_type="write_file",
            proposed_payload_json="{}",
            normalized_payload_json="{}",
            risk_score=0.1,
            status="proposed",
            created_at=utc_now(),
        )
    )
    history.insert_runtime_decision(
        RuntimeDecisionRecord(
            id="decision-1",
            action_id="action-1",
            decision="allow",
            reason_code="demo.allow",
            policy_rules_json="[]",
            explanation="demo",
            created_at=utc_now(),
        )
    )

    listed = runner.invoke(app, ["runtime", "session", "list"])
    shown = runner.invoke(app, ["runtime", "session", "show", session.id])
    closed = runner.invoke(app, ["runtime", "session", "close", session.id])

    assert listed.exit_code == 0
    assert session.id in listed.stdout
    assert shown.exit_code == 0
    assert "write_file" in shown.stdout
    assert "demo.allow" in shown.stdout
    assert closed.exit_code == 0
    closed_session = RunRepository(root).get_runtime_session(session.id)
    assert closed_session is not None
    assert closed_session.status == "closed"


def test_runtime_proxy_cli_start_status_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    started = runner.invoke(app, ["runtime", "proxy", "start", "--mode", "enforce"])
    status = runner.invoke(app, ["runtime", "proxy", "status"])
    stopped = runner.invoke(app, ["runtime", "proxy", "stop"])
    stopped_status = runner.invoke(app, ["runtime", "proxy", "status"])

    assert started.exit_code == 0
    assert "enforce" in started.stdout
    assert status.exit_code == 0
    assert "running" in status.stdout
    assert "mode=enforce" in status.stdout
    assert stopped.exit_code == 0
    assert stopped_status.exit_code == 0
    assert "stopped" in stopped_status.stdout


def test_intent_and_runtime_budget_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    intent_file = root / "intent.json"

    created_intent = runner.invoke(
        app,
        [
            "intent",
            "create",
            "--raw",
            "Fix auth token expiry without changing CI or dependencies",
            "--repo",
            str(root),
            "--out",
            str(intent_file),
        ],
    )
    explained = runner.invoke(app, ["intent", "explain", str(intent_file)])
    created_session = runner.invoke(
        app,
        [
            "runtime",
            "session",
            "create",
            "--agent",
            "codex",
            "--intent-file",
            str(intent_file),
        ],
    )
    assert created_intent.exit_code == 0
    assert explained.exit_code == 0
    assert "auth" in explained.stdout
    assert "ci" in explained.stdout
    assert created_session.exit_code == 0

    session_id = created_session.stdout.strip().split()[-1]
    budget = runner.invoke(app, ["runtime", "budget", "explain", session_id])
    assert budget.exit_code == 0
    assert "Budget is within limits" in budget.stdout


def test_runtime_policy_validate_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    policy = root / "runtime-policy.yaml"
    policy.write_text(
        "runtime_policy:\n"
        "  rules:\n"
        "    - id: block-ci\n"
        '      when: action.type == "modify_ci"\n'
        "      decision: block\n",
        encoding="utf-8",
    )

    validated = runner.invoke(app, ["runtime", "policy", "validate", str(policy)])
    started = runner.invoke(
        app, ["runtime", "proxy", "start", "--mode", "enforce", "--policy", str(policy)]
    )
    status = runner.invoke(app, ["runtime", "proxy", "status"])

    assert validated.exit_code == 0
    assert "1 rule" in validated.stdout
    assert started.exit_code == 0
    assert status.exit_code == 0
    assert "Policy:" in status.stdout
    assert ".yaml" in status.stdout


def test_runtime_approvals_cli_lists_shows_and_resolves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    created_session = runner.invoke(
        app,
        [
            "runtime",
            "session",
            "create",
            "--agent",
            "codex",
            "--intent",
            "Review risky test edit",
        ],
    )
    assert created_session.exit_code == 0
    session_id = created_session.stdout.strip().split()[-1]
    approval = ApprovalStore(root).create(
        agent="codex",
        source="runtime",
        risk_findings="Review required",
        policy_rule="runtime.policy.review_tests",
        recommended_decision="require_approval",
        runtime_session_id=session_id,
        runtime_action_id="action-1",
        action_summary="modify_test tests/test_auth.py",
        risk_score=0.75,
    )

    listed = runner.invoke(app, ["runtime", "approvals", "list", "--pending"])
    shown = runner.invoke(app, ["runtime", "approvals", "show", approval.id])
    approved = runner.invoke(
        app,
        ["runtime", "approvals", "approve", approval.id, "--reason", "Reviewed locally"],
    )
    final = ApprovalStore(root).get(approval.id)

    assert listed.exit_code == 0
    assert approval.id in listed.stdout
    assert shown.exit_code == 0
    assert "modify_test tests/test_auth.py" in shown.stdout
    assert "runtime.policy.review_tests" in shown.stdout
    assert "0.75" in shown.stdout
    assert approved.exit_code == 0
    assert "approved" in approved.stdout
    assert final is not None
    assert final.status == "approved"
    assert final.reason == "Reviewed locally"


def test_runtime_gateway_cli_validates_blocks_and_replays(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    tools_file = root / "tools.yaml"
    tools_file.write_text(
        yaml.safe_dump(
            {
                "tools": [
                    {
                        "name": "safe.echo",
                        "protocol": "http",
                        "url": "http://127.0.0.1:9/tool",
                    },
                    {
                        "name": "danger.delete",
                        "protocol": "http",
                        "url": "http://127.0.0.1:9/tool",
                    },
                ],
                "policy": {
                    "default": "block",
                    "allow": ["safe.echo"],
                    "block": ["danger.delete"],
                },
            }
        ),
        encoding="utf-8",
    )

    validated = runner.invoke(app, ["runtime", "gateway", "validate", str(tools_file)])
    blocked = runner.invoke(
        app,
        [
            "runtime",
            "gateway",
            "http",
            str(tools_file),
            "danger.delete",
            "--payload",
            '{"path":"README.md"}',
            "--session",
            "gateway-cli",
        ],
    )
    replayed = runner.invoke(app, ["runtime", "gateway", "replay", "gateway-cli"])

    assert validated.exit_code == 0
    assert "2 tool" in validated.stdout
    assert blocked.exit_code == 1
    assert "blocked" in blocked.stdout
    assert replayed.exit_code == 0
    assert "danger.delete" in replayed.stdout
    assert "block" in replayed.stdout


def test_stage_cli_write_approve_commit_and_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    target = root / "README.md"
    target.write_text("before\n", encoding="utf-8")
    created_session = runner.invoke(
        app,
        [
            "runtime",
            "session",
            "create",
            "--agent",
            "codex",
            "--intent",
            "Fix docs",
        ],
    )
    assert created_session.exit_code == 0
    session_id = created_session.stdout.strip().split()[-1]

    staged = runner.invoke(
        app,
        [
            "stage",
            "file-write",
            session_id,
            "README.md",
            "--content",
            "after\n",
        ],
    )
    assert staged.exit_code == 0
    stage_id = staged.stdout.strip().split()[-1]
    listed = runner.invoke(app, ["stage", "list", session_id])
    shown = runner.invoke(app, ["stage", "show", stage_id])
    approved = runner.invoke(app, ["stage", "approve", stage_id])
    committed = runner.invoke(app, ["stage", "commit", session_id])
    rolled_back = runner.invoke(app, ["stage", "rollback", session_id])

    assert listed.exit_code == 0
    assert stage_id in listed.stdout
    assert shown.exit_code == 0
    assert "+after" in shown.stdout
    assert approved.exit_code == 0
    assert committed.exit_code == 0
    assert "Committed 1" in committed.stdout
    assert rolled_back.exit_code == 0
    assert target.read_text(encoding="utf-8") == "before\n"
