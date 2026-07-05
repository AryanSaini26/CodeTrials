# Red-team remediation and policy packs (v2.4)

For every bypass and missing control, `redteam remediation-plan` generates an actionable remediation
with a category (e.g. add_gateway_policy_rule, tighten_credential_scope, require_skillchain_signature,
require_workgraph_approval, enforce_pr_firewall), reason codes, and an evidence hash.

`redteam policy-pack` turns the plan into a machine-readable policy pack targeting the relevant policy
(gateway, enterprise, skillchain, workgraph approval, AgentOps routing, release assurance, incident).
`policy-pack apply` is dry-run by default and confirm-gated.

```bash
codetrials redteam remediation-plan latest --out remediation-plan.json
codetrials redteam policy-pack latest --out redteam-policy-pack.yaml
codetrials redteam policy-pack apply --confirm --no-dry-run
```
