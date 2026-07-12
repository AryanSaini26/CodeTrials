# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
"""Batch 17: aggregate-only Trust, Intelligence, and Console feeds."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.change.common import find_forbidden_keys
from codetrials.change.demo_fixture import build_demo_fixture
from codetrials.change.feeds import (
    AGGREGATE_FIELDS,
    build_aggregate_projection,
    build_console_feed,
    build_intelligence_feed,
    build_trust_feed,
    validate_aggregate_feed,
)
from codetrials.change.store import save_latest
from codetrials.cli import app
from tests.git_helpers import create_repository

runner = CliRunner()


def _artifacts() -> dict[str, object]:
    fixture = build_demo_fixture("mcp-network-tool-review")
    artifacts = dict(cast("dict[str, object]", fixture["artifacts"]))
    artifacts["change-assurance-proof.json"] = fixture["proof"]
    return artifacts


def test_aggregate_projection_uses_required_buckets() -> None:
    projection = build_aggregate_projection(_artifacts())

    assert tuple(projection) == AGGREGATE_FIELDS
    assert projection["recommendation_bucket"] == "require_human_review"
    assert projection["scanner_status_bucket"] == "passed"
    assert projection["mcp_posture_bucket"] == "high"
    assert projection["policy_decision_bucket"] == "change_requires_review"
    assert projection["proof_status_bucket"] == "valid"


@pytest.mark.parametrize("builder", [build_trust_feed, build_intelligence_feed, build_console_feed])
def test_feeds_are_aggregate_only(
    builder: Callable[[dict[str, object]], dict[str, object]],
) -> None:
    feed = builder(_artifacts())
    validation = validate_aggregate_feed(feed)

    assert validation["valid"] is True
    assert validation["forbidden"] == []
    assert find_forbidden_keys(feed) == []
    assert "local_demo" in json.dumps(feed)
    for private_word in ("raw_diff", "file_path", "repo_name", "email", "secret"):
        assert private_word not in json.dumps(feed)


def test_missing_systems_are_reported_without_private_data() -> None:
    trust = build_trust_feed({})
    intelligence = build_intelligence_feed({})

    for feed in (trust, intelligence):
        assert feed["state"] == "change_feed_partial"
        assert feed["missing_systems"]
        assert validate_aggregate_feed(feed)["valid"] is True
        assert find_forbidden_keys(feed) == []
        buckets = feed["aggregate_buckets"]
        assert isinstance(buckets, dict)
        assert buckets["recommendation_bucket"] == "insufficient_evidence"
        assert buckets["proof_status_bucket"] == "missing"


def test_feed_validation_rejects_raw_private_keys() -> None:
    feed = build_trust_feed(_artifacts())
    feed["path"] = "/private/repo"

    validation = validate_aggregate_feed(feed)

    assert validation["valid"] is False
    assert validation["forbidden"] == ["path"]


def test_change_feed_cli_writes_trust_intelligence_and_console(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    for name, payload in _artifacts().items():
        save_latest(root, name, payload)

    trust_out = root / "trust-change-feed.json"
    intel_out = root / "intelligence-change-feed.json"
    console_out = root / "console-change-feed.json"
    trust = runner.invoke(app, ["change", "feed", "trust", "--out", str(trust_out)])
    intelligence = runner.invoke(
        app, ["change", "feed", "intelligence", "--out", str(intel_out)])
    console = runner.invoke(app, ["change", "feed", "console", "--out", str(console_out)])

    assert trust.exit_code == 0, trust.stdout
    assert intelligence.exit_code == 0, intelligence.stdout
    assert console.exit_code == 0, console.stdout
    for output in (trust_out, intel_out, console_out):
        payload = json.loads(output.read_text(encoding="utf-8"))
        assert validate_aggregate_feed(payload)["valid"] is True
        assert find_forbidden_keys(payload) == []
