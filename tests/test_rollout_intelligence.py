# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 23: rollout contributes aggregate-only buckets to Intelligence."""

from __future__ import annotations

from pathlib import Path

from codetrials.rollout.intelligence_link import (
    build_rollout_advisories,
    contribution_is_aggregate_only,
    rollout_contribution_buckets,
    rollout_policy_pack,
)
from codetrials.rollout.pipeline import run_pipeline
from codetrials.rollout.store import init_layout, save_latest
from tests.rollout_fixtures import scenario_evidence


def _seed(tmp_path: Path, scenario: str) -> None:
    init_layout(tmp_path)
    artifacts = run_pipeline(scenario_evidence(scenario), repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    _seed(tmp_path, "incident-linked-agent-rollout")
    buckets = rollout_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets)


def test_non_bucket_value_rejected() -> None:
    assert contribution_is_aggregate_only({"risk_bucket": "high"}) is True
    assert contribution_is_aggregate_only({"leak": "some raw text here"}) is False
    assert contribution_is_aggregate_only({"counts": {"x": -1}}) is False


def test_advisories_and_pack(tmp_path: Path) -> None:
    _seed(tmp_path, "policy-bypass")
    buckets = rollout_contribution_buckets(tmp_path)
    advisories = build_rollout_advisories(buckets)
    assert isinstance(advisories, list)
    pack = rollout_policy_pack()
    assert pack["type"] == "rollout" and pack["rules"]
