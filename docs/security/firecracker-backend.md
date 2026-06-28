# Firecracker microVM backend

The `firecracker-microvm` backend is an **experimental scaffold** for running execution cells inside Firecracker microVMs — the strongest isolation tier, with a full guest kernel boundary.

It is never required for normal development or CI. Without `firecracker` and `/dev/kvm`, the backend runs in **fixture mode**: it generates an execution plan but does not boot a VM, and the kernel falls back to `local-sim`.

## Requirements

- Linux host with KVM (`/dev/kvm`).
- The `firecracker` binary and, for production, the `jailer`.
- A microVM guest kernel (`vmlinux`) and a minimal root filesystem.

## Usage

```bash
codetrials kernel backends doctor firecracker-microvm
codetrials kernel firecracker plan --repo . --out firecracker-plan.json
```

## Limitations

- This is a scaffold: real VM boot/teardown is not wired into CI.
- microVMs add boot latency and require guest images you supply.
- Treat the plan as a starting point, not a turnkey deployment.
