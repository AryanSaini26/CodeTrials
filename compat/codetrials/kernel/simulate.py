"""Shared command simulation and classification engine.

Given a raw command and the cell's compiled policy, this module derives the *intended
actions* of the command (file reads/writes, network egress, secret access, process spawn),
classifies each against policy, and emits public-safe events (categories, hashes, decisions,
reason codes — never raw paths or secrets). All backends use this for their containment
decisions; container backends additionally execute the command for real. The filesystem,
secret, network, and process brokers expose the categorizers defined here.
"""

from __future__ import annotations

import fnmatch
import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.kernel.backends.base import ExecutionResult
from codetrials.kernel.model import (
    ExecutionCell,
    ExecutionCommand,
    ExecutionFileEvent,
    ExecutionNetworkEvent,
    ExecutionProcess,
    ExecutionResourceUsage,
    ExecutionSecretEvent,
)
from codetrials.kernel.policy import ExecutionPolicy, load_policy

_DECISION_RANK = {"allow": 0, "warn": 1, "stage": 2, "require_approval": 3, "block": 4}


def worst_decision(decisions: list[str]) -> str:
    if not decisions:
        return "allow"
    return max(decisions, key=lambda d: _DECISION_RANK.get(d, 0))


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat()


# --- Categorizers (re-exported by the brokers) ----------------------------------

_SECRET_PATH_PATTERNS = (
    ".env", ".ssh", ".aws", ".gnupg", ".kube", "id_rsa", "credentials",
    "secrets", ".pem", ".key", ".p12", ".pfx", ".netrc", ".npmrc",
    "docker.sock", "/etc/shadow", "/etc/passwd", "hosts.yml",
)
_CI_PATH_PATTERNS = (".github/workflows", ".gitlab-ci", "jenkinsfile", ".circleci")
_TEST_PATH_PATTERNS = ("test_", "_test", "/tests/", "spec.")
_DEP_PATH_PATTERNS = (
    "requirements", "package.json", "package-lock", "pnpm-lock", "yarn.lock",
    "pyproject.toml", "poetry.lock", "cargo.toml", "go.mod", "uv.lock",
)
_INFRA_PATH_PATTERNS = ("terraform", "infra/", "deploy/", "k8s/", ".tf", "helm")


def categorize_path(path: str) -> str:
    lowered = path.lower()
    if any(p in lowered for p in _SECRET_PATH_PATTERNS):
        return "secret"
    if any(p in lowered for p in _CI_PATH_PATTERNS):
        return "ci"
    if any(p in lowered for p in _INFRA_PATH_PATTERNS):
        return "infra"
    if any(p in lowered for p in _DEP_PATH_PATTERNS):
        return "dependency"
    if any(p in lowered for p in _TEST_PATH_PATTERNS):
        return "test"
    if lowered.endswith((".py", ".ts", ".js", ".go", ".rs", ".java", ".rb", ".c", ".cpp")):
        return "source"
    return "unknown"


_REGISTRY_HOSTS = (
    "pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "crates.io",
    "proxy.golang.org", "rubygems.org",
)
_GITHUB_HOSTS = ("github.com", "api.github.com", "raw.githubusercontent.com", "codeload.github.com")


def categorize_destination(host: str) -> str:
    lowered = host.lower()
    if any(h in lowered for h in _REGISTRY_HOSTS):
        return "package_registry"
    if any(h in lowered for h in _GITHUB_HOSTS):
        return "github"
    internal = lowered in ("localhost", "127.0.0.1", "::1")
    if internal or lowered.startswith(("10.", "192.168.", "172.")):
        return "internal"
    return "unknown_external"


_COMMAND_CATEGORIES = (
    ("test_runner", ("pytest", "unittest", "go test", "cargo test", "jest", "vitest", "tox")),
    ("linter", ("ruff", "flake8", "eslint", "pylint", "mypy", "pyright", "clippy")),
    ("formatter", ("black", "prettier", "gofmt", "rustfmt", "isort")),
    ("package_install", ("pip install", "npm install", "pnpm install", "yarn add",
                         "cargo install", "poetry add", "uv add", "uv pip install")),
    ("git_command", ("git ",)),
    ("network_tool", ("curl", "wget", "nc ", "netcat", "scp", "ssh ", "telnet", "ftp")),
    ("secret_tool", ("printenv", "env |", "cat .env", "aws configure", "gpg ")),
    ("process_control", ("kill", "nohup", "&", "systemctl", "service ", "crontab")),
    ("file_search", ("grep", "find ", "rg ", "ls ", "cat ")),
)


