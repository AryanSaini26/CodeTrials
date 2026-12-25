"""Capability detection for each execution backend tier."""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.kernel.model import EXECUTION_BACKENDS

# status values
AVAILABLE = "available"
UNAVAILABLE = "unavailable"
EXPERIMENTAL = "experimental"


@dataclass(frozen=True, slots=True)
class BackendAvailability:
    backend_id: str
    status: str  # available | unavailable | experimental
    tier: int
    hard_isolation: bool
    reason: str
    setup_instructions: str = ""

    @property
    def available(self) -> bool:
        return self.status in (AVAILABLE, EXPERIMENTAL)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _which(*names: str) -> str | None:
    for name in names:
        if shutil.which(name) is not None:
            return name
    return None


def backend_availability(backend_id: str) -> BackendAvailability:
    if backend_id == "local-sim":
        return BackendAvailability(
            "local-sim", AVAILABLE, 0, False,
            "pure-Python simulation backend; works everywhere",
        )
    if backend_id == "local-container":
        runtime = _which("docker", "podman")
        if runtime:
            return BackendAvailability(
                "local-container", AVAILABLE, 1, False,
                f"{runtime} available",
            )
        return BackendAvailability(
            "local-container", UNAVAILABLE, 1, False,
            "no container runtime found",
            "Install Docker or Podman; rootless Podman is preferred.",
        )
    if backend_id == "hardened-container":
        runtime = _which("docker", "podman")
        if runtime:
            return BackendAvailability(
                "hardened-container", AVAILABLE, 2, True,
                f"{runtime} available with hardening flags",
            )
        return BackendAvailability(
            "hardened-container", UNAVAILABLE, 2, True,
            "no container runtime found",
            "Install Docker or Podman to use the hardened backend.",
        )
    if backend_id == "gvisor-runsc":
        if _which("runsc"):
            return BackendAvailability(
                "gvisor-runsc", EXPERIMENTAL, 3, True,
                "runsc detected; backend is experimental",
                "See docs/security/gvisor-backend.md.",
            )
        return BackendAvailability(
            "gvisor-runsc", UNAVAILABLE, 3, True,
            "runsc not found",
            "Install gVisor (runsc) and register it as a Docker runtime. "
            "See docs/security/gvisor-backend.md.",
        )
    if backend_id == "firecracker-microvm":
        has_fc = _which("firecracker") is not None
        has_kvm = Path("/dev/kvm").exists()
        if has_fc and has_kvm:
            return BackendAvailability(
                "firecracker-microvm", EXPERIMENTAL, 4, True,
                "firecracker and /dev/kvm present; experimental microVM backend",
                "See docs/security/firecracker-backend.md.",
            )
        reason = "firecracker not found" if not has_fc else "/dev/kvm absent"
        return BackendAvailability(
            "firecracker-microvm", UNAVAILABLE, 4, True,
            f"{reason}; fixture/plan mode only",
            "Requires Linux with KVM and the firecracker binary. "
            "See docs/security/firecracker-backend.md.",
        )
    return BackendAvailability(
        backend_id, UNAVAILABLE, -1, False, f"unknown backend {backend_id!r}"
    )


def all_backend_availability() -> list[BackendAvailability]:
    return [backend_availability(b) for b in EXECUTION_BACKENDS]
