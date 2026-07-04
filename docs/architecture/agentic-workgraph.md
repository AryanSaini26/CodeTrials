# Agentic WorkGraph Orchestrator

WorkGraph is an orchestration layer **above** AgentOps, Rollout Intelligence, Runtime, Kernel,
Context Firewall, AppSec, Release Assurance, Incident Forensics, and the Intelligence Network. It
turns a high-level requirement into a verified, policy-governed multi-agent execution graph.

## Product framing

> CodeTrials turns high-level engineering work into verified, policy-governed multi-agent execution
> graphs, preserving decomposition, routing, guardrails, verification, human approvals, cost
> control, integration safety, release assurance, and signed evidence.

## Flow

```text
Requirement -> ambiguity guard -> repo impact -> compile (templates) -> validate -> simulate ->
route (AgentOps trust) -> guardrails + approvals -> execution plan -> run (fixture/observe/enforce) ->
monitor -> verify -> retry -> conflicts -> integrate -> release gate -> incident feedback -> cost ->
evidence -> proof -> report -> playbook
```

## Principles

- **Local-first and confirm-gated.** `fixture` mode runs fully offline; `observe` never mutates
  without confirmation; `enforce` requires `--confirm`. No auto-run, auto-merge, or auto-deploy.
- **Reuse, don't rebuild.** Trust/routing/monitoring/proofs come from AgentOps; cost/risk/review
  from Rollout Intelligence; the release gate from Release Assurance; feedback from Incident
  Forensics. See the [integration map](../engineering/v2.0-agentic-workgraph-integration-map.md).
- **Public-safe.** Every artifact is a category, bucket, decision, reason code, hash, or signature.
  No source, diffs, prompts, paths, names, secrets, or individual metrics.
- **Honest about limits.** Sensitive nodes require human review; end-to-end autonomy is never
  claimed without evidence; a generated graph is only trusted once it validates.
