"""CodeTrials AppSec Digital Twin.

A safe local model of an application — routes, auth boundaries, data objects, and dependency
surfaces — used by the Autonomous Exploit Validation Lab to prove whether findings are
reachable and whether fixes truly block them. It composes the Agent Execution Kernel, the
Remediation Factory, the Context Firewall, and the evidence/ACV/AI-SBOM systems. It is not a
scanner and not an offensive tool.
"""

from codetrials.appsec_twin.store import (
    init_layout,
    is_initialized,
    latest_dir,
    load_latest,
    repo_ref_hash,
    save_latest,
    status_summary,
    twin_dir,
)

__all__ = [
    "init_layout",
    "is_initialized",
    "latest_dir",
    "load_latest",
    "repo_ref_hash",
    "save_latest",
    "status_summary",
    "twin_dir",
]
