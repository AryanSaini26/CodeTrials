# CodeTrials Runtime (premium layer)

CodeTrials Runtime is the premium, pre-action enforcement layer for AI coding
agents. It moves CodeTrials from "evaluate agent work after it happens" to
"control, verify, and improve agent work before, during, and after execution."

## Editions

| Edition | What you get |
| --- | --- |
| **Open Source** | Post-run evaluation, local reports, basic policy. |
| **Team** | PR evaluation, hosted reports, policy packs, agent trust scores. |
| **Runtime** | Pre-action enforcement, live proxy, staged actions, tool gateway, agent passports, shadow evaluation, change-risk scoring, policy simulation, runtime SDK/API, and the live runtime dashboard. |
| **Enterprise** | Self-hosted Runtime, SSO/RBAC, audit logs, SIEM exports, procurement/evidence room, support. |

```bash
codetrials edition show
codetrials edition features
```

Licensing is **not enforced** — the matrix documents which features belong to
which package so the architecture is ready for paid tiers.

## Why Runtime

The sales story: *your agents can keep moving fast, but CodeTrials makes sure
they cannot exceed the task, weaken tests, edit CI, leak secrets, or touch
sensitive areas without approval.* Every action has a stable reason code and
signed evidence. See the demo: `codetrials demo run --scenario runtime-enforcement`.
