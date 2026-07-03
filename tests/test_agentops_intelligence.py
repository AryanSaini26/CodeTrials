# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for AgentOps Intelligence integration (Phase 19)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.intelligence_link import (
    CONTRIBUTION_FIELDS,
    agentops_contribution_buckets,
    agentops_policy_pack,
    build_agentops_advisories,
    contribution_is_aggregate_only,
)
from codetrials.agentops.store import init_layout, save_record


def _seed(repo_root: Path) -> None:
    init_layout(repo_root)
    save_record(repo_root, "routing", "ctroute_a",
                {"task_category": "auth_change", "decision": "route_to_human"})
    save_record(repo_root, "routing", "ctroute_b",
                {"task_category": "bugfix", "decision": "route_to_fallback"})
    save_record(repo_root, "monitors", "ctmon_a",
                {"signals": ["test_weakening", "ci_file_touched"], "decision": "monitor_pause"})
    save_record(repo_root, "interventions", "ctintv_a", {"action": "pause"})
    save_record(repo_root, "trust-models", "cttrust_a", {"agent_profiles": [
        {"agent_id": "cursor", "trust_level": "trust_high", "confidence": "high"},
        {"agent_id": "codex", "trust_level": "trust_insufficient_evidence", "confidence": "low"},
    ]})


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    _seed(tmp_path)
    buckets = agentops_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets) is True
    assert buckets["task_category_bucket"]["auth_change"] == 1
    assert buckets["monitor_signal_bucket"]["test_weakening"] == 1
    assert buckets["trust_level_bucket"]["trust_high"] == 1


def test_no_raw_data_contributed(tmp_path: Path) -> None:
    _seed(tmp_path)
    buckets = agentops_contribution_buckets(tmp_path)
    blob = json.dumps(buckets)
    for forbidden in ("/Users/", "prompt", "diff", "orders.py", "raw_private_ref",
                      "ctroute_", "cttrust_a", "agent_id"):
        assert forbidden not in blob
    # Every leaf is an integer count.
    for field in buckets.values():
        for count in field.values():
            assert isinstance(count, int)


def test_advisories_generated(tmp_path: Path) -> None:
    _seed(tmp_path)
    advisories = build_agentops_advisories(agentops_contribution_buckets(tmp_path))
    ids = {a["advisory_id"] for a in advisories}
    assert "ao-test-weakening" in ids
    assert "ao-ci-touch" in ids
    assert "ao-human-handoff" in ids


def test_policy_pack_generated() -> None:
    pack = agentops_policy_pack()
    assert pack["type"] == "agentops"
    assert str(pack["pack_id"]).startswith("ctpack_agentops_")
    rules = pack["rules"]
    assert isinstance(rules, list)
    assert any("route_to_human" in json.dumps(rule) for rule in rules)


def test_contribution_fields_count() -> None:
    assert len(CONTRIBUTION_FIELDS) == 14


def test_empty_repo_is_aggregate_only(tmp_path: Path) -> None:
    init_layout(tmp_path)
    buckets = agentops_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets) is True
    assert build_agentops_advisories(buckets) == []
