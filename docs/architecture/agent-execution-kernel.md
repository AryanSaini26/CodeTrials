# Agent Execution Kernel

The CodeTrials Agent Execution Kernel is a local-first, self-hostable execution substrate
for AI coding agents. It runs agent work inside isolated **execution cells** with
capability-scoped filesystem, network, secret, and process access, deterministic
manifests, snapshot/rollback, replayable traces, and tamper-evident kernel evidence.

The thesis: *even if the agent is wrong, compromised, or influenced by poisoned context,
the runtime enforces what it is physically allowed to do.*

## Where it sits

```
Agent / CLI / MCP / Runtime Session
   -> Runtime Proxy -> Context Firewall Decision -> Agent Execution Kernel
        Execution Cell
        Filesystem / Secret / Network-egress / Process brokers
        Resource controller
        Sandbox backend (local-sim | local-container | hardened-container | gvisor-runsc | firecracker-microvm)
        Trace recorder + Replay engine
   -> allow | warn | stage | require_approval | block
   -> Kernel manifest + Kernel proof + Evidence bundle
   -> ACV package + AI-SBOM + Context proof + Intelligence feedback
```

The kernel **composes** the existing governance, verification, and explanation layers; it
does not replace them. See [the integration map](../engineering/v1.3-agent-execution-kernel-integration-map.md).

## Core concepts

- **Execution cell** — an isolated unit of agent execution bound to a runtime session, an
  intent, a compiled policy, and a backend.
- **Kernel policy** — the compiled, repo-specific declaration of what is physically
  allowed (see `kernel policy compile`).
- **Brokers** — the filesystem, secret, network-egress, and process gatekeepers that
  classify every intended action against policy.
- **Kernel proof** — an HMAC-signed record binding the policy, intent, backend
  attestation, manifest, and broker reports to the final decision.

## CLI surface

`codetrials kernel --help` lists the full command group: `doctor`, `backends`, `policy`,
`cell`, `run`, `fs`, `egress`, `secrets`, `process`, `taint`, `resources`, `seccomp`,
`snapshot`, `rollback`, `replay`, `manifest`, `trace`, `proof`, `metrics`, `traces`,
`deps`, `benchmark`, and `demo-pack`, plus `kernel-attack`, `kernel-demo`, and `v1.3`.

## Honest limitations

- `local-sim` is a deterministic **simulation** and does not provide hard isolation.
- gVisor and Firecracker backends are optional and experimental; they are never required.
- Hardening reduces blast radius but is not a perfect boundary.
