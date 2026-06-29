# Execution backends

Backends decide *where and how* a command runs and what isolation it provides. They are
tiered and capability-detected. Only `local-sim` is guaranteed everywhere.

| Tier | Backend ID | Isolation | Required in CI | Notes |
| --- | --- | --- | --- | --- |
| 0 | `local-sim` | soft (simulation) | yes (default for tests) | no Docker, no root |
| 1 | `local-container` | process/namespace | no | Docker/Podman; network off by default |
| 2 | `hardened-container` | hardened container | no | cap-drop ALL, no-new-privileges, ro rootfs, tmpfs |
| 3 | `gvisor-runsc` | userspace kernel | no | experimental; see [gvisor-backend](../security/gvisor-backend.md) |
| 4 | `firecracker-microvm` | microVM | no | scaffold/fixture; see [firecracker-backend](../security/firecracker-backend.md) |

All backends make the **same** policy decisions (the brokers are backend-independent);
backends differ only in the enforcement mechanism and whether they execute commands for
real. `BackendAvailability` reports `available | unavailable | experimental` with a reason
and setup instructions. `resolve_backend` steps *down* to `local-sim` when a requested
backend is unavailable — it never silently upgrades isolation.

Run `codetrials kernel backends list` and `codetrials kernel backends doctor <id>`.
