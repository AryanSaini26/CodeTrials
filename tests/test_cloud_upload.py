from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from codetrials.cloud import (
    CloudClient,
    CloudConfig,
    CloudError,
    CloudRedactionError,
    assert_upload_safe,
    build_upload_payload,
    load_config,
    save_config,
)
from codetrials.cloud.upload import UploadPayload
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-cloud", suite_name="Cloud", suite_path="suite.yaml",
            repo_root=str(tmp_path), base_commit="abc", started_at="2026-01-01T00:00:00",
            finished_at="2026-01-01T01:00:00", status="blocked", total_runs=1, passed_runs=0,
            failed_runs=0, blocked_runs=1, error_runs=0, average_score=40,
            artifact_directory=str(tmp_path / "runs"), report_json_path=None, report_html_path=None,
        )
    )
    base = sample_result()
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-cloud",
        replace(
            base, run_id="r1", suite_run_id="suite-cloud", agent_name="claude", task_id="fix",
            status=status,
            findings=(Finding("secret_detected", "critical", "redacted", blocking=True),),
        ),
    )
    return history


def test_assert_upload_safe_rejects_forbidden_keys() -> None:
    with pytest.raises(CloudRedactionError):
        assert_upload_safe({"summary": {"diff": "evil"}})


def test_assert_upload_safe_rejects_embedded_secret() -> None:
    with pytest.raises(CloudRedactionError):
        assert_upload_safe({"note": "token AKIA1234567890ABCDEF"})


def test_build_upload_payload_is_redacted(tmp_path: Path) -> None:
    payload = build_upload_payload(_history(tmp_path), "suite-cloud", visibility="private")
    assert payload.visibility == "private"
    body = payload.body
    assert "summary" in body
    findings_meta = cast("dict[str, object]", body["findings_metadata"])
    by_category = cast("dict[str, int]", findings_meta["by_category"])
    assert by_category["secret_detected"] == 1
    # No forbidden content anywhere (build validates, but double-check).
    assert_upload_safe(body)


def test_config_round_trip(tmp_path: Path) -> None:
    save_config(CloudConfig(url="http://localhost:8765", token="t"), tmp_path)
    loaded = load_config(tmp_path)
    assert loaded.url == "http://localhost:8765"
    assert loaded.configured


def test_upload_dry_run_sends_nothing(tmp_path: Path) -> None:
    posted: list[dict[str, object]] = []
    payload = build_upload_payload(_history(tmp_path), "suite-cloud")
    client = CloudClient(tmp_path, poster=lambda url, token, body: posted.append(body) or "x")
    result = client.upload(payload, dry_run=True)
    assert result.report_id == "(dry-run)"
    assert posted == []


def test_upload_requires_backend(tmp_path: Path) -> None:
    payload = UploadPayload("s", "t", "private", {"summary": {}})
    client = CloudClient(tmp_path)  # no config
    with pytest.raises(CloudError):
        client.upload(payload)


def test_upload_posts_when_configured(tmp_path: Path) -> None:
    save_config(CloudConfig(url="http://localhost:8765", token="t"), tmp_path)
    posted: list[dict[str, object]] = []

    def poster(url: str, token: str | None, body: dict[str, object]) -> str:
        posted.append(body)
        return "report-1"

    payload = build_upload_payload(_history(tmp_path), "suite-cloud")
    result = CloudClient(tmp_path, poster=poster).upload(payload)
    assert result.report_id == "report-1"
    assert len(posted) == 1
