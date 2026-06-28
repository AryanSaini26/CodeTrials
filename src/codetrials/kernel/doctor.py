"""Kernel environment and backend capability detection.

``kernel doctor`` inspects the host (OS, Python, container runtimes, optional sandbox
backends, namespace/seccomp support, temp-dir safety, CodeTrials config) and reports
what the kernel can use. Every check degrades gracefully: a missing Docker, gVisor, or
Firecracker is reported as an informational/optional status, never a hard failure.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class DoctorCheck:
    name: str
    status: str  # ok | warn | info | fail
    detail: str
    optional: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _which(name: str) -> str | None:
    return shutil.which(name)


def _has_runtime(*names: str) -> str | None:
    for name in names:
        path = _which(name)
        if path is not None:
            return name
    return None


def run_doctor(repo_root: Path | None = None) -> list[DoctorCheck]:
    checks: list[DoctorCheck] = []

    checks.append(DoctorCheck("os", "ok", f"{platform.system()} {platform.release()}"))
    py = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_ok = sys.version_info[:2] >= (3, 12)
    checks.append(
        DoctorCheck("python", "ok" if py_ok else "warn", f"Python {py}")
    )

    docker = _has_runtime("docker")
    checks.append(
        DoctorCheck(
            "docker",
            "ok" if docker else "info",
            "docker available" if docker else "docker not found (local-container optional)",
            optional=True,
        )
    )
    podman = _has_runtime("podman")
    checks.append(
        DoctorCheck(
            "podman",
            "ok" if podman else "info",
            "podman available" if podman else "podman not found",
            optional=True,
        )
    )
    runsc = _has_runtime("runsc")
    checks.append(
        DoctorCheck(
            "gvisor-runsc",
            "ok" if runsc else "info",
            "runsc available" if runsc else "runsc not found (gvisor-runsc optional)",
            optional=True,
        )
    )
    firecracker = _has_runtime("firecracker")
    checks.append(
        DoctorCheck(
            "firecracker",
            "ok" if firecracker else "info",
            "firecracker available"
            if firecracker
            else "firecracker not found (firecracker-microvm experimental)",
            optional=True,
        )
    )
    kvm = Path("/dev/kvm").exists()
    checks.append(
        DoctorCheck(
            "kvm",
            "ok" if kvm else "info",
            "/dev/kvm present" if kvm else "/dev/kvm absent (microVM unavailable)",
            optional=True,
        )
    )
    jailer = _has_runtime("jailer")
    checks.append(
        DoctorCheck(
            "firecracker-jailer",
            "ok" if jailer else "info",
            "jailer available" if jailer else "jailer not found",
            optional=True,
        )
    )

    rootless = os.geteuid() != 0 if hasattr(os, "geteuid") else True
    checks.append(
        DoctorCheck(
            "rootless",
            "ok" if rootless else "warn",
            "running unprivileged" if rootless else "running as root (avoid for cells)",
        )
    )

    is_linux = platform.system() == "Linux"
    seccomp = is_linux and Path("/proc/sys/kernel/seccomp").exists()
    checks.append(
        DoctorCheck(
            "seccomp",
            "ok" if seccomp else "info",
            "seccomp supported" if seccomp else "seccomp profile generation only (non-Linux)",
            optional=True,
        )
    )
    netns = is_linux and Path("/proc/self/ns/net").exists()
    checks.append(
        DoctorCheck(
            "network-namespace",
            "ok" if netns else "info",
            "net namespaces supported" if netns else "net namespaces unavailable on host",
            optional=True,
        )
    )

    temp_ok = _temp_safe()
    checks.append(
        DoctorCheck(
            "temp-dir",
            "ok" if temp_ok else "warn",
            "temp directory writable" if temp_ok else "temp directory not safely writable",
        )
    )

    if repo_root is not None:
        config = (repo_root / ".codetrials").is_dir()
        checks.append(
            DoctorCheck(
                "codetrials-config",
                "ok" if config else "info",
                ".codetrials present" if config else ".codetrials not yet initialized",
            )
        )

    return checks


def _temp_safe() -> bool:
    try:
        with tempfile.NamedTemporaryFile(prefix="codetrials-kernel-") as handle:
            handle.write(b"ok")
        return True
    except OSError:  # pragma: no cover - defensive
        return False


def doctor_summary(checks: list[DoctorCheck]) -> dict[str, int]:
    summary = {"ok": 0, "warn": 0, "info": 0, "fail": 0}
    for check in checks:
        summary[check.status] = summary.get(check.status, 0) + 1
    return summary


def doctor_to_json(checks: list[DoctorCheck]) -> str:
    return json.dumps(
        {"summary": doctor_summary(checks), "checks": [c.to_dict() for c in checks]},
        indent=2,
    ) + "\n"


def doctor_to_markdown(checks: list[DoctorCheck]) -> str:
    summary = doctor_summary(checks)
    lines = [
        "# CodeTrials kernel doctor",
        "",
        f"ok {summary['ok']} · warn {summary['warn']} · info {summary['info']} · "
        f"fail {summary['fail']}",
        "",
    ]
    for check in checks:
        tag = " (optional)" if check.optional else ""
        lines.append(f"- [{check.status}] {check.name}{tag}: {check.detail}")
    lines.append("")
    return "\n".join(lines)
