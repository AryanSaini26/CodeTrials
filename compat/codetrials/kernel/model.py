"""Core object model for the CodeTrials Agent Execution Kernel.

An ``ExecutionCell`` is an isolated unit of agent execution with capability-scoped
filesystem, network, secret, and process access. Every cell records the backend it runs
on, the hash of the compiled kernel policy, and the hash of the agent's intent. Events
(file, network, secret, process) and decisions captured during execution carry only
categories, hashes, and reason codes — never raw paths, payloads, or secrets — so every
public projection is safe to share.

This module is pure data + validation. Brokers, backends, and the runner live elsewhere.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from typing import cast

# --- Backends -------------------------------------------------------------------

EXECUTION_BACKENDS: tuple[str, ...] = (
    "local-sim",
    "local-container",
    "hardened-container",
    "gvisor-runsc",
    "firecracker-microvm",
)

# Backends that claim hard process/kernel isolation. local-sim deliberately does not.
HARD_ISOLATION_BACKENDS: frozenset[str] = frozenset(
    {"hardened-container", "gvisor-runsc", "firecracker-microvm"}
)

# --- Decisions ------------------------------------------------------------------

# Shared with the rest of CodeTrials runtime/policy decision vocabulary.
DECISIONS: tuple[str, ...] = ("allow", "warn", "stage", "require_approval", "block")

# --- Cell status ----------------------------------------------------------------

CELL_STATUSES: tuple[str, ...] = (
    "created",
    "running",
    "stopped",
    "failed",
    "destroyed",
)

# Allowed status transitions for an execution cell.
_CELL_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"running", "destroyed", "failed"}),
    "running": frozenset({"stopped", "failed", "destroyed"}),
    "stopped": frozenset({"running", "destroyed"}),
    "failed": frozenset({"destroyed"}),
    "destroyed": frozenset(),
}

NETWORK_MODES: tuple[str, ...] = ("deny", "allowlisted", "open")
SECRET_MODES: tuple[str, ...] = ("deny", "brokered")
FILESYSTEM_MODES: tuple[str, ...] = ("workspace_scoped",)

# --- Event vocabularies ---------------------------------------------------------

FILE_OPERATIONS: tuple[str, ...] = ("read", "write", "delete", "rename", "chmod")
FILE_PATH_CATEGORIES: tuple[str, ...] = (
    "source",
    "test",
    "ci",
    "secret",
    "dependency",
    "infra",
    "unknown",
)
NETWORK_DESTINATION_CATEGORIES: tuple[str, ...] = (
    "package_registry",
    "github",
    "unknown_external",
    "internal",
    "blocked",
)
NETWORK_PROTOCOLS: tuple[str, ...] = ("tcp", "udp", "http", "https", "dns", "unknown")
BYTES_BUCKETS: tuple[str, ...] = ("0", "1-1k", "1k-100k", "100k-10m", ">10m")
SECRET_CLASSES: tuple[str, ...] = (
    "env_secret",
    "cloud_key",
    "ssh_key",
    "api_token",
    "database_url",
    "jwt",
    "private_key",
    "credential_file",
    "unknown_secret_like",
)
COMMAND_CATEGORIES: tuple[str, ...] = (
    "test_runner",
    "linter",
    "formatter",
    "package_install",
    "git_command",
    "shell",
    "network_tool",
    "secret_tool",
    "process_control",
    "file_search",
    "unknown",
)


class KernelModelError(ValueError):
    pass


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def is_backend(value: str) -> bool:
    return value in EXECUTION_BACKENDS


def is_decision(value: str) -> bool:
    return value in DECISIONS


def can_transition(current: str, nxt: str) -> bool:
    return nxt in _CELL_TRANSITIONS.get(current, frozenset())


def bytes_bucket(n: int) -> str:
    if n <= 0:
        return "0"
    if n < 1_000:
        return "1-1k"
    if n < 100_000:
        return "1k-100k"
    if n < 10_000_000:
        return "100k-10m"
    return ">10m"


# --- Execution cell -------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ExecutionCell:
    cell_id: str
    repo_ref_hash: str
    runtime_session_id: str
    intent_hash: str
    policy_hash: str
    backend: str
    workspace_root: str
    created_at: str
    status: str = "created"
    network_mode: str = "deny"
    secret_mode: str = "deny"
    filesystem_mode: str = "workspace_scoped"
    public_safe: bool = True

    def validate(self) -> None:
        if self.backend not in EXECUTION_BACKENDS:
            raise KernelModelError(f"invalid backend: {self.backend!r}")
        if self.status not in CELL_STATUSES:
            raise KernelModelError(f"invalid status: {self.status!r}")
        if self.network_mode not in NETWORK_MODES:
            raise KernelModelError(f"invalid network mode: {self.network_mode!r}")
        if self.secret_mode not in SECRET_MODES:
            raise KernelModelError(f"invalid secret mode: {self.secret_mode!r}")
        if self.filesystem_mode not in FILESYSTEM_MODES:
            raise KernelModelError(f"invalid filesystem mode: {self.filesystem_mode!r}")

    def with_status(self, status: str) -> ExecutionCell:
        if not can_transition(self.status, status):
            raise KernelModelError(
                f"illegal cell transition: {self.status} -> {status}"
            )
        from dataclasses import replace

        return replace(self, status=status)

    @property
    def hard_isolation(self) -> bool:
        return self.backend in HARD_ISOLATION_BACKENDS

    def to_dict(self) -> dict[str, object]:
        return asdict(self)

    def to_public_dict(self) -> dict[str, object]:
        """Public-safe projection: no raw workspace path."""
        return {
            "cell_id": self.cell_id,
            "repo_ref_hash": self.repo_ref_hash,
            "runtime_session_id": self.runtime_session_id,
            "intent_hash": self.intent_hash,
            "policy_hash": self.policy_hash,
            "backend": self.backend,
            "workspace_root_hash": content_hash(self.workspace_root),
            "created_at": self.created_at,
            "status": self.status,
            "network_mode": self.network_mode,
            "secret_mode": self.secret_mode,
            "filesystem_mode": self.filesystem_mode,
            "hard_isolation": self.hard_isolation,
        }


# --- Events ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ExecutionFileEvent:
    event_id: str
    cell_id: str
    operation: str
    path_category: str
    path_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    timestamp: str

    def validate(self) -> None:
        if self.operation not in FILE_OPERATIONS:
            raise KernelModelError(f"invalid file operation: {self.operation!r}")
        if self.path_category not in FILE_PATH_CATEGORIES:
            raise KernelModelError(f"invalid path category: {self.path_category!r}")
        if self.decision not in DECISIONS:
            raise KernelModelError(f"invalid decision: {self.decision!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionNetworkEvent:
    event_id: str
    cell_id: str
    destination_category: str
    destination_hash: str
    protocol: str
    decision: str
    reason_codes: tuple[str, ...]
    bytes_out_bucket: str
    timestamp: str

    def validate(self) -> None:
        if self.destination_category not in NETWORK_DESTINATION_CATEGORIES:
            raise KernelModelError(
                f"invalid destination category: {self.destination_category!r}"
            )
        if self.protocol not in NETWORK_PROTOCOLS:
            raise KernelModelError(f"invalid protocol: {self.protocol!r}")
        if self.decision not in DECISIONS:
            raise KernelModelError(f"invalid decision: {self.decision!r}")
        if self.bytes_out_bucket not in BYTES_BUCKETS:
            raise KernelModelError(f"invalid bytes bucket: {self.bytes_out_bucket!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionSecretEvent:
    event_id: str
    cell_id: str
    secret_class: str
    source_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    timestamp: str

    def validate(self) -> None:
        if self.secret_class not in SECRET_CLASSES:
            raise KernelModelError(f"invalid secret class: {self.secret_class!r}")
        if self.decision not in DECISIONS:
            raise KernelModelError(f"invalid decision: {self.decision!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionCommand:
    command_id: str
    cell_id: str
    category: str
    command_hash: str
    decision: str
    reason_codes: tuple[str, ...]
    timestamp: str

    def validate(self) -> None:
        if self.category not in COMMAND_CATEGORIES:
            raise KernelModelError(f"invalid command category: {self.category!r}")
        if self.decision not in DECISIONS:
            raise KernelModelError(f"invalid decision: {self.decision!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionProcess:
    process_id: str
    cell_id: str
    parent_id: str | None
    category: str
    command_hash: str
    exit_code: int | None
    wall_time_ms: int
    decision: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ExecutionResourceUsage:
    cell_id: str
    cpu_seconds: float
    wall_time_seconds: float
    memory_mb: float
    max_processes: int
    output_mb: float
    file_writes: int
    network_bytes: int
    limit_hits: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["limit_hits"] = list(self.limit_hits)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionDecision:
    decision: str
    reason_codes: tuple[str, ...]
    action_category: str

    def validate(self) -> None:
        if self.decision not in DECISIONS:
            raise KernelModelError(f"invalid decision: {self.decision!r}")

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


# --- Manifest -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ExecutionManifest:
    manifest_version: str
    cell_id: str
    backend: str
    intent_hash: str
    policy_hash: str
    repo_ref_hash: str
    created_at: str
    command_count: int
    file_event_count: int
    network_event_count: int
    secret_event_count: int
    decision: str
    reason_codes: tuple[str, ...]
    artifact_hashes: dict[str, str] = field(
        default_factory=lambda: cast("dict[str, str]", {})
    )

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["reason_codes"] = list(self.reason_codes)
        return data


@dataclass(frozen=True, slots=True)
class ExecutionReplayManifest:
    replay_version: str
    cell_id: str
    backend: str
    policy_hash: str
    intent_hash: str
    commands: tuple[str, ...]
    decision_inputs: tuple[str, ...]
    expected_decisions: tuple[str, ...]
    artifact_hashes: dict[str, str]
    environment_fingerprint: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["commands"] = list(self.commands)
        data["decision_inputs"] = list(self.decision_inputs)
        data["expected_decisions"] = list(self.expected_decisions)
        return data
