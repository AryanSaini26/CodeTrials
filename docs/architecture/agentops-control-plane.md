# AgentOps Control Plane

CodeTrials AgentOps Control Plane is a local-first, vendor-neutral control layer for AI coding
agents. It answers: *for this repo, this task, this risk level, and this budget, which agent should
run, what guardrails should apply, and when should we stop it?*

## Position

AgentOps is the operational brain that sits **above** the existing CodeTrials systems. It does not
replace them and does not build another coding agent, observability platform, or AppSec/release
subsystem. It reuses task mining, agent execution, traces, policy gates, PR Firewall, the Execution
Kernel, the Context Firewall, Release Assurance, Incident Forensics, the Intelligence Network,
evidence bundles, dashboards, APIs, and SDKs.

## Pipeline

```
private repo benchmark
  -> repo-specific trust model
  -> task routing policy
  -> shadow-mode recommendations
  -> live run early-warning
  -> intervention
  -> proof and report
```

Concretely: mine → classify → register agents → benchmark → normalize → trust → routing policy →
route → shadow → ingest trace → prefix features → monitor → intervention → fallback/handoff →
proof → report → GitHub artifacts.

## Modules

`reasons` (decision states, task categories, guardrail profiles, early-warning signals, reason
codes), `store`, `task`/`classify`/`mine`, `agents`, `benchmark`/`normalize`, `trust`,
`routing_policy`/`router`/`guardrails`, `shadow`, `traces`/`monitor`/`monitor_model`,
`intervention`/`fallback`/`handoff`, `proof`, `report`, `github_artifacts`, `intelligence_link`,
`metrics`, `api`, `public_benchmark`/`pilot`, `benchmark_suite`/`demo_fixture`/`demo_pack`.

## Non-goals

Do not auto-run real agents without confirmation. Do not auto-merge PRs. Do not auto-roll back
production. Do not claim an agent is best globally. Do not claim routing confidence without enough
local evidence. Do not expose source, diffs, logs, prompts, paths, repo names, secrets, or private
data in public artifacts.
