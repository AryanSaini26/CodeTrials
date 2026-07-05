# Agent Access Gateway (v2.2)

CodeTrials Gateway is the **zero-trust access gateway for AI coding agents**. It controls what agents
can access, which tools they can call, what credentials they receive, what data can flow between
tools, and when risky actions must be blocked, approved, quarantined, or killed. It answers:

> Can this agent call this tool with this credential and this data right now, under this task
> context, policy, risk level, and proof chain?

The Gateway sits **above** AgentOps, WorkGraph, Skillchain, Runtime, Kernel, Context Firewall,
Release Assurance, Incident Forensics, and the Intelligence Network. It is a policy/decision,
fixture-credential, and evidence layer — **not** another coding agent, an identity provider, a
secrets manager, or a full API gateway.

## Wedge

```
Agent identity -> tool/server registry -> capability attestation -> policy evaluation ->
just-in-time credential brokering -> request/response inspection -> data-flow labeling ->
approval workflow -> block/quarantine/kill switch -> signed gateway evidence ->
incident reconstruction -> Intelligence feedback
```

## Components

| Stage | Module |
| --- | --- |
| Identity | `agents` |
| Registry | `tools`, `servers`, `discovery` |
| Attestation | `attestation`, `permissions`, `metadata_risk` |
| Decision | `context`, `policy`, `call`, `dataflow`, `dlp` |
| Brokering | `credentials` |
| Enforcement | `approvals`, `enforcement` (quarantine/kill), `proxy` |
| Evidence | `evidence`, `proof`, `sessions`, `incident_link` |
| Surfaces | `report`, `github_artifacts`, `api`, `metrics`, dashboard, SDKs |

## Non-goals

No second coding agent, identity provider, secrets manager, full API gateway, or hosted SaaS. No
auto-grant of real tool access, no auto-run of real agents, no auto-deploy, and no secret values in
public artifacts. Local-first, fixture-first, deterministic, policy-governed, proof-backed,
privacy-safe, and confirm-gated.
