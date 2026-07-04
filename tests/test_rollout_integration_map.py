# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 1: the v1.9 integration map exists and names the reuse surfaces."""

from __future__ import annotations

from pathlib import Path

_DOC = Path("docs/engineering/v1.9-agentops-rollout-intelligence-integration-map.md")


def test_integration_map_exists_and_lists_reuse() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for needle in ("AgentOps", "Release Assurance", "Incident Forensics", "Intelligence",
                   "do-not-rebuild", "Minimum end-to-end demo path", "aggregate-only"):
        assert needle in text


def test_integration_map_lists_new_modules() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for module in ("evidence", "census", "portfolio", "proof", "finops"):
        assert module in text
