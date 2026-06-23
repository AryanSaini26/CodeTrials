# Scoring and leaderboard ranking

Each attempt receives a score from 0 to 100:

```text
100 × (0.55 verification + 0.20 task expectations + 0.10 scope
       + 0.10 efficiency + 0.05 artifact completeness) - risk penalty
```

- **Verification** is the passed verification weight divided by total configured weight.
- **Task expectations** cover required diffs and configured file-count limits.
- **Scope** becomes zero when forbidden-path or scope-violation findings exist.
- **Efficiency** compares elapsed time with the configured timeout. Missing provider cost does not
  masquerade as zero cost; cost is reported separately as unavailable.
- **Artifacts** rewards a complete evidence bundle.
- **Risk penalty** sums severity weights and is capped at 100.

Grades are A ≥ 90, B ≥ 80, C ≥ 65, D ≥ 50, and F below 50. Any blocking finding forces F.

Suite leaderboards rank pass rate descending, average score descending, average risk ascending,
then average duration ascending. Only the first unblocked agent with at least one passing attempt
is marked “Best overall.” Attempt groups also report best/worst IDs, mean, pass rate, and population
variance.

The v0.3 comparison projection uses the same ordering and reports mean/median/best/worst score,
duration, cost coverage, blocking/secret/risky-file counts, and average file/line change size.
“Recommended” means the highest-ranked agent with at least one pass and no blocking findings.

## Reliability and trust

An agent/task pair is flaky when any of these is true:

- attempts mix passing and non-passing outcomes;
- score range is greater than 25 points;
- the same verification name passes in one attempt and fails in another.

Confidence is low for one attempt or any flaky group, high for at least three stable attempts with
score population standard deviation ≤ 5 and duration coefficient of variation ≤ 0.25, and medium
for other stable groups with at least two attempts.

Trust profiles aggregate by task tag (`untagged` when absent):

- `trusted`: pass rate ≥ 0.80, mean score ≥ 80, and average risk is low or medium;
- `blocked`: pass rate < 0.60 or at least 20% of attempts contain a critical finding;
- `needs_review`: every other profile.

Per-tag recommendations prefer trusted profiles, then pass rate, score, lower risk, and stable
agent-name ordering. Blocked profiles are never recommended.

Known run cost is `fixed_per_run_usd + per_minute_usd × duration_minutes`. Reports retain cost
coverage so partial estimates are never presented as complete totals.
