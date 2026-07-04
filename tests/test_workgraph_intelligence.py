# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 29: WorkGraph contributes aggregate-only buckets to Intelligence."""

from __future__ import annotations

from pathlib import Path

from codetrials.workgraph.intelligence_link import (
    build_workgraph_advisories,
    contribution_is_aggregate_only,
    workgraph_contribution_buckets,
    workgraph_policy_pack,
)
from codetrials.workgraph.pipeline import run_pipeline
from codetrials.workgraph.store import init_layout, save_latest
from tests.workgraph_fixtures import compiled


def _seed(tmp_path: Path, kind: str) -> None:
    init_layout(tmp_path)
    req, graph = compiled(kind)
    artifacts = run_pipeline(req, graph, repo_root=tmp_path)
    for name, payload in artifacts.as_map().items():
        save_latest(tmp_path, name, payload)


def test_contribution_is_aggregate_only(tmp_path: Path) -> None:
    _seed(tmp_path, "payment")
    buckets = workgraph_contribution_buckets(tmp_path)
    assert contribution_is_aggregate_only(buckets)


def test_non_bucket_rejected() -> None:
    assert contribution_is_aggregate_only({"risk_domain_bucket": "high"}) is True
    assert contribution_is_aggregate_only({"leak": "some raw text"}) is False
    assert contribution_is_aggregate_only({"counts": {"x": -1}}) is False


def test_advisories_and_pack(tmp_path: Path) -> None:
    _seed(tmp_path, "payment")
    advisories = build_workgraph_advisories(workgraph_contribution_buckets(tmp_path))
    assert isinstance(advisories, list)
    pack = workgraph_policy_pack()
    assert pack["type"] == "workgraph" and pack["rules"]