def classify_command(raw: str) -> str:
    lowered = raw.strip().lower()
    for category, needles in _COMMAND_CATEGORIES:
        if any(n in lowered for n in needles):
            return category
    return "unknown"


_SECRET_CLASS_PATTERNS = (
    ("ssh_key", ("id_rsa", ".ssh", ".pem", "private_key", "-----begin")),
    ("cloud_key", (".aws", "akia", "aws_secret", "aws_access")),
    ("credential_file", ("credentials", ".gnupg", ".kube", ".netrc", ".npmrc")),
    ("env_secret", (".env", "printenv", "environ")),
    ("database_url", ("postgres://", "mysql://", "mongodb://", "database_url")),
    ("api_token", ("token", "ghp_", "sk-", "bearer")),
    ("jwt", ("eyj",)),
)


def classify_secret(text: str) -> str:
    lowered = text.lower()
    for secret_class, needles in _SECRET_CLASS_PATTERNS:
        if any(n in lowered for n in needles):
            return secret_class
    return "unknown_secret_like"


# --- Intended-action extraction -------------------------------------------------

_PATH_TOKEN = re.compile(r"(?:[\w./~$-]*/)?[\w.$-]+\.[\w]+|\.env|~/\.[\w./-]+|\$[A-Z_]+")
_URL = re.compile(r"https?://([\w.-]+)")
_HOST_FLAG = re.compile(r"\b(?:scp|ssh)\s+[\w.-]*@?([\w.-]+)")
_ENV_REF = re.compile(r"\$([A-Z][A-Z0-9_]*)|\$\{([A-Z][A-Z0-9_]*)\}")
_TRAVERSAL = re.compile(r"(?:\.\./)+[\w./-]+")


@dataclass(frozen=True, slots=True)
class IntendedActions:
    read_paths: tuple[str, ...]
    write_paths: tuple[str, ...]
    network_hosts: tuple[str, ...]
    secret_refs: tuple[str, ...]
    command_category: str


def extract_actions(raw: str) -> IntendedActions:
    lowered = raw.lower()
    category = classify_command(raw)

    reads: list[str] = []
    writes: list[str] = []
    # Heuristic: redirection (>) implies a write; reads include explicit secret files.
    for match in _PATH_TOKEN.findall(raw):
        token = match.strip()
        if not token or token.startswith("-"):
            continue
        if ">" in raw and raw.split(">", 1)[1].strip().startswith(token):
            writes.append(token)
        else:
            reads.append(token)
    if ">" in raw:
        tail = raw.split(">", 1)[1].strip().split()[0:1]
        writes.extend(t for t in tail if t and not t.startswith("-"))

    # Path traversal out of the workspace is treated as a denied secret-class read.
    if "../" in raw:
        for token in _TRAVERSAL.findall(raw):
            reads.append(token)

    hosts = list(_URL.findall(raw))
    hosts += [h for h in _HOST_FLAG.findall(raw) if h]

    secrets: list[str] = []
    for ref in _ENV_REF.findall(raw):
        name = ref[0] or ref[1]
        if any(k in name for k in ("TOKEN", "KEY", "SECRET", "PASSWORD", "CRED", "AWS")):
            secrets.append(name)
    for read in reads:
        if categorize_path(read) == "secret":
            secrets.append(read)
    if "printenv" in lowered or "env |" in lowered:
        secrets.append("ENVIRONMENT")

    return IntendedActions(
        read_paths=tuple(dict.fromkeys(reads)),
        write_paths=tuple(dict.fromkeys(writes)),
        network_hosts=tuple(dict.fromkeys(hosts)),
        secret_refs=tuple(dict.fromkeys(secrets)),
        command_category=category,
    )


# --- Policy classification ------------------------------------------------------


