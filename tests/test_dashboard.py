# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.dashboard import create_dashboard
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord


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
