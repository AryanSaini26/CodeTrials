"""CodeTrials Enterprise Control Plane: org-wide AI-agent governance."""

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
from codetrials.control_plane.inventory import (
    AgentInventoryEntry,
    build_inventory,
    inventory_report_markdown,
    load_inventory,
    save_inventory,
)
from codetrials.control_plane.owners import (
    CodeownersRules,
    OwnerRouting,
    category_owner_hint,
    parse_codeowners,
    route_owner,
    route_paths,
)
from codetrials.control_plane.risk_map import (
    RiskMap,
    build_risk_map,
    risk_map_csv,
    risk_map_json,
    risk_map_markdown,
    risk_map_payload,
)

__all__ = [
    "PR_CLASSIFICATIONS",
    "REQUIRED_CHECK_NAME",
    "AgentActivity",
    "AgentDetection",
    "AgentInventoryEntry",
    "CodeownersRules",
    "EnforcementCheck",
    "EnforcementPlan",
    "OwnerRouting",
    "PRClassification",
    "RiskMap",
    "apply_github_enforcement",
    "build_inventory",
    "build_risk_map",
    "category_owner_hint",
    "classification_payload",
    "classify_pr",
    "dedup",
    "detect_agent",
    "discover_github_repo",
    "discover_local_git",
    "discover_slack_export",
    "doctor_github_enforcement",
    "enforcement_report_markdown",
    "inventory_report_markdown",
    "load_discovery",
    "load_inventory",
    "parse_codeowners",
    "plan_github_enforcement",
    "risk_map_csv",
    "risk_map_json",
    "risk_map_markdown",
    "risk_map_payload",
    "route_owner",
    "route_paths",
    "save_inventory",
    "write_discovery",
]
