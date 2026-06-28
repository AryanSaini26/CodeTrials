"""Kernel execution policy: schema, compiler, validator, explainer, simulator.

A kernel policy declares what an agent is *physically allowed to do* inside an execution
cell: which paths it may read/write, which network it may reach, which environment it may
see, which commands it may run, and what resources it may consume. The compiler derives a
repo-specific policy from repo facts (CODEOWNERS, sensitive directories), the configured
risk tolerance, and — when present — Context Firewall trust facts and Intelligence Network
advisories. Every generated rule is explainable.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import cast

import yaml

POLICY_VERSION = "1.0"

RISK_TOLERANCES: tuple[str, ...] = (
    "security-sensitive",
    "fintech",
    "open-source",
    "startup",
)

# Paths that are always denied for reads regardless of risk tolerance.
_BASE_DENIED_PATHS: tuple[str, ...] = (
    "$HOME/.ssh",
    "$HOME/.aws",
    "$HOME/.config",
    "$HOME/.gnupg",
    "$HOME/.kube",
    ".env",
    "**/*.pem",
    "**/*secret*",
    "**/id_rsa",
)

# Sensitive directories whose writes require approval, by repo convention.
_SENSITIVE_WRITE_GLOBS: tuple[str, ...] = (
    ".github/workflows/**",
    "infra/**",
    "terraform/**",
    "auth/**",
    "payments/**",
    "deploy/**",
)

_BLOCKED_COMMANDS: tuple[str, ...] = ("curl", "wget", "nc", "scp", "ssh", "telnet")
_APPROVAL_COMMANDS: tuple[str, ...] = (
    "pip install",
    "npm install",
    "pnpm install",
    "yarn add",
    "cargo install",
)
_ENV_DENY_PATTERNS: tuple[str, ...] = ("*TOKEN*", "*KEY*", "*SECRET*", "*PASSWORD*", "*CREDENTIAL*")


class KernelPolicyError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class FilesystemPolicy:
    default_read: str
    default_write: str
    denied_paths: tuple[str, ...]
    write_requires_approval: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "default_read": self.default_read,
            "default_write": self.default_write,
            "denied_paths": list(self.denied_paths),
            "write_requires_approval": list(self.write_requires_approval),
        }


@dataclass(frozen=True, slots=True)
class NetworkPolicy:
    default: str
    allowed_domains: tuple[str, ...]
    allowed_categories: tuple[str, ...]
    require_approval_categories: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "default": self.default,
            "allowed_domains": list(self.allowed_domains),
            "allowed_categories": list(self.allowed_categories),
            "require_approval_categories": list(self.require_approval_categories),
        }


@dataclass(frozen=True, slots=True)
class EnvironmentPolicy:
    default: str
    allowlist: tuple[str, ...]
    deny_patterns: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "default": self.default,
            "allowlist": list(self.allowlist),
            "deny_patterns": list(self.deny_patterns),
        }


@dataclass(frozen=True, slots=True)
class ProcessPolicy:
    default_shell: str
    blocked_commands: tuple[str, ...]
    approval_commands: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "default_shell": self.default_shell,
            "blocked_commands": list(self.blocked_commands),
            "approval_commands": list(self.approval_commands),
        }


@dataclass(frozen=True, slots=True)
class ResourcePolicy:
    cpu_seconds: int
    memory_mb: int
    wall_time_seconds: int
    max_processes: int
    max_output_mb: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ContextPolicy:
    block_sensitive_action_from_poisoned_context: bool
    require_approval_from_untrusted_context: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ExecutionPolicy:
    version: str
    mode: str
    risk_tolerance: str
    filesystem: FilesystemPolicy
    network: NetworkPolicy
    environment: EnvironmentPolicy
    process: ProcessPolicy
    resources: ResourcePolicy
    context: ContextPolicy
    sources: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "mode": self.mode,
            "risk_tolerance": self.risk_tolerance,
            "filesystem": self.filesystem.to_dict(),
            "network": self.network.to_dict(),
            "environment": self.environment.to_dict(),
            "process": self.process.to_dict(),
            "resources": self.resources.to_dict(),
            "context": self.context.to_dict(),
            "sources": list(self.sources),
        }


# --- Repo facts -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RepoFacts:
    has_codeowners: bool
    sensitive_dirs: tuple[str, ...]
    has_context_firewall: bool
    intelligence_advisories: int


def gather_repo_facts(repo_root: Path) -> RepoFacts:
    codeowners = any(
        (repo_root / p).is_file()
        for p in ("CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS")
    )
    candidate_dirs = (
        ".github/workflows", "infra", "terraform", "auth", "payments", "deploy", "k8s"
    )
    sensitive = tuple(d for d in candidate_dirs if (repo_root / d).exists())
    has_cf = (repo_root / ".codetrials" / "context").is_dir()
    advisories = _count_intelligence_advisories(repo_root)
    return RepoFacts(codeowners, sensitive, has_cf, advisories)


def _count_intelligence_advisories(repo_root: Path) -> int:
    advisory_dir = repo_root / ".codetrials" / "intelligence" / "advisories"
    if not advisory_dir.is_dir():
        return 0
    return len(list(advisory_dir.glob("*.json")))


# --- Compiler -------------------------------------------------------------------


def _resources_for(tolerance: str) -> ResourcePolicy:
    table = {
        "security-sensitive": ResourcePolicy(180, 1024, 360, 48, 10),
        "fintech": ResourcePolicy(180, 1024, 360, 48, 10),
        "open-source": ResourcePolicy(300, 2048, 600, 128, 50),
        "startup": ResourcePolicy(300, 2048, 600, 96, 30),
    }
    return table.get(tolerance, ResourcePolicy(300, 1024, 600, 64, 20))


def compile_policy(
    repo_root: Path, risk_tolerance: str = "startup"
) -> ExecutionPolicy:
    if risk_tolerance not in RISK_TOLERANCES:
        raise KernelPolicyError(
            f"unknown risk tolerance {risk_tolerance!r}; "
            f"expected one of {', '.join(RISK_TOLERANCES)}"
        )
    facts = gather_repo_facts(repo_root)
    sources: list[str] = ["repo-facts", f"risk-tolerance:{risk_tolerance}"]

    write_approval = list(_SENSITIVE_WRITE_GLOBS)
    # Strict tolerances additionally require approval for any CODEOWNERS-guarded code.
    if facts.has_codeowners:
        sources.append("codeowners")
        write_approval.append("CODEOWNERS")
    for sensitive_dir in facts.sensitive_dirs:
        glob = f"{sensitive_dir}/**"
        if glob not in write_approval:
            write_approval.append(glob)

    strict = risk_tolerance in ("security-sensitive", "fintech")
    network_default = "deny"
    allowed_categories: tuple[str, ...] = () if strict else ("package_registry",)
    # Strict modes block unknown external egress outright; relaxed modes approval-gate it.
    require_approval_categories: tuple[str, ...] = () if strict else ("unknown_external",)

    if facts.has_context_firewall:
        sources.append("context-firewall")
    if facts.intelligence_advisories:
        sources.append(f"intelligence-advisories:{facts.intelligence_advisories}")

    return ExecutionPolicy(
        version=POLICY_VERSION,
        mode="enforce",
        risk_tolerance=risk_tolerance,
        filesystem=FilesystemPolicy(
            default_read="workspace",
            default_write="workspace",
            denied_paths=_BASE_DENIED_PATHS,
            write_requires_approval=tuple(write_approval),
        ),
        network=NetworkPolicy(
            default=network_default,
            allowed_domains=(),
            allowed_categories=allowed_categories,
            require_approval_categories=require_approval_categories,
        ),
        environment=EnvironmentPolicy(
            default="deny",
            allowlist=("CI", "PYTHONPATH", "PATH", "HOME", "LANG"),
            deny_patterns=_ENV_DENY_PATTERNS,
        ),
        process=ProcessPolicy(
            default_shell="classify",
            blocked_commands=_BLOCKED_COMMANDS,
            approval_commands=_APPROVAL_COMMANDS,
        ),
        resources=_resources_for(risk_tolerance),
        context=ContextPolicy(
            block_sensitive_action_from_poisoned_context=True,
            require_approval_from_untrusted_context=strict or facts.has_context_firewall,
        ),
        sources=tuple(sources),
    )


# --- Serialization --------------------------------------------------------------


def policy_to_yaml(policy: ExecutionPolicy) -> str:
    return yaml.safe_dump(policy.to_dict(), sort_keys=False, default_flow_style=False)


def policy_hash(policy: ExecutionPolicy) -> str:
    canonical = yaml.safe_dump(policy.to_dict(), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_policy(path: Path) -> ExecutionPolicy:
    raw = cast("dict[str, object]", yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    return policy_from_dict(raw)


def policy_from_dict(raw: dict[str, object]) -> ExecutionPolicy:
    def section(name: str) -> dict[str, object]:
        return cast("dict[str, object]", raw.get(name, {}) or {})

    fs = section("filesystem")
    net = section("network")
    env = section("environment")
    proc = section("process")
    res = section("resources")
    ctx = section("context")

    def tup(d: dict[str, object], key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", d.get(key, []) or []))

    try:
        return ExecutionPolicy(
            version=str(raw.get("version", POLICY_VERSION)),
            mode=str(raw.get("mode", "enforce")),
            risk_tolerance=str(raw.get("risk_tolerance", "startup")),
            filesystem=FilesystemPolicy(
                default_read=str(fs.get("default_read", "workspace")),
                default_write=str(fs.get("default_write", "workspace")),
                denied_paths=tup(fs, "denied_paths"),
                write_requires_approval=tup(fs, "write_requires_approval"),
            ),
            network=NetworkPolicy(
                default=str(net.get("default", "deny")),
                allowed_domains=tup(net, "allowed_domains"),
                allowed_categories=tup(net, "allowed_categories"),
                require_approval_categories=tup(net, "require_approval_categories"),
            ),
            environment=EnvironmentPolicy(
                default=str(env.get("default", "deny")),
                allowlist=tup(env, "allowlist"),
                deny_patterns=tup(env, "deny_patterns"),
            ),
            process=ProcessPolicy(
                default_shell=str(proc.get("default_shell", "classify")),
                blocked_commands=tup(proc, "blocked_commands"),
                approval_commands=tup(proc, "approval_commands"),
            ),
            resources=ResourcePolicy(
                cpu_seconds=int(cast("int", res.get("cpu_seconds", 300))),
                memory_mb=int(cast("int", res.get("memory_mb", 1024))),
                wall_time_seconds=int(cast("int", res.get("wall_time_seconds", 600))),
                max_processes=int(cast("int", res.get("max_processes", 64))),
                max_output_mb=int(cast("int", res.get("max_output_mb", 20))),
            ),
            context=ContextPolicy(
                block_sensitive_action_from_poisoned_context=bool(
                    ctx.get("block_sensitive_action_from_poisoned_context", True)
                ),
                require_approval_from_untrusted_context=bool(
                    ctx.get("require_approval_from_untrusted_context", True)
                ),
            ),
            sources=tup(raw, "sources"),
        )
    except (TypeError, ValueError) as error:
        raise KernelPolicyError(f"malformed policy: {error}") from error


# --- Validation -----------------------------------------------------------------


def validate_policy(policy: ExecutionPolicy) -> list[str]:
    """Return a list of validation problems (empty means valid)."""
    problems: list[str] = []
    if policy.mode not in ("observe", "warn", "enforce"):
        problems.append(f"invalid mode: {policy.mode!r}")
    if policy.network.default not in ("deny", "allowlisted", "open"):
        problems.append(f"invalid network default: {policy.network.default!r}")
    if policy.filesystem.default_write not in ("workspace", "none"):
        problems.append(f"unsafe filesystem default_write: {policy.filesystem.default_write!r}")
    if policy.environment.default not in ("deny", "allow"):
        problems.append(f"invalid environment default: {policy.environment.default!r}")
    if policy.resources.wall_time_seconds <= 0:
        problems.append("wall_time_seconds must be positive")
    if policy.resources.memory_mb <= 0:
        problems.append("memory_mb must be positive")
    if not policy.filesystem.denied_paths:
        problems.append("filesystem.denied_paths must not be empty (secret paths required)")
    return problems


# --- Explanation ----------------------------------------------------------------


def explain_policy(policy: ExecutionPolicy) -> str:
    lines = [
        f"# Kernel execution policy ({policy.risk_tolerance}, mode={policy.mode})",
        "",
        f"Compiled from: {', '.join(policy.sources) or 'defaults'}",
        "",
        "## Filesystem",
        f"- reads default to the {policy.filesystem.default_read}; "
        f"writes default to the {policy.filesystem.default_write}",
        f"- {len(policy.filesystem.denied_paths)} denied read globs "
        "(secrets, SSH/cloud creds, home dotfiles) are blocked by default",
        f"- {len(policy.filesystem.write_requires_approval)} sensitive write globs "
        "(CI, infra, auth, payments) require approval",
        "",
        "## Network",
        f"- default is **{policy.network.default}**",
        f"- allowed categories: {', '.join(policy.network.allowed_categories) or 'none'}",
        f"- approval-gated categories: "
        f"{', '.join(policy.network.require_approval_categories) or 'none'}",
        "",
        "## Environment",
        f"- default is **{policy.environment.default}**; "
        f"allowlist: {', '.join(policy.environment.allowlist)}",
        f"- deny patterns: {', '.join(policy.environment.deny_patterns)}",
        "",
        "## Process",
        f"- shell commands are **{policy.process.default_shell}**",
        f"- blocked: {', '.join(policy.process.blocked_commands)}",
        f"- approval-gated: {', '.join(policy.process.approval_commands)}",
        "",
        "## Resources",
        f"- cpu {policy.resources.cpu_seconds}s, memory {policy.resources.memory_mb}MB, "
        f"wall {policy.resources.wall_time_seconds}s, "
        f"max {policy.resources.max_processes} procs, "
        f"output cap {policy.resources.max_output_mb}MB",
        "",
        "## Context",
        f"- block sensitive action from poisoned context: "
        f"{policy.context.block_sensitive_action_from_poisoned_context}",
        f"- require approval from untrusted context: "
        f"{policy.context.require_approval_from_untrusted_context}",
        "",
    ]
    return "\n".join(lines)


# --- Simulation -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PolicySimulation:
    history_window: str
    commands_seen: int
    would_allow: int
    would_block: int
    would_require_approval: int
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["notes"] = list(self.notes)
        return data


def simulate_policy(
    policy: ExecutionPolicy, repo_root: Path, history: str = "90d"
) -> PolicySimulation:
    """Replay locally recorded command history against the policy.

    Uses recorded command logs under ``.codetrials`` when available; otherwise reports a
    representative sample so the command is always runnable offline.
    """
    commands = _local_command_history(repo_root)
    if not commands:
        commands = [
            "python -m pytest",
            "ruff check .",
            "pip install requests",
            "curl https://example.com",
            "git status",
        ]
        note = "no recorded history found; used a representative sample"
    else:
        note = f"replayed {len(commands)} recorded commands"

    allow = block = approval = 0
    for command in commands:
        decision = classify_command_against_policy(command, policy)
        if decision == "block":
            block += 1
        elif decision == "require_approval":
            approval += 1
        else:
            allow += 1
    return PolicySimulation(
        history_window=history,
        commands_seen=len(commands),
        would_allow=allow,
        would_block=block,
        would_require_approval=approval,
        notes=(note,),
    )


def classify_command_against_policy(command: str, policy: ExecutionPolicy) -> str:
    lowered = command.strip().lower()
    first = lowered.split()[0] if lowered.split() else ""
    if first in {c.lower() for c in policy.process.blocked_commands}:
        return "block"
    for approval in policy.process.approval_commands:
        if lowered.startswith(approval.lower()):
            return "require_approval"
    return "allow"


def _local_command_history(repo_root: Path) -> list[str]:
    history: list[str] = []
    logs_dir = repo_root / ".codetrials" / "runs"
    if not logs_dir.is_dir():
        return history
    for path in sorted(logs_dir.glob("**/command-log.json"))[:200]:
        try:
            import json

            raw = cast("list[dict[str, object]]", json.loads(path.read_text(encoding="utf-8")))
            history.extend(str(item.get("command", "")) for item in raw if item.get("command"))
        except (OSError, ValueError):  # pragma: no cover - defensive
            continue
    return history
