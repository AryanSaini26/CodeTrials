"""CodeTrials Autonomous Exploit Validation Lab.

Safe, local exploit-validation campaigns that run inside the Agent Execution Kernel against
the AppSec Digital Twin to prove reachability, produce exploit-path graphs and signed
proofs, and generate security regression packs. Non-harmful payloads and fake secrets only.
"""

from codetrials.validation.reasons import (
    VALIDATION_REASON_CODES,
    ReasonCode,
    is_reason,
    reason,
    worst_decision,
)

__all__ = [
    "VALIDATION_REASON_CODES",
    "ReasonCode",
    "is_reason",
    "reason",
    "worst_decision",
]
