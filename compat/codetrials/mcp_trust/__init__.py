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
from codetrials.mcp_trust.bom import McpBomArtifact, build_bom
from codetrials.mcp_trust.config import McpTrustConfig, default_config, parse_config, render_config
from codetrials.mcp_trust.evidence import McpTrustEvidenceBundle, build_evidence_bundle
from codetrials.mcp_trust.feed import McpTrustFeedArtifact, build_feed
from codetrials.mcp_trust.inventory import McpInventoryArtifact, ingest_fixture, normalize_file
from codetrials.mcp_trust.permissions import ToolPermissionRiskArtifact, analyze_permissions
from codetrials.mcp_trust.policy import (
    McpPolicyDecisionArtifact,
    McpTrustPolicy,
    default_policy,
    evaluate_policy,
)
from codetrials.mcp_trust.proof import McpTrustProofArtifact, build_proof, verify_proof
from codetrials.mcp_trust.report import (
    McpTrustCheckArtifact,
    McpTrustReportModel,
    build_check_artifact,
    build_report_model,
)
from codetrials.mcp_trust.risk import (
    ToolDescriptorRiskArtifact,
    ToolDriftRiskArtifact,
    compare_drift,
    scan_descriptors,
)

__all__ = [
    "CapabilityAttestationArtifact",
    "McpAuthPostureArtifact",
    "McpBomArtifact",
    "McpInventoryArtifact",
    "McpOAuthPostureArtifact",
    "McpPolicyDecisionArtifact",
    "McpTrustCheckArtifact",
    "McpTrustConfig",
    "McpTrustEvidenceBundle",
    "McpTrustFeedArtifact",
    "McpTrustPolicy",
    "McpTrustProofArtifact",
    "McpTrustReportModel",
    "ToolDescriptorRiskArtifact",
    "ToolDriftRiskArtifact",
    "ToolPermissionRiskArtifact",
    "analyze_permissions",
    "assess_auth",
    "assess_oauth",
    "build_bom",
    "build_check_artifact",
    "build_evidence_bundle",
    "build_feed",
    "build_proof",
    "build_report_model",
    "compare_drift",
    "default_config",
    "default_policy",
    "evaluate_policy",
    "generate_fixture_attestation",
    "ingest_fixture",
    "normalize_file",
    "parse_config",
    "render_config",
    "scan_descriptors",
    "verify_attestation",
    "verify_proof",
]
