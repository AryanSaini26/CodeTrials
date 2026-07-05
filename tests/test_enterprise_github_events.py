# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: GitHub event ingestion and normalization."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.common import find_forbidden_keys
from codetrials.enterprise.github_events import (
    SUPPORTED_EVENT_TYPES,
    build_report,
    ingest_events,
    normalize_event,
    normalize_ingested,
)

_FIXTURE = (Path(__file__).resolve().parents[1]
            / "fixtures/enterprise/github/org-events.json")


def _fixture() -> dict[str, object]:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def test_ingest_covers_all_event_types() -> None:
    record = ingest_events(_fixture())
    assert record["event_count"] == 10
    counts = record["type_counts"]
    for event_type in ("pull_request", "check_suite", "check_run", "issue_comment",
                       "workflow_run", "repository", "installation", "member"):
        assert event_type in counts


def test_pull_request_normalized_without_raw_text() -> None:
    raw = _fixture()["events"][0]
    record = normalize_event(raw)
    assert record["event_type"] == "pull_request"
    assert record["action"] == "opened"
    assert record["actor_type"] == "bot"
    assert record["repo_bucket"] == "internal"
    assert "ai_generated" in record["label_categories"]
    # no raw title/body/branch text
    blob = json.dumps(record)
    assert "retry logic" not in blob.lower()
    assert "agent/claude" not in blob


def test_check_run_conclusion_and_bucket() -> None:
    events = _fixture()["events"]
    check_run = next(e for e in events if e["type"] == "check_run")
    record = normalize_event(check_run)
    assert record["conclusion"] == "success"
    assert record["check_name_bucket"] == "codetrials"


def test_workflow_failure_represented() -> None:
    events = _fixture()["events"]
    wf = next(e for e in events if e["type"] == "workflow_run")
    record = normalize_event(wf)
    assert record["conclusion"] == "failure"


def test_unknown_event_type_handled() -> None:
    record = normalize_event({"type": "deployment_status", "action": "created"})
    assert record["event_type"] == "unknown"


def test_normalize_ingested_counts_bots() -> None:
    normalized = normalize_ingested(ingest_events(_fixture()))
    assert normalized["bot_event_count"] >= 5


def test_report_is_privacy_safe_html() -> None:
    report = build_report(ingest_events(_fixture()))
    assert "<table" in report
    assert "example-org" not in report
    assert "payments-service" not in report


def test_all_records_privacy_safe() -> None:
    record = ingest_events(_fixture())
    assert find_forbidden_keys(record) == []
    assert find_forbidden_keys(normalize_ingested(record)) == []
    assert set(SUPPORTED_EVENT_TYPES)
