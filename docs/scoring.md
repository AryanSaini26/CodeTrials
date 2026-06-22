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

Known run cost is `fixed_per_run_usd + per_minute_usd × duration_minutes`. Reports retain cost
coverage so partial estimates are never presented as complete totals.

