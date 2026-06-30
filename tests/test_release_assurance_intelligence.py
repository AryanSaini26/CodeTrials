"""Tests for release Intelligence integration (Phase 22). Privacy-focused."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.release_assurance.intelligence_link import (
    CONTRIBUTION_FIELDS,
    build_release_advisories,
    contribution_is_aggregate_only,
    release_contribution_buckets,
    release_policy_pack,
)
from codetrials.release_assurance.store import init_layout, save_record


def _seed(repo: Path) -> None:
    init_layout(repo)
    save_record(repo, "releases", "ctrel_1", {
        "release_candidate_id": "ctrel_1", "change_type": "ai_generated",
        "agent_category": "claude", "decision": "release_allowed_with_monitoring",
        "strategy": "canary"})
    save_record(repo, "outcomes", "ctout_1", {
        "decision": "release_outcome_unsafe", "rollback_required": True})


def test_aggregate_only_contribution(tmp_path: Path) -> None:
    _seed(tmp_path)
    buckets = release_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets)
    assert buckets["change_type_bucket"].get("ai_generated") == 1
    assert buckets["outcome_bucket"].get("release_outcome_unsafe") == 1


def test_no_raw_data_contributed(tmp_path: Path) -> None:
    _seed(tmp_path)
    blob = json.dumps(release_contribution_buckets(tmp_path))
    for forbidden in ("base_sha", "head_sha", "repo_ref_hash", "evidence_context_hash",
                      "https://", "customer", "/users/", "raw_log"):
        assert forbidden not in blob


def test_advisories_built(tmp_path: Path) -> None:
    _seed(tmp_path)
    advisories = build_release_advisories(release_contribution_buckets(tmp_path))
    ids = {a["advisory_id"] for a in advisories}
    assert "ra-unsafe-outcomes" in ids
    assert "ra-rollback-required" in ids


def test_policy_pack() -> None:
    pack = release_policy_pack()
    assert pack["type"] == "release-assurance"
    assert pack["rules"]


def test_contribution_fields_are_buckets() -> None:
    assert all(field.endswith("_bucket") for field in CONTRIBUTION_FIELDS)
