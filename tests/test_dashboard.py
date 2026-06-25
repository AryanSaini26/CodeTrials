# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.approvals import ApprovalStore
from codetrials.dashboard import create_dashboard
from codetrials.db import RunRepository
from codetrials.db.models import RuntimeActionRecord, RuntimeDecisionRecord, SuiteRunRecord
from codetrials.runtime import create_runtime_session_record, utc_now
from codetrials.runtime.staging import stage_file_write
from codetrials.trace import TraceRecorder


def test_dashboard_lists_runs_and_rejects_path_escape(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-demo", suite_name="Demo", suite_path="suite.yaml",
            repo_root=str(tmp_path), base_commit="abc", started_at="now",
            finished_at="later", status="passed", total_runs=1, passed_runs=1,
            failed_runs=0, blocked_runs=0, error_runs=0, average_score=99,
            artifact_directory=str(tmp_path / ".codetrials/runs/suite-demo"),
            report_json_path=None, report_html_path=None,
        )
    )
    client = TestClient(create_dashboard(tmp_path))

    response = client.get("/")
    missing = client.get("/artifacts/%2E%2E/secret.txt")

    assert response.status_code == 200
    assert "Demo" in response.text
    assert missing.status_code == 404


def test_cost_and_regression_pages_render(tmp_path: Path) -> None:
    from dataclasses import replace

    from codetrials.results import RunStatus
    from tests.test_report import sample_result

    history = RunRepository(tmp_path)

    def _suite(suite_id: str, started: str) -> None:
        history.insert_suite_run(
            SuiteRunRecord(
                id=suite_id, suite_name="Bench", suite_path="suite.yaml",
                repo_root=str(tmp_path), base_commit="abc", started_at=started,
                finished_at="later", status="passed", total_runs=1, passed_runs=1,
                failed_runs=0, blocked_runs=0, error_runs=0, average_score=90,
                artifact_directory=str(tmp_path / ".codetrials/runs" / suite_id),
                report_json_path=None, report_html_path=None,
            )
        )

    def _run(suite_id: str, task: str, status: RunStatus, cost: float | None) -> None:
        base = sample_result()
        history.insert_agent_run(
            suite_id,
            replace(
                base, run_id=f"{suite_id}-{task}", suite_run_id=suite_id,
                agent_name="claude", task_id=task, status=status,
                estimated_cost_usd=cost, cost_available=cost is not None,
            ),
        )

    _suite("base", "2026-01-01T00:00:00")
    _suite("cand", "2026-02-01T00:00:00")
    _run("base", "t1", "passed", 0.05)
    _run("cand", "t1", "failed", 0.05)
    client = TestClient(create_dashboard(tmp_path))

    cost_page = client.get("/runs/cand/cost")
    regression_page = client.get("/runs/cand/regression")

    assert cost_page.status_code == 200
    assert "Cost" in cost_page.text
    assert regression_page.status_code == 200
    assert "regression" in regression_page.text.lower()


def test_org_dashboard_page(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-org", suite_name="Org", suite_path="suite.yaml",
            repo_root=str(tmp_path), base_commit="abc", started_at="now",
            finished_at="later", status="passed", total_runs=0, passed_runs=0,
            failed_runs=0, blocked_runs=0, error_runs=0, average_score=0,
            artifact_directory=str(tmp_path / ".codetrials/runs/suite-org"),
            report_json_path=None, report_html_path=None,
        )
    )
    response = TestClient(create_dashboard(tmp_path)).get("/org")
    assert response.status_code == 200
    assert "Agent adoption" in response.text


