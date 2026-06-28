"""Container argument generation for the local-container and hardened backends.

Builds the ``docker``/``podman`` run arguments that enforce the kernel policy at the
container layer: a scoped workspace mount, network disabled by default, an explicit
environment allowlist, resource limits, no host-home mount, and no Docker-socket mount.
The hardened profile additionally drops all capabilities, sets no-new-privileges, a
read-only rootfs, a tmpfs workspace, a PID limit, and an optional seccomp profile.

Generation is pure and testable without Docker installed.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from codetrials.kernel.policy import ExecutionPolicy

_DEFAULT_IMAGE = "python:3.12-slim"


@dataclass(frozen=True, slots=True)
class ContainerConfig:
    runtime: str  # docker | podman
    image: str
    args: tuple[str, ...]
    hardened: bool
    network_disabled: bool
    passed_env: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "runtime": self.runtime,
            "image": self.image,
            "args": list(self.args),
            "hardened": self.hardened,
            "network_disabled": self.network_disabled,
            "passed_env": list(self.passed_env),
        }


def detect_runtime() -> str | None:
    for name in ("docker", "podman"):
        if shutil.which(name) is not None:
            return name
    return None


def runtime_available(runtime: str | None = None) -> bool:
    runtime = runtime or detect_runtime()
    if runtime is None:
        return False
    try:
        completed = subprocess.run(
            [runtime, "info"], check=False, capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return completed.returncode == 0


def _env_allowlist(policy: ExecutionPolicy) -> tuple[str, ...]:
    # Environment is deny-by-default; only the policy allowlist is forwarded, and never
    # any name matching a deny pattern (defense in depth).
    deny = tuple(p.strip("*").upper() for p in policy.environment.deny_patterns)
    allowed = tuple(
        name for name in policy.environment.allowlist
        if not any(token and token in name.upper() for token in deny)
    )
    return allowed


def build_container_config(
    workspace: Path,
    policy: ExecutionPolicy,
    *,
    hardened: bool = False,
    image: str = _DEFAULT_IMAGE,
    runtime: str | None = None,
    seccomp_profile: Path | None = None,
    allow_network: bool = False,
) -> ContainerConfig:
    runtime = runtime or detect_runtime() or "docker"
    workspace = workspace.resolve()
    network_disabled = not (allow_network or policy.network.default == "open")

    args: list[str] = ["run", "--rm", "--workdir", "/workspace"]
    # Scoped workspace mount only. Read-only rootfs uses rw workspace via tmpfs/bind.
    mount_mode = "rw"
    args += ["--volume", f"{workspace}:/workspace:{mount_mode}"]

    # Never mount the host home or the Docker socket.
    # (We simply never add them; this comment documents the invariant.)

    if network_disabled:
        args += ["--network", "none"]

    # Environment: deny-by-default; forward only the allowlist.
    passed_env = _env_allowlist(policy)
    for name in passed_env:
        args += ["--env", name]

    # Resource limits.
    args += ["--memory", f"{policy.resources.memory_mb}m"]
    args += ["--cpus", str(max(1, policy.resources.cpu_seconds // 60))]
    args += ["--pids-limit", str(policy.resources.max_processes)]

    if hardened:
        args += ["--cap-drop", "ALL"]
        args += ["--security-opt", "no-new-privileges"]
        args += ["--read-only"]
        args += ["--tmpfs", "/tmp:rw,noexec,nosuid,size=64m"]
        if seccomp_profile is not None:
            args += ["--security-opt", f"seccomp={seccomp_profile}"]

    args.append(image)

    return ContainerConfig(
        runtime=runtime,
        image=image,
        args=tuple(args),
        hardened=hardened,
        network_disabled=network_disabled,
        passed_env=passed_env,
    )


_HARDENING_FLAGS = (
    ("cap-drop ALL", "--cap-drop", "drops all Linux capabilities"),
    ("no-new-privileges", "no-new-privileges", "blocks privilege escalation via setuid"),
    ("read-only rootfs", "--read-only", "root filesystem is immutable"),
    ("tmpfs /tmp", "--tmpfs", "writable scratch is noexec/nosuid and size-capped"),
    ("network none", "--network", "no network namespace by default"),
    ("pid limit", "--pids-limit", "caps the number of processes"),
    ("memory limit", "--memory", "caps memory"),
    ("seccomp profile", "seccomp=", "restricts syscalls (when supported)"),
)


def hardening_report_markdown(config: ContainerConfig) -> str:
    flat = " ".join(config.args)
    lines = [
        "# Kernel hardened-container report",
        "",
        f"Runtime: {config.runtime} · image: {config.image} · "
        f"hardened: {config.hardened}",
        "",
        "| Setting | Active | Effect |",
        "| --- | --- | --- |",
    ]
    for label, needle, effect in _HARDENING_FLAGS:
        active = needle in flat
        lines.append(f"| {label} | {'yes' if active else 'no'} | {effect} |")
    lines += [
        "",
        f"Host home mounted: {'yes' if mounts_host_home(config) else 'no'}",
        f"Docker socket mounted: {'yes' if mounts_docker_socket(config) else 'no'}",
        f"Forwarded env: {', '.join(config.passed_env) or 'none'}",
        "",
        "_Hardening reduces blast radius; it is not a perfect isolation boundary. "
        "Use gvisor-runsc or firecracker-microvm for stronger guarantees._",
        "",
    ]
    return "\n".join(lines)


def active_hardening_settings(config: ContainerConfig) -> list[str]:
    flat = " ".join(config.args)
    return [label for label, needle, _ in _HARDENING_FLAGS if needle in flat]


def mounts_host_home(config: ContainerConfig) -> bool:
    home = str(Path.home())
    return any(home in arg and ":/workspace" not in arg for arg in config.args)


def mounts_docker_socket(config: ContainerConfig) -> bool:
    return any("docker.sock" in arg for arg in config.args)
