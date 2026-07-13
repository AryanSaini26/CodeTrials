# pyright: reportUnknownMemberType=false, reportPrivateUsage=false
"""Batch 10: v3.5 MCP Trust feeds into existing systems."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.mcp_trust.feed import build_feed, validate_feed_file
from codetrials.mcp_trust.privacy import assert_mcp_public_artifact, find_raw_mcp_keys
from codetrials.mcp_trust.store import init_layout, latest_dir
from tests.git_helpers import create_repository
from tests.test_mcp_trust_report_artifacts import (
    _inventory,
    _raw_inventory,
    _write_complete_latest,
)

runner = CliRunner()


def test_all_mcp_trust_feeds_are_source_free(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "feeds"))

    for target in ("gateway", "change", "trust", "live", "adr"):
        feed = build_feed(root, target)
        payload = feed.to_public_dict()
        text = json.dumps(payload, sort_keys=True)

        assert feed.feed_target == target
        assert feed.policy_decision_bucket == "mcp_trusted"
        assert feed.proof_status_bucket == "mcp_proof_valid"
        assert feed.evidence_freshness_bucket == "fresh"
        assert feed.server_hashes
        assert feed.tool_hashes
        assert find_raw_mcp_keys(payload) == []
        assert "private-report" not in text
        assert "Fixture report metadata" not in text
        assert_mcp_public_artifact(payload, source=f"{target}-mcp-feed.json")


def test_mcp_trust_feed_handles_missing_downstream_evidence(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    init_layout(root)

    feed = build_feed(root, "gateway")

    assert feed.evidence_freshness_bucket == "partial"
    assert feed.policy_decision_bucket == "unknown"
    assert "MCP_POLICY_INSUFFICIENT_EVIDENCE" in feed.reason_codes


def test_mcp_trust_feed_cli_roundtrip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_complete_latest(root, _inventory(tmp_path, _raw_inventory(), "feed-cli"))

    outputs = {
        "gateway": root / "gateway-mcp-feed.json",
        "change": root / "change-mcp-feed.json",
        "trust": root / "trust-mcp-feed.json",
        "live": root / "live-mcp-feed.json",
        "adr": root / "adr-mcp-feed.json",
    }
    for target, out in outputs.items():
        result = runner.invoke(app, ["mcp-trust", "feed", target, "--out", str(out)])
        assert result.exit_code == 0, result.stdout
        assert validate_feed_file(out).feed_target == target
        assert (latest_dir(root) / out.name).is_file()

    help_result = runner.invoke(app, ["mcp-trust", "feed", "--help"])
    assert help_result.exit_code == 0, help_result.stdout
    for target in outputs:
        assert target in help_result.stdout
