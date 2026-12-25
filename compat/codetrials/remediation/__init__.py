"""CodeTrials Verified Remediation Factory.

An AppSec automation layer that imports security findings from existing scanners, verifies
exploitability with safe local tests, runs an AI patch agent inside the Agent Execution
Kernel, blocks unsafe/weak/out-of-scope patches, verifies the fix, and prepares a
safe-to-review PR with a signed remediation proof. It composes the Kernel, Context
Firewall, evidence/ACV/AI-SBOM, PR gate, and Intelligence Network — it does not replace
scanners.
"""

from codetrials.remediation.model import (
    CATEGORIES,
    SEVERITIES,
    SOURCES,
    Finding,
    FindingModelError,
    finding_from_dict,
    new_finding_id,
)
from codetrials.remediation.reasons import (
    REMEDIATION_REASON_CODES,
    ReasonCode,
    is_reason,
    reason,
)
from codetrials.remediation.store import (
    init_layout,
    is_initialized,
    latest_key,
    list_records,
    load_record,
    remediation_dir,
    save_record,
    status_summary,
)

__all__ = [
    "CATEGORIES",
    "REMEDIATION_REASON_CODES",
    "SEVERITIES",
    "SOURCES",
    "Finding",
    "FindingModelError",
    "ReasonCode",
    "finding_from_dict",
    "init_layout",
    "is_initialized",
    "is_reason",
    "latest_key",
    "list_records",
    "load_record",
    "new_finding_id",
    "reason",
    "remediation_dir",
    "save_record",
    "status_summary",
]
