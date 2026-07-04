# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 24: Intelligence integration (aggregate-only)."""

from __future__ import annotations

from pathlib import Path

from codetrials.skillchain.common import find_forbidden_keys
from codetrials.skillchain.intelligence_link import (
    build_skillchain_advisories,
    contribution_is_aggregate_only,
    skillchain_contribution_buckets,
    skillchain_policy_pack,
)
from codetrials.skillchain.pipeline import run_pipeline
from codetrials.skillchain.store import init_layout, save_latest
from tests.skillchain_fixtures import playbook_package


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    init_layout(tmp_path)
    artifacts = run_pipeline(playbook_package(), repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    buckets = skillchain_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets)
    assert find_forbidden_keys(buckets) == []


def test_advisories_and_pack() -> None:
    buckets = {"scan_result_bucket": "package_scan_failed", "permission_bucket": "high"}
    assert build_skillchain_advisories(buckets)
    assert skillchain_policy_pack()["type"] == "skillchain"
