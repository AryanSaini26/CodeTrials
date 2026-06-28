"""Tier 4 Firecracker-compatible microVM backend scaffold.

A scaffold for running cells inside Firecracker microVMs. It is **experimental** and never
requires KVM in normal development: it detects ``firecracker``, ``/dev/kvm``, and the
jailer, generates a microVM execution *plan*, and provides a fixture mode so tests pass
without a hypervisor. Real microVM execution is gated behind capability detection.
"""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass
from pathlib import Path

from codetrials.kernel.backends._simbacked import SimBackedBackend
from codetrials.kernel.policy import ExecutionPolicy


def firecracker_available() -> bool:
    return shutil.which("firecracker") is not None


def kvm_available() -> bool:
    return Path("/dev/kvm").exists()


def jailer_available() -> bool:
    return shutil.which("jailer") is not None


@dataclass(frozen=True, slots=True)
class FirecrackerPlan:
    plan_version: str
    fixture_mode: bool
    vcpu_count: int
    mem_size_mib: int
    network_enabled: bool
    kernel_image: str
    rootfs: str
    workspace_drive: str
    capabilities: dict[str, bool]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class FirecrackerBackend(SimBackedBackend):
    backend_id = "firecracker-microvm"


def build_firecracker_plan(policy: ExecutionPolicy) -> FirecrackerPlan:
    fixture = not (firecracker_available() and kvm_available())
    return FirecrackerPlan(
        plan_version="1.0",
        fixture_mode=fixture,
        vcpu_count=max(1, policy.resources.cpu_seconds // 120),
        mem_size_mib=policy.resources.memory_mb,
        network_enabled=policy.network.default == "open",
        kernel_image="vmlinux (provide a microVM kernel)",
        rootfs="rootfs.ext4 (provide a minimal rootfs)",
        workspace_drive="workspace.ext4 (generated from the cell workspace)",
        capabilities={
            "firecracker": firecracker_available(),
            "kvm": kvm_available(),
            "jailer": jailer_available(),
        },
    )


def firecracker_instructions_markdown() -> str:
    return (
        "# Firecracker microVM backend\n"
        "\n"
        "The `firecracker-microvm` backend is an **experimental scaffold** for running "
        "execution cells inside Firecracker microVMs — the strongest isolation tier, with a "
        "full guest kernel boundary.\n"
        "\n"
        "It is never required for normal development or CI. Without `firecracker` and "
        "`/dev/kvm`, the backend runs in **fixture mode**: it generates an execution plan "
        "but does not boot a VM, and the kernel falls back to `local-sim`.\n"
        "\n"
        "## Requirements\n"
        "\n"
        "- Linux host with KVM (`/dev/kvm`).\n"
        "- The `firecracker` binary and, for production, the `jailer`.\n"
        "- A microVM guest kernel (`vmlinux`) and a minimal root filesystem.\n"
        "\n"
        "## Usage\n"
        "\n"
        "```bash\n"
        "codetrials kernel backends doctor firecracker-microvm\n"
        "codetrials kernel firecracker plan --repo . --out firecracker-plan.json\n"
        "```\n"
        "\n"
        "## Limitations\n"
        "\n"
        "- This is a scaffold: real VM boot/teardown is not wired into CI.\n"
        "- microVMs add boot latency and require guest images you supply.\n"
        "- Treat the plan as a starting point, not a turnkey deployment.\n"
    )
