"""CodeTrials Enterprise Control Plane: org-wide AI-agent governance."""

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
from codetrials.control_plane.inventory import (
    AgentInventoryEntry,
    build_inventory,
    inventory_report_markdown,
    load_inventory,
    save_inventory,
)

__all__ = [
    "AgentActivity",
    "AgentDetection",
    "AgentInventoryEntry",
    "build_inventory",
    "dedup",
    "detect_agent",
    "discover_github_repo",
    "discover_local_git",
    "discover_slack_export",
    "inventory_report_markdown",
    "load_discovery",
    "load_inventory",
    "save_inventory",
    "write_discovery",
]
