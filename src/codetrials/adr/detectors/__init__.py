"""ADR detector groups (agent, mcp, credential, github, skillchain/workgraph)."""

from __future__ import annotations

from codetrials.adr.detectors.agent import AGENT_SPECS
from codetrials.adr.detectors.base import DetectionRule, rule
from codetrials.adr.detectors.credential import CREDENTIAL_SPECS
from codetrials.adr.detectors.github import GITHUB_SPECS
from codetrials.adr.detectors.mcp import MCP_SPECS
from codetrials.adr.detectors.skillchain import SKILLCHAIN_SPECS

ALL_SPECS: tuple[DetectionRule, ...] = (
    *AGENT_SPECS, *MCP_SPECS, *CREDENTIAL_SPECS, *GITHUB_SPECS, *SKILLCHAIN_SPECS,
)

__all__ = [
    "AGENT_SPECS",
    "ALL_SPECS",
    "CREDENTIAL_SPECS",
    "GITHUB_SPECS",
    "MCP_SPECS",
    "SKILLCHAIN_SPECS",
    "DetectionRule",
    "rule",
]
