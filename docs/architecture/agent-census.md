# Agent activity census

The census is a privacy-safe, multi-signal picture of AI-agent activity across the org. It combines
routing, monitor, trust, and PR/release/incident signals from collected evidence.

## Outputs (buckets only)

- `agents_active_count_bucket`: `0 | 1-2 | 3-5 | 6-10 | >10`.
- `repos_with_agent_activity_bucket`: `0 | 1-5 | 6-20 | 21-100 | >100`.
- `agent_activity_by_category`: per task category, which agent categories were active and a
  run-count bucket.
- `unknown_activity_bucket`: `low | medium | high` — honest accounting of activity that could not be
  attributed to a known agent category.
- `confidence` and `limitations`.

## Honesty

Agent attribution is best-effort. Ambiguous or unlabeled activity is reported as unknown rather than
guessed. The census never contains names, emails, repo names, or raw PR/commit text, and it never
measures individual usage.
