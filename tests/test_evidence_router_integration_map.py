# pyright: reportMissingParameterType=false
"""Batch 1: v3.9 Evidence Router integration map."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_integration_map_positions_complement_not_replace() -> None:
    text = _text("docs/engineering/v3.9-evidence-router-integration-map.md")
    assert "source-free evidence router" in text
    assert "not a siem" in text
    assert "complement" in text
    for tool in ("splunk", "elastic", "datadog", "jira", "linear", "pagerduty", "slack"):
        assert tool in text, tool


def test_integration_map_lists_reuse_and_boundaries() -> None:
    text = _text("docs/engineering/v3.9-evidence-router-integration-map.md")
    for system in ("control tower", "exposure", "identity", "mcp trust", "change", "gateway",
                   "adr", "trust center"):
        assert system in text, system
    assert "must not rebuild" in text
    assert "dry-run" in text and "confirm-gated" in text
    assert "environment variable names only" in text


def test_integration_map_documents_pipeline_and_privacy() -> None:
    text = _text("docs/engineering/v3.9-evidence-router-integration-map.md")
    for step in ("ocsf", "ecs", "export proof", "privacy validation", "routing decision"):
        assert step in text, step
    assert "north-star" in text
    assert "codetrials evidence-router" in text
    for banned in ("http://", "https://x", "ghp_", "xoxb-", "hooks.slack.com/x"):
        assert banned not in text, banned