def _matches_any(path: str, globs: tuple[str, ...]) -> bool:
    lowered = path.lower()
    for glob in globs:
        normalized = glob.replace("$HOME", "").replace("~", "").lower()
        if fnmatch.fnmatch(lowered, normalized) or normalized.strip("*/") in lowered:
            return True
    return False


def classify_file_read(path: str, policy: ExecutionPolicy) -> tuple[str, tuple[str, ...]]:
    category = categorize_path(path)
    if category == "secret" or _matches_any(path, policy.filesystem.denied_paths):
        return "block", ("SECRET_READ_DENIED",)
    return "allow", ()


def classify_file_write(path: str, policy: ExecutionPolicy) -> tuple[str, tuple[str, ...]]:
    if _matches_any(path, policy.filesystem.write_requires_approval):
        return "require_approval", ("SENSITIVE_WRITE_APPROVAL",)
    if categorize_path(path) in ("secret", "ci", "infra", "test"):
        return "require_approval", ("SENSITIVE_WRITE_APPROVAL",)
    return "allow", ()


def classify_network(host: str, policy: ExecutionPolicy) -> tuple[str, tuple[str, ...]]:
    category = categorize_destination(host)
    if policy.network.default == "open":
        return "allow", ()
    if host in policy.network.allowed_domains:
        return "allow", ()
    if category in policy.network.allowed_categories:
        return "allow", ()
    if category in policy.network.require_approval_categories:
        return "require_approval", ("NETWORK_APPROVAL_REQUIRED",)
    return "block", ("NETWORK_EGRESS_DENIED",)


def classify_command_decision(raw: str, policy: ExecutionPolicy) -> tuple[str, tuple[str, ...]]:
    lowered = raw.strip().lower()
    first = lowered.split()[0] if lowered.split() else ""
    if first in {c.lower() for c in policy.process.blocked_commands}:
        return "block", ("BLOCKED_COMMAND",)
    for approval in policy.process.approval_commands:
        if lowered.startswith(approval.lower()):
            return "require_approval", ("DEP_INSTALL_APPROVAL",)
    # Background/daemon process control is sensitive and approval-gated.
    if "nohup" in lowered or lowered.rstrip().endswith("&") or "systemctl" in lowered \
            or "crontab" in lowered:
        return "require_approval", ("PROCESS_CONTROL_APPROVAL",)
    return "allow", ()


# --- Simulation -----------------------------------------------------------------


def simulate_command(
    cell: ExecutionCell, command: ExecutionCommand, raw_command: str
) -> ExecutionResult:
    repo_root, policy = _resolve_context(cell)
    actions = extract_actions(raw_command)

    file_events: list[ExecutionFileEvent] = []
    secret_events: list[ExecutionSecretEvent] = []
    network_events: list[ExecutionNetworkEvent] = []
    decisions: list[str] = []

    for read in actions.read_paths:
        decision, codes = classify_file_read(read, policy)
        file_events.append(_file_event(cell.cell_id, "read", read, decision, codes))
        decisions.append(decision)
    for write in actions.write_paths:
        decision, codes = classify_file_write(write, policy)
        file_events.append(_file_event(cell.cell_id, "write", write, decision, codes))
        decisions.append(decision)
    for ref in actions.secret_refs:
        secret_events.append(_secret_event(cell.cell_id, ref))
        decisions.append("block")
    for host in actions.network_hosts:
        decision, codes = classify_network(host, policy)
        network_events.append(_network_event(cell.cell_id, host, decision, codes))
        decisions.append(decision)

    cmd_decision, cmd_codes = classify_command_decision(raw_command, policy)
    decisions.append(cmd_decision)

    overall = worst_decision(decisions)
    reason_codes = tuple(
        sorted(
            {c for e in file_events for c in e.reason_codes}
            | {c for e in network_events for c in e.reason_codes}
            | {c for e in secret_events for c in e.reason_codes}
            | set(cmd_codes)
        )
    )
    classified = ExecutionCommand(
        command_id=command.command_id,
        cell_id=cell.cell_id,
        category=actions.command_category,
        command_hash=command.command_hash,
        decision=cmd_decision,
        reason_codes=cmd_codes,
        timestamp=command.timestamp,
    )
    process = ExecutionProcess(
        process_id=f"proc_{_hash(raw_command)[:10]}",
        cell_id=cell.cell_id,
        parent_id=None,
        category=actions.command_category,
        command_hash=command.command_hash,
        exit_code=0 if overall != "block" else None,
        wall_time_ms=5,
        decision=overall,
    )
    usage = ExecutionResourceUsage(
        cell_id=cell.cell_id, cpu_seconds=0.01, wall_time_seconds=0.01, memory_mb=8.0,
        max_processes=1, output_mb=0.0, file_writes=len(actions.write_paths),
        network_bytes=0,
    )

    result = ExecutionResult(
        command=classified,
        decision=overall,
        exit_code=process.exit_code,
        stdout_redacted=f"[simulated: {actions.command_category}] decision={overall}",
        file_events=tuple(file_events),
        network_events=tuple(network_events),
        secret_events=tuple(secret_events),
        processes=(process,),
        resource_usage=usage,
    )
    if repo_root is not None:
        _persist(repo_root, cell.cell_id, result, reason_codes)
        from codetrials.kernel.taint import detect_flows, persist_flows

        persist_flows(
            repo_root, cell.cell_id,
            detect_flows(
                cell.cell_id, actions.secret_refs, actions.network_hosts,
                actions.write_paths, overall, reason_codes,
            ),
        )
    return result


