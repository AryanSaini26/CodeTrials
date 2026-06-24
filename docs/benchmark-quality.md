# Benchmark quality controls

A benchmark is only as trustworthy as its tasks. A task that can't be verified,
is unscoped, or leaks its own solution produces misleading scores. These commands
audit, grade, and repair a suite before you rely on it.

```bash
codetrials suite audit suite.yaml      # findings + grade per task
codetrials suite grade suite.yaml      # just the grades
codetrials suite repair suite.yaml --out repaired.yaml
codetrials leakage scan suite.yaml --fail-on-leak
```

## Grades

Each task is graded:

- **gold** — has a reference, is scoped (`allowed_globs`), has a baseline/expected
  state, and raises no warnings.
- **silver** — verifiable with a reference, at most a minor warning.
- **bronze** — verifiable but missing reference, tags, or scope.
- **rejected** — an error: no verification commands, or detected leakage.

## Audit checks

Missing verification, missing `reference_ref`, missing tags, unbounded or overly
broad scope, a too-thin prompt, and leakage all surface as findings.

## Leakage scanning

`leakage scan` flags prompts that give away the answer — fenced code blocks,
code-like text, solution phrases ("the solution is…"), or a hidden check named in
the prompt. Use `--fail-on-leak` in CI to block a leaking benchmark.

## Repair

`suite repair` drops rejected tasks and tags untagged ones, writing a cleaned
suite you can run with confidence.
