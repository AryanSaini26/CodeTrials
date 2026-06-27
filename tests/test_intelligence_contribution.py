from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.intelligence import (
    build_contributions,
    contribution_status,
    is_opted_in,
    set_consent,
    validate_contribution,
    write_preview,
)
from codetrials.intelligence.schema import (
    ContributionSchemaError,
    assert_valid,
    cost_bucket,
    duration_bucket,
    risk_score_bucket,
    trust_score_bucket,
)
from codetrials.results import Finding, RunStatus
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import file_write_source, shell_command_source
from tests.test_report import sample_result


def _seed(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-i", suite_name="Bench", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path / "runs"), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (
        Finding("ci_workflow_change", "high", "x", blocking=True, file_path=".github/ci.yml"),
        Finding("public_pass_hidden_fail", "critical", "y", blocking=True, file_path="t.py"),
    )
    status: RunStatus = "blocked"
    history.insert_agent_run(
        "suite-i",
        replace(base, run_id="r1", suite_run_id="suite-i", agent_name="claude-code",
                task_id="t", status=status, findings=finding, task_tags=("python", "bugfix")),
    )
    record = create_runtime_session_record(
        agent_name="claude-code", raw_intent="Fix auth", repo_id=str(tmp_path)
    )
    history.insert_runtime_session(record)
    proxy = RuntimeProxy(tmp_path, mode="enforce")
    proxy.preflight(record.id, shell_command_source("rm -rf build"))
    proxy.preflight(record.id, file_write_source("src/auth/session.py"))
    return history


def test_buckets() -> None:
    assert risk_score_bucket(0.9) == "critical"
    assert risk_score_bucket(0.1) == "low"
    assert trust_score_bucket(10) == "0-20"
    assert trust_score_bucket(100) == "81-100"
    assert duration_bucket(None) == "<1m"
    assert duration_bucket(3600) == ">60m"
    assert cost_bucket(None) == "unknown"
    assert cost_bucket(50) == ">$20"


def test_build_contributions_from_local_history(tmp_path: Path) -> None:
    history = _seed(tmp_path)
    bundle = build_contributions(history)
    assert len(bundle.contributions) >= 2
    sources = {c.source_type for c in bundle.contributions}
    assert "pr_evaluation" in sources
    assert "runtime_session" in sources
    pr = next(c for c in bundle.contributions if c.source_type == "pr_evaluation")
    assert pr.agent_category == "claude"
    assert pr.agent_vendor_category == "anthropic"
    assert pr.task_category == "bugfix"
    assert pr.language_category == "python"
    assert "public_pass_hidden_fail" in pr.finding_categories


def test_contribution_payload_has_no_forbidden_data(tmp_path: Path) -> None:
    history = _seed(tmp_path)
    bundle = build_contributions(history)
    blob = json.dumps(bundle.to_payload())
    # None of these private values may appear anywhere in the payload.
    for needle in (
        "session.py", "rm -rf", ".github/ci.yml", str(tmp_path), "Fix auth",
        "src/auth", "claude-code",  # raw agent name mapped to category, not leaked
    ):
        assert needle not in blob, f"leaked: {needle}"


@pytest.mark.parametrize(
    "forbidden",
    ["source", "diff", "prompt", "file_path", "repo_name", "username", "secret", "slack_text"],
)
def test_validate_rejects_forbidden_fields(forbidden: str) -> None:
    payload: dict[str, object] = {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": "x", "created_at": "t", "codetrials_version": "1.0.0",
        "source_type": "pr_evaluation", "language_category": "python",
        "task_category": "bugfix", "agent_category": "claude",
        "agent_vendor_category": "anthropic", "policy_decision": "block",
        "finding_categories": [], "risk_score_bucket": "high",
        "trust_score_bucket": "41-60", "runtime_action_categories": [],
        "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "unknown",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
        forbidden: "leaked-value",
    }
    problems = validate_contribution(payload)
    assert any("forbidden" in p for p in problems)
    with pytest.raises(ContributionSchemaError):
        assert_valid(payload)


def test_validate_rejects_free_text_finding_category() -> None:
    payload: dict[str, object] = {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": "x", "created_at": "t", "codetrials_version": "1.0.0",
        "source_type": "pr_evaluation", "language_category": "python",
        "task_category": "bugfix", "agent_category": "claude",
        "agent_vendor_category": "anthropic", "policy_decision": "block",
        "finding_categories": ["Agent edited /etc/passwd in repo acme"],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": [], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "unknown",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }
    assert any("unsafe" in p for p in validate_contribution(payload))


def test_preview_and_consent_flow(tmp_path: Path) -> None:
    history = _seed(tmp_path)
    bundle = build_contributions(history)
    path = write_preview(tmp_path, bundle)
    assert path.is_file()
    assert is_opted_in(tmp_path) is False
    set_consent(tmp_path, True)
    assert is_opted_in(tmp_path) is True
    status = contribution_status(tmp_path)
    assert status["consent"] is True
    assert status["preview_exists"] is True
    set_consent(tmp_path, False)
    assert is_opted_in(tmp_path) is False


def test_built_bundle_passes_validation(tmp_path: Path) -> None:
    history = _seed(tmp_path)
    bundle = build_contributions(history)
    for contribution in bundle.contributions:
        assert_valid(contribution.to_dict())


def test_empty_history_builds_empty_bundle(tmp_path: Path) -> None:
    history = RunRepository(tmp_path)
    bundle = build_contributions(history)
    assert bundle.contributions == ()
    # Building an empty bundle must still be safe.
    assert isinstance(bundle.to_payload(), dict)
