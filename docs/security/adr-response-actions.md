# ADR response actions

`src/codetrials/adr/response.py` recommends response actions from incident evidence;
`src/codetrials/adr/respond.py` executes them under a confirm gate. ADR never invents new
enforcement — mutating actions route to the **existing** actuators.

## Action categories

```text
no_action        watch_session      warn_owner         require_approval
revoke_credential quarantine_tool   quarantine_server  suspend_agent
kill_session     block_tool_call    open_incident      create_policy_patch
create_redteam_scenario create_skillchain_advisory require_workgraph_human_review
require_release_gate export_soc_alert collect_more_evidence
```

## Actuators (reused, never rebuilt)

| Action | Actuator |
| --- | --- |
| `revoke_credential` | `gateway.credentials` |
| `quarantine_tool` / `quarantine_server` / `suspend_agent` / `kill_session` | `gateway.enforcement` |
| `block_tool_call` / `create_policy_patch` | `gateway.policy` |
| `create_skillchain_advisory` | `skillchain.advisory` |
| `create_redteam_scenario` | `redteam.catalog` |
| `require_workgraph_human_review` | `workgraph.requirement` |
| `require_release_gate` | `release_assurance.gate` |
| `export_soc_alert` | `adr.export` |

## Confirm gate

`adr respond <incident>` is **dry-run by default** — nothing mutates. `--confirm --no-dry-run`
applies the plan; mutating actions require confirmation. In fixture/local mode the actuator call is
recorded but no real system is mutated. Partial failures and missing permissions are recorded
honestly (`applied` / `blocked` / `failed` / `dry_run`).

## Risk reduction

Response plans carry a `risk_reduction_bucket` (low/medium/high/unknown). Low-confidence,
low-severity incidents recommend `collect_more_evidence` rather than mutation.
