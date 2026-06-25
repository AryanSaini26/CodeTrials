# Benchmark warehouse

A local SQLite warehouse that turns evaluation history into durable, queryable
benchmark data powering the Trust Index.

```bash
codetrials warehouse ingest latest      # or `all`
codetrials warehouse stats
codetrials warehouse export --format jsonl --level anonymous-aggregate
codetrials warehouse export --format parquet --level public-aggregate   # needs pyarrow
```

## Tables

`benchmark_runs`, `benchmark_agents`, `benchmark_tasks`, `benchmark_results`,
`benchmark_findings`, `benchmark_costs`, `benchmark_security_results`,
`benchmark_policy_results`, `benchmark_trust_scores`.

## Redaction levels

- `raw-local` — everything, local analysis only.
- `redacted-private` — drops free-text/paths.
- `anonymous-aggregate` — aggregate trust scores only, no identifiers.
- `public-aggregate` — aggregate scores with a strict allowlist; never repo
  names, paths, logs, prompts, diffs, or hidden outputs.
