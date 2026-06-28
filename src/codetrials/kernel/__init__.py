"""CodeTrials Agent Execution Kernel.

A local-first, self-hostable execution substrate for AI coding agents. Agent work runs
inside isolated *execution cells* with capability-scoped filesystem, network, secret, and
process access; deterministic manifests; snapshot/rollback; replayable traces; and
tamper-evident kernel evidence. The kernel is the execution-containment layer beneath the
existing governance, verification, and explanation layers — it composes them, it does not
replace them.
"""

from codetrials.kernel.model import (
    CELL_STATUSES,
    COMMAND_CATEGORIES,
    DECISIONS,
    EXECUTION_BACKENDS,
    FILE_PATH_CATEGORIES,
    HARD_ISOLATION_BACKENDS,
    NETWORK_DESTINATION_CATEGORIES,
    SECRET_CLASSES,
    ExecutionCell,
    ExecutionCommand,
    ExecutionDecision,
    ExecutionFileEvent,
    ExecutionManifest,
    ExecutionNetworkEvent,
    ExecutionProcess,
    ExecutionReplayManifest,
    ExecutionResourceUsage,
    ExecutionSecretEvent,
    KernelModelError,
    bytes_bucket,
    can_transition,
    content_hash,
    is_backend,
    is_decision,
)
from codetrials.kernel.store import (
    kernel_dir,
    latest_cell_id,
    list_cells,
    load_cell,
    new_cell_id,
    resolve_cell,
    save_cell,
)

__all__ = [
    "CELL_STATUSES",
    "COMMAND_CATEGORIES",
    "DECISIONS",
    "EXECUTION_BACKENDS",
    "FILE_PATH_CATEGORIES",
    "HARD_ISOLATION_BACKENDS",
    "NETWORK_DESTINATION_CATEGORIES",
    "SECRET_CLASSES",
    "ExecutionCell",
    "ExecutionCommand",
    "ExecutionDecision",
    "ExecutionFileEvent",
    "ExecutionManifest",
    "ExecutionNetworkEvent",
    "ExecutionProcess",
    "ExecutionReplayManifest",
    "ExecutionResourceUsage",
    "ExecutionSecretEvent",
    "KernelModelError",
    "bytes_bucket",
    "can_transition",
    "content_hash",
    "is_backend",
    "is_decision",
    "kernel_dir",
    "latest_cell_id",
    "list_cells",
    "load_cell",
    "new_cell_id",
    "resolve_cell",
    "save_cell",
]
