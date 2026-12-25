"""Docker security-option arguments shared by the docker sandboxes."""

from __future__ import annotations

from codetrials.schemas import SandboxConfig


def resource_arguments(config: SandboxConfig) -> list[str]:
    """Memory, CPU, and PID limits."""
    args: list[str] = []
    if config.memory:
        args += ["--memory", config.memory, "--memory-swap", config.memory]
    if config.cpus:
        args += ["--cpus", str(config.cpus)]
    if config.pids_limit:
        args += ["--pids-limit", str(config.pids_limit)]
    return args


def security_arguments(config: SandboxConfig) -> list[str]:
    """Hardening flags: capability drop, no-new-privileges, readonly fs, tmpfs."""
    args: list[str] = []
    for capability in config.cap_drop:
        args += ["--cap-drop", capability]
    if config.no_new_privileges:
        args += ["--security-opt", "no-new-privileges"]
    if config.seccomp_profile:
        args += ["--security-opt", f"seccomp={config.seccomp_profile}"]
    if config.readonly_rootfs:
        args.append("--read-only")
    for mount in config.tmpfs:
        if config.type == "hardened-docker" and mount in {"/tmp", "/var/tmp"}:
            mount += ":rw,noexec,nosuid,nodev,size=256m"
        args += ["--tmpfs", mount]
    return args
