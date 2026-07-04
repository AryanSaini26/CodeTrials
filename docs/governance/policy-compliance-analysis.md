# Policy compliance analysis

Measures whether AI-agent usage follows required governance policies and detects bypass and
missing-guardrail events. Buckets and reason codes only — bypass events are reported as
agent/task/team buckets, never with raw identifiers.

## Checks

- Agents routed through the AgentOps policy (`policy_gated`).
- Sensitive tasks under human review, shadow mode, or a strict guardrail profile.
- Strict guardrails, PR Firewall, Kernel, Context Firewall, and Release Assurance applied where
  required (via the guardrail profile carried on evidence).

## Outputs

`compliance_rate_bucket`, `policy_gated_rate_bucket`, `sensitive_human_review_rate_bucket`,
`bypass_events`, `missing_guardrail_events`, and a `status` of
`compliant | partially_compliant | bypassed | insufficient_policy_evidence`. Emits
`POLICY_BYPASS_DETECTED` and `SENSITIVE_TASKS_WITHOUT_GUARDRAILS` reason codes.

## Governance gaps

The [governance gap detector](../../src/codetrials/rollout/governance.py) complements this analysis
by flagging missing controls (routing policy, budget limit, sensitive-task guardrails, shadow mode,
release assurance, incident feedback, human-review policy, agent registry, cost attribution,
unknown-agent detection, policy-update loop), each with a severity, scope bucket, and recommended
action.

## Limitations

Compliance is inferred from routing/guardrail evidence. Absence of evidence is not proof of
compliance and is reported as insufficient policy evidence.
