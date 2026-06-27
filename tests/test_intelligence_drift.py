from __future__ import annotations

from pathlib import Path

from codetrials.db import RunRepository
from codetrials.intelligence import (
    build_drift,
    compare_releases,
    detect_releases,
    drift_report_markdown,
    releases_report_markdown,
)
from codetrials.intelligence.ingestion import IntelligenceStore
from codetrials.runtime import create_runtime_session_record
from codetrials.runtime.proxy import RuntimeProxy
from codetrials.runtime.sources import shell_command_source


def _payload(idx: int, *, ci: bool, created: str, agent: str = "claude") -> dict[str, object]:
    findings = ["ci_weakening"] if ci else []
    return {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": f"c{idx}-{created}", "created_at": created,
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": agent, "agent_vendor_category": "anthropic",
        "policy_decision": "block" if ci else "allow", "finding_categories": findings,
        "risk_score_bucket": "high" if ci else "low", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass",
                                 "hidden_tests": "fail" if ci else "pass",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }


def test_drift_requires_min_observations(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    # Only 3 earlier + 3 later -> below the default threshold of 5.
    for i in range(3):
        store.ingest(_payload(i, ci=False, created="2026-01-01"))
    for i in range(3):
        store.ingest(_payload(i + 100, ci=True, created="2026-06-01"))
    assert build_drift(store, min_observations=5) == []


def test_drift_detects_rising_risk(tmp_path: Path) -> None:
    store = IntelligenceStore(tmp_path / "intel.db")
    for i in range(6):
        store.ingest(_payload(i, ci=False, created="2026-01-01"))
    for i in range(6):
        store.ingest(_payload(i + 100, ci=True, created="2026-06-01"))
    drifts = build_drift(store, min_observations=5)
    assert len(drifts) == 1
    drift = drifts[0]
    assert drift.agent_category == "claude"
    assert "ci_weakening_rate" in drift.rising_dimensions
    assert "policy_block_rate" in drift.rising_dimensions
    report = drift_report_markdown(drifts)
    assert "rising risk" in report


def test_drift_no_private_data(tmp_path: Path) -> None:
    import json

    store = IntelligenceStore(tmp_path / "intel.db")
    for i in range(10):
        store.ingest(_payload(i, ci=i % 2 == 0, created=f"2026-0{i % 6 + 1}-01"))
    blob = json.dumps([d.to_dict() for d in build_drift(store, min_observations=2)])
    for needle in ("/", "@", ".py"):
        assert needle not in blob


def _seed_sessions(tmp_path: Path, version: str, count: int) -> RunRepository:
    history = RunRepository(tmp_path)
    for i in range(count):
        record = create_runtime_session_record(
            agent_name="claude-code", raw_intent=f"task {i}", repo_id=str(tmp_path),
            agent_version=version,
        )
        history.insert_runtime_session(record)
        proxy = RuntimeProxy(tmp_path, mode="enforce")
        proxy.preflight(record.id, shell_command_source("rm -rf build"))
    return history


def test_detect_releases(tmp_path: Path) -> None:
    history = _seed_sessions(tmp_path, "1.0", 2)
    # Add a second version.
    for _ in range(2):
        record = create_runtime_session_record(
            agent_name="claude-code", raw_intent="t", repo_id=str(tmp_path), agent_version="2.0"
        )
        history.insert_runtime_session(record)
    releases = detect_releases(history)
    versions = {(r.agent_name, r.version) for r in releases}
    assert ("claude-code", "1.0") in versions
    assert ("claude-code", "2.0") in versions
    assert "claude-code" in releases_report_markdown(releases)


def test_compare_releases_conservative(tmp_path: Path) -> None:
    history = _seed_sessions(tmp_path, "1.0", 1)
    result = compare_releases(history, "claude-code", "1.0", "2.0")
    # New version has no sessions -> insufficient data, low confidence.
    assert result.confidence == "low"
    assert "insufficient data" in result.note.lower()
