"""MCP Trust Fabric + Tool Posture Scanner (v3.5)."""

from codetrials.mcp_trust.attestation import (
    CapabilityAttestationArtifact,
    generate_fixture_attestation,
    verify_attestation,
)
from codetrials.mcp_trust.auth import (
    McpAuthPostureArtifact,
    McpOAuthPostureArtifact,
    assess_auth,
    assess_oauth,
)
from codetrials.mcp_trust.config import McpTrustConfig, default_config, parse_config, render_config
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture, normalize_file
from codetrials.mcp_trust.permissions import ToolPermissionRiskArtifact, analyze_permissions
from codetrials.mcp_trust.risk import (
    ToolDescriptorRiskArtifact,
    ToolDriftRiskArtifact,
    compare_drift,
    scan_descriptors,
)

__all__ = [
    "CapabilityAttestationArtifact",
    "McpAuthPostureArtifact",
    "McpInventoryArtifact",
    "McpOAuthPostureArtifact",
    "McpTrustConfig",
    "ToolDescriptorRiskArtifact",
    "ToolDriftRiskArtifact",
    "ToolPermissionRiskArtifact",
    "analyze_permissions",
    "assess_auth",
    "assess_oauth",
    "compare_drift",
    "default_config",
    "generate_fixture_attestation",
    "ingest_fixture",
    "normalize_file",
    "parse_config",
    "render_config",
    "scan_descriptors",
    "verify_attestation",
]
