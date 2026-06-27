from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.intelligence import (
    export_anonymized,
    feedback_stats,
    optimize_policy,
    record_label,
)
from codetrials.intelligence.feedback import FeedbackError, load_feedback
from codetrials.intelligence.optimizer import optimization_markdown
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _history_with_allowed_security(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s", suite_name="B", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="passed",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    finding = (Finding("ci_weakening", "high", "x", blocking=False, file_path="ci.yml"),)
    passed: RunStatus = "passed"
    history.insert_agent_run(
        "s", replace(base, run_id="r1", suite_run_id="s", agent_name="claude-code",
                     task_id="t", status=passed, findings=finding)
    )
    return history


# --- Feedback -------------------------------------------------------------

def test_record_label_and_stats(tmp_path: Path) -> None:
    record_label(tmp_path, "finding-1", "false_positive", category="ci_weakening")
    record_label(tmp_path, "finding-2", "true_positive", category="secret_detected")
    stats = feedback_stats(tmp_path)
    assert stats["false_positive"] == 1
    assert stats["true_positive"] == 1
    assert len(load_feedback(tmp_path)) == 2


def test_record_label_rejects_unknown(tmp_path: Path) -> None:
    with pytest.raises(FeedbackError):
        record_label(tmp_path, "x", "maybe")


def test_export_is_anonymized(tmp_path: Path) -> None:
    import json

    record_label(tmp_path, "finding-secret-/etc/passwd", "false_positive",
                 category="ci_weakening")
    payload = export_anonymized(tmp_path)
    blob = json.dumps(payload)
    # Only aggregate counts: the target id (with a path) must not leak.
    assert "/etc/passwd" not in blob
    assert "target_id" not in blob
    assert payload["total"] == 1


# --- Optimizer ------------------------------------------------------------

def test_optimize_reduce_approvals_uses_feedback(tmp_path: Path) -> None:
    _history_with_allowed_security(tmp_path)
    record_label(tmp_path, "f1", "false_positive", category="ci_weakening")
    record_label(tmp_path, "f2", "too_noisy", category="ci_weakening")
    optimization = optimize_policy(tmp_path, objective="reduce-approvals")
    assert optimization.objective == "reduce-approvals"
    cats = {r.category for r in optimization.candidate_rules}
    assert "ci_weakening" in cats
    rule = next(r for r in optimization.candidate_rules if r.category == "ci_weakening")
    assert rule.suggested_action == "warn"
    assert optimization.expected_approval_reduction >= 1


def test_optimize_maximize_risk_reduction(tmp_path: Path) -> None:
    _history_with_allowed_security(tmp_path)
    optimization = optimize_policy(tmp_path, objective="maximize-risk-reduction")
    rule = next(r for r in optimization.candidate_rules if r.category == "ci_weakening")
    assert rule.suggested_action == "block"
    assert optimization.expected_risk_change < 0  # risk reduced
    assert "rollout" in optimization_markdown(optimization).lower()


def test_optimizer_does_not_apply(tmp_path: Path) -> None:
    _history_with_allowed_security(tmp_path)
    optimize_policy(tmp_path, objective="maximize-risk-reduction")
    # No policy file should be written by the optimizer.
    assert not (tmp_path / "codetrials.policy.yaml").exists()


def test_optimize_rejects_unknown_objective(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown objective"):
        optimize_policy(tmp_path, objective="be-perfect")


def test_missed_risk_feedback_influences_recommendation(tmp_path: Path) -> None:
    _history_with_allowed_security(tmp_path)
    record_label(tmp_path, "f1", "missed_risk", category="dependency_change")
    optimization = optimize_policy(tmp_path, objective="maximize-risk-reduction")
    cats = {r.category for r in optimization.candidate_rules}
    assert "dependency_change" in cats
