# pyright: reportMissingParameterType=false
"""Batch 1: v4.0 Paid Pilot Appliance integration map."""

from __future__ import annotations

from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    path = _REPO / rel
    assert path.is_file(), rel
    return " ".join(path.read_text(encoding="utf-8").lower().split())


def test_integration_map_positions_paid_assessment() -> None:
    text = _text("docs/engineering/v4.0-pilot-appliance-integration-map.md")
    assert "source-free ai coding agent security assessment" in text
    assert "not a new detection engine" in text
    assert "not selling a generic ai security platform" in text
    assert "paid pilot" in text


def test_integration_map_lists_reuse_and_non_goals() -> None:
    text = _text("docs/engineering/v4.0-pilot-appliance-integration-map.md")
    for system in ("evidence router", "control tower", "exposure", "identity", "mcp trust",
                   "change assurance", "gateway", "trust center"):
        assert system in text, system
    assert "must not rebuild" in text
    assert "no hosted saas" in text
    assert "dry-run by default and confirm-gated" in text


def test_integration_map_documents_privacy_and_demo() -> None:
    text = _text("docs/engineering/v4.0-pilot-appliance-integration-map.md")
    assert "source-free pilot privacy model" in text
    assert "north-star demo path" in text
    assert "codetrials pilot-appliance" in text
    assert "codetrials assessment" in text
    for banned in ("http://", "https://x", "ghp_", "xoxb-", "hooks.slack.com/x"):
        assert banned not in text, banned
