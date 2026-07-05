# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 24: Intelligence integration (aggregate-only)."""

from __future__ import annotations

from pathlib import Path

from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.demo_fixture import build_demo_fixture
from codetrials.gateway.intelligence_link import (
    build_gateway_advisories,
    contribution_is_aggregate_only,
    gateway_contribution_buckets,
    gateway_policy_pack,
)
from codetrials.gateway.store import init_layout, save_latest


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    init_layout(tmp_path)
    artifacts = build_demo_fixture("blocked-secret-exfiltration").artifacts
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)
    buckets = gateway_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets)
    assert find_forbidden_keys(buckets) == []


def test_advisories_and_pack() -> None:
    buckets = {"gateway_decision_bucket": "gateway_dataflow_blocked", "quarantine_bucket": "yes"}
    assert build_gateway_advisories(buckets)
    assert gateway_policy_pack()["type"] == "gateway"
