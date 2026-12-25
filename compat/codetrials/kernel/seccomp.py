"""Seccomp profile compiler.

Generates a Docker-compatible seccomp profile from a kernel policy: a safe baseline syscall
allowlist with dangerous syscalls denied. The profile is one defense layer among many — it
is explicitly *not* a complete sandbox on its own. Generation is platform-independent;
enforcement only applies on Linux hosts that support seccomp.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.kernel.policy import ExecutionPolicy

# A conservative baseline allowlist covering common build/test tooling.
_BASELINE_SYSCALLS: tuple[str, ...] = (
    "read", "write", "open", "openat", "close", "stat", "fstat", "lstat", "lseek",
    "mmap", "mprotect", "munmap", "brk", "rt_sigaction", "rt_sigprocmask", "ioctl",
    "access", "pipe", "pipe2", "select", "poll", "dup", "dup2", "dup3", "fcntl",
    "getcwd", "chdir", "rename", "mkdir", "rmdir", "unlink", "unlinkat", "readlink",
    "getdents", "getdents64", "getpid", "getppid", "getuid", "geteuid", "getgid",
    "getegid", "clone", "clone3", "execve", "execveat", "wait4", "exit", "exit_group",
    "futex", "sched_yield", "nanosleep", "clock_gettime", "gettimeofday", "uname",
    "fchmod", "fchmodat", "newfstatat", "epoll_create1", "epoll_ctl", "epoll_wait",
    "set_robust_list", "set_tid_address", "prlimit64", "getrandom", "statx",
)

# Syscalls that are dangerous to grant inside an execution cell.
_DENIED_SYSCALLS: tuple[str, ...] = (
    "ptrace", "mount", "umount", "umount2", "reboot", "swapon", "swapoff",
    "init_module", "finit_module", "delete_module", "kexec_load", "bpf",
    "setns", "unshare", "pivot_root", "chroot", "acct", "settimeofday", "clock_settime",
    "process_vm_readv", "process_vm_writev",
)

# Network syscalls — only included when policy permits network.
_NETWORK_SYSCALLS: tuple[str, ...] = (
    "socket", "connect", "bind", "listen", "accept", "accept4", "sendto", "recvfrom",
    "sendmsg", "recvmsg", "getsockname", "getpeername", "getsockopt", "setsockopt",
)

SECCOMP_VERSION = "1.0"


def compile_seccomp_profile(policy: ExecutionPolicy) -> dict[str, object]:
    allowed = list(_BASELINE_SYSCALLS)
    if policy.network.default == "open":
        allowed += list(_NETWORK_SYSCALLS)
    return {
        "defaultAction": "SCMP_ACT_ERRNO",
        "defaultErrnoRet": 1,
        "archMap": [
            {"architecture": "SCMP_ARCH_X86_64",
             "subArchitectures": ["SCMP_ARCH_X86", "SCMP_ARCH_X32"]},
            {"architecture": "SCMP_ARCH_AARCH64", "subArchitectures": ["SCMP_ARCH_ARM"]},
        ],
        "syscalls": [
            {"names": sorted(set(allowed)), "action": "SCMP_ACT_ALLOW"},
            {"names": list(_DENIED_SYSCALLS), "action": "SCMP_ACT_ERRNO"},
        ],
        "_codetrials": {
            "version": SECCOMP_VERSION,
            "note": "Seccomp is one layer of defense, not a complete sandbox.",
            "network_allowed": policy.network.default == "open",
        },
    }


def seccomp_to_json(profile: dict[str, object]) -> str:
    return json.dumps(profile, indent=2) + "\n"


def load_seccomp_profile(path: Path) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))


def validate_seccomp_profile(profile: dict[str, object]) -> list[str]:
    problems: list[str] = []
    if profile.get("defaultAction") != "SCMP_ACT_ERRNO":
        problems.append("defaultAction should be SCMP_ACT_ERRNO (deny-by-default)")
    syscalls = profile.get("syscalls")
    if not isinstance(syscalls, list) or not syscalls:
        problems.append("syscalls must be a non-empty list")
        return problems
    allow_names: set[str] = set()
    for rule in cast("list[dict[str, object]]", syscalls):
        if rule.get("action") == "SCMP_ACT_ALLOW":
            allow_names |= set(cast("list[str]", rule.get("names", [])))
    if "read" not in allow_names or "write" not in allow_names:
        problems.append("baseline read/write must be allowed")
    # Dangerous syscalls must never be in the allow set.
    leaked = set(_DENIED_SYSCALLS) & allow_names
    if leaked:
        problems.append(f"dangerous syscalls allowed: {', '.join(sorted(leaked))}")
    return problems


def explain_seccomp_profile(profile: dict[str, object]) -> str:
    syscalls = cast("list[dict[str, object]]", profile.get("syscalls", []))
    allow = sum(
        len(cast("list[str]", r.get("names", [])))
        for r in syscalls if r.get("action") == "SCMP_ACT_ALLOW"
    )
    deny = sum(
        len(cast("list[str]", r.get("names", [])))
        for r in syscalls if r.get("action") == "SCMP_ACT_ERRNO"
    )
    meta = cast("dict[str, object]", profile.get("_codetrials", {}))
    lines = [
        "# Seccomp profile",
        "",
        f"Default action: {profile.get('defaultAction')} (deny-by-default)",
        f"Allowed syscalls: {allow}",
        f"Explicitly denied syscalls: {deny}",
        f"Network syscalls allowed: {meta.get('network_allowed', False)}",
        "",
        "## Limitations",
        "- Seccomp filters syscalls but does not isolate the filesystem or network by itself.",
        "- Architecture coverage is x86_64 and aarch64; other arches fall back to deny.",
        "- Use a container or microVM backend for process and mount isolation.",
        "",
    ]
    return "\n".join(lines)
