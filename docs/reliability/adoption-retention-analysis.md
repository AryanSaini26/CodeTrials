# Adoption and retention analysis

Both analyses are aggregate over team/repo/agent/task-category buckets. **No individual engineer is
ranked or identified.**

## Adoption

Reports an `adoption_stage` of `no_adoption | low_adoption | growing_adoption | high_adoption`, plus
buckets for first-use, active-use, usage by team/repo/task category/time, new adopters, power users,
and inactive/abandoned. Stage is derived from total runs, the share of active (repeat) usage, and
the balance of new vs. established usage.

## Retention

Classifies aggregate cohorts as `retained | abandoned | one_time | insufficient_evidence` using the
share of repeat usage. Retention is reported by agent and task category and by retained/abandoned
team cohorts. Short windows and small samples are reported as insufficient evidence rather than
guessed.

## Limitations

Adoption and retention are proxies over aggregate evidence. They do not measure how much any
individual used an agent, and they do not claim productivity.