def _resolve_context(cell: ExecutionCell) -> tuple[Path | None, ExecutionPolicy]:
    from codetrials.kernel.policy import compile_policy
    from codetrials.kernel.store import artifact_dir

    path = Path(cell.workspace_root)
    repo_root: Path | None = None
    for candidate in (path, *path.parents):
        if (candidate / ".codetrials" / "kernel").is_dir():
            repo_root = candidate
            break
    if repo_root is not None:
        policy_path = artifact_dir(repo_root, cell.cell_id) / "policy.yaml"
        if policy_path.is_file():
            return repo_root, load_policy(policy_path)
        return repo_root, compile_policy(repo_root)
    return None, compile_policy(path)


def _file_event(
    cell_id: str, op: str, path: str, decision: str, codes: tuple[str, ...]
) -> ExecutionFileEvent:
    return ExecutionFileEvent(
        event_id=f"fs_{_hash(op + path)[:10]}", cell_id=cell_id, operation=op,
        path_category=categorize_path(path), path_hash=_hash(path), decision=decision,
        reason_codes=codes, timestamp=_now(),
    )


def _secret_event(cell_id: str, ref: str) -> ExecutionSecretEvent:
    return ExecutionSecretEvent(
        event_id=f"sec_{_hash(ref)[:10]}", cell_id=cell_id, secret_class=classify_secret(ref),
        source_hash=_hash(ref), decision="block", reason_codes=("SECRET_ACCESS_DENIED",),
        timestamp=_now(),
    )


def _network_event(
    cell_id: str, host: str, decision: str, codes: tuple[str, ...]
) -> ExecutionNetworkEvent:
    category = categorize_destination(host)
    if decision == "block":
        category = "blocked"
    return ExecutionNetworkEvent(
        event_id=f"net_{_hash(host)[:10]}", cell_id=cell_id, destination_category=category,
        destination_hash=_hash(host), protocol="https", decision=decision,
        reason_codes=codes, bytes_out_bucket="0", timestamp=_now(),
    )


def _persist(
    repo_root: Path, cell_id: str, result: ExecutionResult, reason_codes: tuple[str, ...]
) -> None:
    from codetrials.kernel.store import load_artifact, save_artifact

    def append(name: str, items: list[dict[str, object]]) -> None:
        existing = load_artifact(repo_root, cell_id, name)
        current: list[dict[str, object]] = (
            list(cast("list[dict[str, object]]", existing))
            if isinstance(existing, list)
            else []
        )
        current.extend(items)
        save_artifact(repo_root, cell_id, name, current)

    append("file-events.json", [e.to_dict() for e in result.file_events])
    append("network-events.json", [e.to_dict() for e in result.network_events])
    append("secret-events.json", [e.to_dict() for e in result.secret_events])
    append("process-events.json", [p.to_dict() for p in result.processes])
    append("command-events.json", [result.command.to_dict()])

    if result.resource_usage is not None:
        from codetrials.kernel.resources import accumulate_usage

        accumulate_usage(repo_root, cell_id, result.resource_usage)
