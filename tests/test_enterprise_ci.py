# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 10: GitHub Actions CI adapter."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.enterprise.ci import (
    evaluate_run,
    evaluate_runs,
    ingest_runs,
    normalize_ingested,
    normalize_run,
)
from codetrials.enterprise.common import find_forbidden_keys

_FIXTURE = (Path(__file__).resolve().parents[1]
            / "fixtures/enterprise/ci/github-actions-runs.json")


def _fixture() -> dict[str, object]:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def test_ingest_and_normalize_counts() -> None:
    ingested = ingest_runs(_fixture())
    assert ingested["run_count"] == 5
    normalized = normalize_ingested(ingested)
    assert normalized["agent_run_count"] >= 3


def test_success_run_allowed() -> None:
    run = normalize_run(_fixture()["runs"][0])
    result = evaluate_run(run)
    assert result["decision"] == "gateway_allow"


def test_failure_run_warns() -> None:
    run = normalize_run(_fixture()["runs"][1])
    result = evaluate_run(run)
    assert result["decision"] == "gateway_warn"


def test_agent_deploy_requires_approval() -> None:
    run = normalize_run(_fixture()["runs"][2])
    result = evaluate_run(run)
    assert result["decision"] == "gateway_require_approval"
    assert result["workflow_bucket"] == "deployment"


def test_suspicious_ci_edit_requires_approval() -> None:
    run = normalize_run(_fixture()["runs"][3])
    result = evaluate_run(run)
    assert result["suspicious_ci_edit"] is True
    assert result["decision"] == "gateway_require_approval"


def test_unknown_run_insufficient_context() -> None:
    run = normalize_run(_fixture()["runs"][4])
    result = evaluate_run(run)
    assert result["decision"] == "gateway_insufficient_context"


def test_evaluate_runs_aggregate_and_privacy() -> None:
    evaluation = evaluate_runs(ingest_runs(_fixture()))
    assert evaluation["run_count"] == 5
    assert evaluation["worst_decision"] in {"gateway_require_approval", "gateway_warn"}
    assert evaluation["suspicious_ci_edits"] >= 1
    assert find_forbidden_keys(evaluation) == []
