# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 1: the v2.0 integration map exists and names the reuse surfaces."""

from __future__ import annotations

from pathlib import Path

_DOC = Path("docs/engineering/v2.0-agentic-workgraph-integration-map.md")


def test_integration_map_exists_and_lists_reuse() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for needle in ("AgentOps", "Rollout", "Release Assurance", "Incident Forensics",
                   "do-not-rebuild", "Minimum end-to-end demo path", "Graph execution boundaries"):
        assert needle in text


def test_integration_map_lists_new_modules() -> None:
    text = _DOC.read_text(encoding="utf-8")
    for module in ("compiler", "scheduler", "playbook", "proof"):
        assert module in text
