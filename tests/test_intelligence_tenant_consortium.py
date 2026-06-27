from __future__ import annotations

import json
from pathlib import Path

import pytest

from codetrials.intelligence import (
    aggregate_consortium,
    build_tenant,
    consortium_report_markdown,
    contribute_consortium,
    create_consortium,
    load_tenant,
    tenant_report_markdown,
)
from codetrials.intelligence.consortium import ConsortiumError
from codetrials.intelligence.ingestion import IntelligenceStore


def _payload(idx: int, finding: str = "ci_weakening", agent: str = "claude") -> dict[str, object]:
    return {
        "schema_version": "1.0", "privacy_level": "anonymous_aggregate",
        "contribution_id": f"c{idx}", "created_at": "2026-07-01T00:00:00+00:00",
        "codetrials_version": "1.0.0", "source_type": "pr_evaluation",
        "language_category": "python", "task_category": "bugfix",
        "agent_category": agent, "agent_vendor_category": "anthropic",
        "policy_decision": "block", "finding_categories": [finding],
        "risk_score_bucket": "high", "trust_score_bucket": "41-60",
        "runtime_action_categories": ["write_file"], "approval_outcome": "not_required",
        "verification_summary": {"public_tests": "pass", "hidden_tests": "fail",
                                 "security_scan": "pass"},
        "duration_bucket": "1-5m", "cost_bucket": "<$1",
    }


def _seed_store(repo_root: Path, n: int) -> None:
    store = IntelligenceStore(repo_root / ".codetrials" / "intelligence" / "ingest.db")
    for i in range(n):
        store.ingest(_payload(i))


# --- Tenant ---------------------------------------------------------------

def test_tenant_build_local_only(tmp_path: Path) -> None:
    _seed_store(tmp_path, 4)
    tenant = build_tenant(tmp_path, local_only=True, min_observations=3)
    assert tenant.local_only is True
    assert len(tenant.fingerprints) == 1
    assert tenant.recommendations
    assert "ctf_ci_weakening" in {r.fingerprint_id for r in tenant.recommendations}


def test_tenant_report_and_reload(tmp_path: Path) -> None:
    _seed_store(tmp_path, 4)
    build_tenant(tmp_path, min_observations=3)
    loaded = load_tenant(tmp_path)
    assert loaded is not None
    report = tenant_report_markdown(loaded)
    assert "local-only" in report.lower()
    assert "No data left this machine" in report


def test_tenant_no_network_no_data_leak(tmp_path: Path) -> None:
    _seed_store(tmp_path, 4)
    tenant = build_tenant(tmp_path, min_observations=3)
    blob = json.dumps(tenant.to_dict())
    assert "http" not in blob
    assert str(tmp_path) not in blob


# --- Consortium -----------------------------------------------------------

def test_consortium_contribute_dry_run(tmp_path: Path) -> None:
    from codetrials.db import RunRepository

    create_consortium(tmp_path, "fintech-agent-safety")
    payload = contribute_consortium(tmp_path, "fintech-agent-safety", RunRepository(tmp_path),
                                    dry_run=True)
    assert "contributions" in payload
    assert "org_hash" in payload
    # Dry-run writes nothing to participants.
    participants = tmp_path / ".codetrials" / "intelligence" / "consortium" \
        / "fintech-agent-safety" / "participants"
    assert not list(participants.glob("*.json"))


def test_consortium_contribute_requires_create(tmp_path: Path) -> None:
    from codetrials.db import RunRepository

    with pytest.raises(ConsortiumError):
        contribute_consortium(tmp_path, "missing", RunRepository(tmp_path))


def test_consortium_min_cohort_enforced(tmp_path: Path) -> None:
    create_consortium(tmp_path, "c", min_cohort=5)
    participants = tmp_path / ".codetrials" / "intelligence" / "consortium" / "c" / "participants"
    # Only 2 participant fixtures -> below the min cohort.
    for org in ("orgA", "orgB"):
        (participants / f"{org}.json").write_text(
            json.dumps({"org_hash": org, "contributions": [_payload(0)]}), encoding="utf-8"
        )
    with pytest.raises(ConsortiumError, match="cohort too small"):
        aggregate_consortium(tmp_path, "c", min_cohort=5)


def test_consortium_aggregate_and_report(tmp_path: Path) -> None:
    create_consortium(tmp_path, "c", min_cohort=3)
    participants = tmp_path / ".codetrials" / "intelligence" / "consortium" / "c" / "participants"
    for i, org in enumerate(("orgA", "orgB", "orgC")):
        (participants / f"{org}.json").write_text(
            json.dumps({"org_hash": org, "contributions": [_payload(i)]}), encoding="utf-8"
        )
    aggregate = aggregate_consortium(tmp_path, "c", min_cohort=3)
    assert aggregate.participants == 3
    assert aggregate.total_contributions == 3
    assert aggregate.finding_category_counts["ci_weakening"] == 3
    report = consortium_report_markdown(aggregate)
    assert "aggregate-only" in report.lower()
    assert "no company names" in report.lower()


def test_consortium_report_only_buckets(tmp_path: Path) -> None:
    create_consortium(tmp_path, "c", min_cohort=2)
    participants = tmp_path / ".codetrials" / "intelligence" / "consortium" / "c" / "participants"
    for org in ("orgA", "orgB"):
        (participants / f"{org}.json").write_text(
            json.dumps({"org_hash": org, "contributions": [_payload(0)]}), encoding="utf-8"
        )
    report = consortium_report_markdown(aggregate_consortium(tmp_path, "c", min_cohort=2))
    # No raw identifiers, paths, or source in the aggregate report.
    for needle in ("/", ".py", "orgA"):
        assert needle not in report
