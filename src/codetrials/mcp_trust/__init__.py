"""MCP Trust Fabric + Tool Posture Scanner (v3.5)."""

from codetrials.mcp_trust.auth import (
    McpAuthPostureArtifact,
    McpOAuthPostureArtifact,
    assess_auth,
    assess_oauth,
)
from codetrials.mcp_trust.config import McpTrustConfig, default_config, parse_config, render_config
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture, normalize_file
from codetrials.mcp_trust.risk import (
    ToolDescriptorRiskArtifact,
    ToolDriftRiskArtifact,
    compare_drift,
    scan_descriptors,
)

__all__ = [
    "McpAuthPostureArtifact",
    "McpInventoryArtifact",
    "McpOAuthPostureArtifact",
    "McpTrustConfig",
    "ToolDescriptorRiskArtifact",
    "ToolDriftRiskArtifact",
    "assess_auth",
    "assess_oauth",
    "compare_drift",
    "default_config",
    "ingest_fixture",
    "normalize_file",
    "parse_config",
    "render_config",
    "scan_descriptors",
]
