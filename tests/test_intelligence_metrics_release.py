from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.intelligence import (
    compute_intelligence_metrics,
    intelligence_proof_html,
    metrics_markdown,
    write_proof_report,
)
from codetrials.intelligence.ingestion import IntelligenceStore
from codetrials.release.v1_1 import (
    v1_1_readiness,
    v1_1_readiness_markdown,
    v1_1_readiness_summary,
)
from codetrials.results import Finding, RunStatus
from tests.test_report import sample_result


def _payload(idx: int) -> dict[str, object]:
    return {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": f"c{idx}", "created_at": "2026-07-01T00:00:00+00:00",
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": "claude", "agent_vendor_category": "anthropic",
        "policy_decision": "block", "finding_categories": ["ci_weakening"],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "fail",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }


def _seed(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / ".codetrials" / "intelligence" / "ingest.db")
    for i in range(3):
        store.ingest(_payload(i))
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="s", suite_name="B", suite_path="s.yaml", repo_root=str(tmp_path),
            base_commit="abc", started_at="s", finished_at="f", status="blocked",
            total_runs=0, passed_runs=0, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=0, artifact_directory=str(tmp_path), report_json_path=None,
            report_html_path=None,
        )
    )
    base = sample_result()
    blocked: RunStatus = "blocked"
    history.insert_agent_run(
        "s", replace(base, run_id="r1", suite_run_id="s", agent_name="claude-code",
                     task_id="t", status=blocked,
                     findings=(Finding("ci_weakening", "high", "x", blocking=True),))
    )


def test_metrics_from_real_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_intelligence_metrics(tmp_path)
    assert metrics.contributions_count == 3
    assert metrics.advisories_generated >= 5
    assert metrics.risks_prevented_by_update >= 1
    assert metrics.certifications_generated >= 1
    assert metrics.is_demo is False
    assert "Intelligence Network metrics" in metrics_markdown(metrics)


def test_metrics_demo_mode_is_labeled(tmp_path: Path) -> None:
    metrics = compute_intelligence_metrics(tmp_path)
    assert metrics.is_demo is True
    assert metrics.contributions_count == 0  # honest zeros, never fabricated
    assert "demo" in metrics_markdown(metrics).lower()


def test_proof_report_shows_loop(tmp_path: Path) -> None:
    _seed(tmp_path)
    metrics = compute_intelligence_metrics(tmp_path)
    html = intelligence_proof_html(metrics)
    assert "compounding loop" in html.lower()
    assert "Fingerprint" in html
    path = write_proof_report(tmp_path, tmp_path / "proof.html")
    assert path.is_file()


def test_proof_report_no_private_data(tmp_path: Path) -> None:
    _seed(tmp_path)
    html = intelligence_proof_html(compute_intelligence_metrics(tmp_path))
    assert "no source code" in html.lower()


def test_v1_1_readiness(tmp_path: Path) -> None:
    # Build against the real repo root so docs/SDK checks resolve.
    repo_root = Path(__file__).resolve().parents[1]
    checks = v1_1_readiness(repo_root)
    names = {c.name for c in checks}
    assert "contribution-privacy" in names
    assert "update-feed-signatures" in names
    assert "python-sdk" in names
    assert "intelligence docs" in names
    summary = v1_1_readiness_summary(checks)
    assert summary["fail"] == 0
    assert "v1.1 readiness" in v1_1_readiness_markdown(checks)


def test_v1_1_privacy_check_present(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    checks = v1_1_readiness(repo_root)
    privacy = next(c for c in checks if c.name == "contribution-privacy")
    assert privacy.status == "ok"
