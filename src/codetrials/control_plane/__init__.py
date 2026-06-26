"""CodeTrials Enterprise Control Plane: org-wide AI-agent governance."""

from codetrials.control_plane.adoption import (
    AdoptionMetrics,
    adoption_report_markdown,
    compute_adoption,
)
from codetrials.control_plane.ai_sbom import (
    AISBOM,
    AISBOMError,
    ai_sbom_json,
    ai_sbom_markdown,
    generate_ai_sbom,
    verify_ai_sbom,
    write_ai_sbom,
)
from codetrials.control_plane.attestation import (
    Attestation,
    AttestationError,
    attach_pr_comment,
    attestation_to_json,
    create_attestation,
    evidence_manifest_sha256,
    load_attestation,
    verify_attestation,
)
from codetrials.control_plane.classifier import (
    PR_CLASSIFICATIONS,
    PRClassification,
    classification_payload,
    classify_pr,
)
from codetrials.control_plane.detection import AgentDetection, detect_agent
from codetrials.control_plane.discovery import (
    AgentActivity,
    dedup,
    discover_github_repo,
    discover_local_git,
    discover_slack_export,
    load_discovery,
    write_discovery,
)
from codetrials.control_plane.enforcement import (
    REQUIRED_CHECK_NAME,
    EnforcementCheck,
    EnforcementPlan,
    apply_github_enforcement,
    doctor_github_enforcement,
    enforcement_report_markdown,
    plan_github_enforcement,
)
from codetrials.control_plane.fundraising import (
    Milestone,
    fundraising_status,
    fundraising_status_markdown,
    list_milestones,
    update_milestone,
)
from codetrials.control_plane.inventory import (
    AgentInventoryEntry,
    build_inventory,
    inventory_report_markdown,
    load_inventory,
    save_inventory,
)
from codetrials.control_plane.market import (
    render_acquisition_map,
    render_competitor_comparison,
)
from codetrials.control_plane.owners import (
    CodeownersRules,
    OwnerRouting,
    category_owner_hint,
    parse_codeowners,
    route_owner,
    route_paths,
)
from codetrials.control_plane.pilot_metrics import (
    PilotMetrics,
    compute_pilot_metrics,
    investor_summary_markdown,
    pilot_metrics_markdown,
)
from codetrials.control_plane.proof_pack import build_proof_pack
from codetrials.control_plane.reports import (
    ReportData,
    render_report_html,
    render_report_markdown,
)
from codetrials.control_plane.risk_map import (
    RiskMap,
    build_risk_map,
    risk_map_csv,
    risk_map_json,
    risk_map_markdown,
    risk_map_payload,
)
from codetrials.control_plane.scorecard import (
    RolloutScorecard,
    build_scorecard,
    scorecard_markdown,
)

__all__ = [
    "AISBOM",
    "PR_CLASSIFICATIONS",
    "REQUIRED_CHECK_NAME",
    "AISBOMError",
    "AdoptionMetrics",
    "AgentActivity",
    "AgentDetection",
    "AgentInventoryEntry",
    "Attestation",
    "AttestationError",
    "CodeownersRules",
    "EnforcementCheck",
    "EnforcementPlan",
    "Milestone",
    "OwnerRouting",
    "PRClassification",
    "PilotMetrics",
    "ReportData",
    "RiskMap",
    "RolloutScorecard",
    "adoption_report_markdown",
    "ai_sbom_json",
    "ai_sbom_markdown",
    "apply_github_enforcement",
    "attach_pr_comment",
    "attestation_to_json",
    "build_inventory",
    "build_proof_pack",
    "build_risk_map",
    "build_scorecard",
    "category_owner_hint",
    "classification_payload",
    "classify_pr",
    "compute_adoption",
    "compute_pilot_metrics",
    "create_attestation",
    "dedup",
    "detect_agent",
    "discover_github_repo",
    "discover_local_git",
    "discover_slack_export",
    "doctor_github_enforcement",
    "enforcement_report_markdown",
    "evidence_manifest_sha256",
    "fundraising_status",
    "fundraising_status_markdown",
    "generate_ai_sbom",
    "inventory_report_markdown",
    "investor_summary_markdown",
    "list_milestones",
    "load_attestation",
    "load_discovery",
    "load_inventory",
    "parse_codeowners",
    "pilot_metrics_markdown",
    "plan_github_enforcement",
    "render_acquisition_map",
    "render_competitor_comparison",
    "render_report_html",
    "render_report_markdown",
    "risk_map_csv",
    "risk_map_json",
    "risk_map_markdown",
    "risk_map_payload",
    "route_owner",
    "route_paths",
    "save_inventory",
    "scorecard_markdown",
    "update_milestone",
    "verify_ai_sbom",
    "verify_attestation",
    "write_ai_sbom",
    "write_discovery",
]
