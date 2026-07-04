# Safe delegation matrix

The delegation matrix states what can be delegated to agents, per task category and risk domain.

## Columns

`recommended_agent`, `fallback_agent`, `allowed_autonomy_level`
(`autonomous | supervised | shadow_only | human_required`), `required_guardrails`,
`human_review_required`, `confidence`, and `reason_codes`.

## Rules

- **Low-risk, well-evidenced** categories (docs, test generation, low-risk work) can reach
  `autonomous` when success rate and trust support it.
- **Sensitive or elevated-risk** categories (auth, payment, security, CI, infra, database) require
  `human_required` autonomy and strict guardrails.
- **Unknown or low-evidence** categories route to `shadow_only` / `collect_more_evidence`.

The recommended agent is the highest-scoring agent for the category (success rate, trust, minus a
risk penalty); the fallback is the next best, or `human`. Everything is local and evidence-bounded —
no agent is claimed best globally.