def test_work_item_dashboard_page(tmp_path: Path) -> None:
    from codetrials.ingest import IngestStore, ingest_local_diff

    diff_file = tmp_path / "change.patch"
    diff_file.write_text(
        "diff --git a/src/app.py b/src/app.py\n--- a/src/app.py\n+++ b/src/app.py\n"
        "@@ -1 +1,2 @@\n x = 1\n+y = 2\n",
        encoding="utf-8",
    )
    store = IngestStore(tmp_path)
    item = ingest_local_diff(store, diff_path=diff_file, agent_name="claude-tag")

    client = TestClient(create_dashboard(tmp_path))
    index = client.get("/work-items")
    detail = client.get(f"/work-items/{item.id}")
    assert index.status_code == 200
    assert item.id in index.text
    assert detail.status_code == 200
    assert "Activity timeline" in detail.text
    assert "src/app.py" in detail.text


def test_agent_page_shows_timeline_with_contained_artifact_links(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _insert_suite(history, tmp_path)
    run_root = (
        tmp_path
        / ".codetrials/runs/suite-demo/agents/fake/fix/attempt-1"
    )
    command_root = run_root / "commands"
    command_root.mkdir(parents=True)
    (command_root / "001_agent.stdout.log").write_text("ok\n", encoding="utf-8")
    (command_root / "001_agent.stderr.log").write_text("", encoding="utf-8")
    (command_root / "001_agent.json").write_text("{}\n", encoding="utf-8")
    (run_root / "diff.patch").write_text("diff --git a/a b/a\n", encoding="utf-8")
    outside = tmp_path / "outside.txt"
    outside.write_text("private", encoding="utf-8")
    _write_trace(run_root / "trace.jsonl")
    _insert_agent(history, "run-demo", run_root)
    client = TestClient(create_dashboard(tmp_path))

    response = client.get("/agent-runs/run-demo")
    suite_response = client.get("/runs/suite-demo")

    assert response.status_code == 200
    assert suite_response.status_code == 200
    assert "Agent comparison" in suite_response.text
    assert "Recommended" in suite_response.text
    assert "Reliability" in suite_response.text
    assert "low" in suite_response.text
    assert "Trust profiles" in suite_response.text
    assert "Recommended agent by task type" in suite_response.text
    assert "Execution timeline" in response.text
    assert "command_finished" in response.text
    assert "changed_file" in response.text
    assert "commands/001_agent.stdout.log" in response.text
    assert "/artifacts/suite-demo/agents/fake/fix/attempt-1/diff.patch" in response.text
    assert 'href="../../outside.txt"' not in response.text
    assert "<script>alert(1)</script>" not in response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in response.text

    artifact = client.get(
        "/artifacts/suite-demo/agents/fake/fix/attempt-1/commands/001_agent.stdout.log"
    )
    assert artifact.status_code == 200
    assert artifact.text == "ok\n"
    escaped_link = run_root / "outside-link.txt"
    escaped_link.symlink_to(outside)
    escaped = client.get(
        "/artifacts/suite-demo/agents/fake/fix/attempt-1/outside-link.txt"
    )
    assert escaped.status_code == 404


def test_agent_page_explains_trace_unavailable(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    _insert_suite(history, tmp_path)
    run_root = tmp_path / ".codetrials/runs/suite-demo/old"
    run_root.mkdir(parents=True)
    _insert_agent(history, "run-old", run_root)

    response = TestClient(create_dashboard(tmp_path)).get("/agent-runs/run-old")

    assert response.status_code == 200
    assert "may predate v0.3 tracing" in response.text


def test_runtime_session_dashboard_page(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    session = create_runtime_session_record(
        agent_name="codex",
        raw_intent="Fix auth without touching payments",
        repo_id=str(tmp_path),
    )
    history.insert_runtime_session(session)
    history.insert_runtime_action(
        RuntimeActionRecord(
            id="action-1",
            session_id=session.id,
            sequence_number=1,
            action_type="write_file",
            proposed_payload_json='{"path":"src/auth/session.py"}',
            normalized_payload_json='{"path":"src/auth/session.py"}',
            risk_score=0.25,
            status="proposed",
            created_at=utc_now(),
        )
    )
    history.insert_runtime_decision(
        RuntimeDecisionRecord(
            id="decision-1",
            action_id="action-1",
            decision="allow",
            reason_code="runtime.intent.in_scope",
            policy_rules_json='["allow-auth"]',
            explanation="<script>alert(1)</script>",
            created_at=utc_now(),
        )
    )
    stage_file_write(
        history,
        session_id=session.id,
        file_path="src/auth/session.py",
        content="print('<script>alert(1)</script>')\n",
    )
    approval = ApprovalStore(tmp_path).create(
        agent="codex",
        source="runtime",
        risk_findings="Review <script>alert(1)</script>",
        policy_rule="runtime.policy.review_auth",
        recommended_decision="require_approval",
        runtime_session_id=session.id,
        runtime_action_id="action-1",
        action_summary="write_file src/auth/session.py",
        risk_score=0.75,
    )

    client = TestClient(create_dashboard(tmp_path))
    index = client.get("/")
    sessions = client.get("/runtime/sessions")
    detail = client.get(f"/runtime/sessions/{session.id}")

    assert index.status_code == 200
    assert "Runtime sessions" in index.text
    assert sessions.status_code == 200
    assert session.id in sessions.text
    assert detail.status_code == 200
    assert "Runtime action timeline" in detail.text
    assert "Runtime approvals" in detail.text
    assert approval.id in detail.text
    assert "Staged actions" in detail.text
    assert "write_file" in detail.text
    assert "runtime.policy.review_auth" in detail.text
    assert "runtime.intent.in_scope" in detail.text
    assert "src/auth/session.py" in detail.text
    assert "<script>alert(1)</script>" not in detail.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in detail.text


def _insert_suite(history: RunRepository, root: Path) -> None:
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-demo",
            suite_name="Demo",
            suite_path="suite.yaml",
            repo_root=str(root),
            base_commit="abc",
            started_at="now",
            finished_at="later",
            status="passed",
            total_runs=1,
            passed_runs=1,
            failed_runs=0,
            blocked_runs=0,
            error_runs=0,
            average_score=99,
            artifact_directory=str(root / ".codetrials/runs/suite-demo"),
            report_json_path=None,
            report_html_path=None,
        )
    )


def _insert_agent(history: RunRepository, run_id: str, run_root: Path) -> None:
    with history.connect() as connection:
        connection.execute(
            """INSERT INTO agent_runs (
                id, suite_run_id, run_id, agent_name, task_id, task_title, attempt,
                status, grade, final_score, risk_penalty, duration_ms, base_commit,
                artifact_directory, worktree_path, error, estimated_cost_usd, cost_available
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                "suite-demo",
                run_id,
                "fake",
                "fix",
                "Fix",
                1,
                "passed",
                "A",
                99,
                0,
                100,
                "abc",
                str(run_root),
                None,
                None,
                None,
                0,
            ),
        )


def _write_trace(path: Path) -> None:
    with TraceRecorder(
        path,
        run_id="run-demo",
        suite_run_id="suite-demo",
        agent_name="fake",
        task_id="fix",
        attempt=1,
    ) as recorder:
        recorder.emit("session_started")
        recorder.emit(
            "command_finished",
            duration_ms=50,
            data={
                "exit_code": 0,
                "phase": "agent",
                "stdout_path": "commands/001_agent.stdout.log",
                "stderr_path": "commands/001_agent.stderr.log",
                "metadata_path": "commands/001_agent.json",
                "succeeded": True,
            },
        )
        recorder.emit(
            "diff_captured",
            data={
                "files_changed": 1,
                "lines_added": 2,
                "lines_deleted": 1,
                "patch_path": "diff.patch",
            },
        )
        recorder.emit(
            "changed_file", data={"change_type": "modified", "path": "src/a.py"}
        )
        recorder.emit(
            "finding",
            severity="warning",
            message="<script>alert(1)</script>",
            data={"category": "large_change", "blocking": False},
        )
        recorder.emit(
            "artifact_registered",
            data={"kind": "invalid", "path": "../../outside.txt"},
        )
        recorder.emit(
            "score_calculated", data={"final_score": 99, "grade": "A"}
        )
        recorder.emit("session_finished", data={"status": "passed"})
