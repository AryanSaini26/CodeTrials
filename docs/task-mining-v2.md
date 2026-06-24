# Task mining v2 — quality, validation, and seeds

`codetrials generate-suite` mines real Git history into candidate tasks. Mining
v2 grades, validates, and curates those candidates so you can trust a generated
suite without hand-checking every task.

## Quality tiers

Every mined task is graded into a tier and tagged `quality:<tier>`:

- **gold** — focused change touching both source *and* tests. The reference
  already encodes the verification, so the task is highly trustworthy.
- **silver** — focused source change, but no test changes in the reference.
- **bronze** — passed the mining filters but is large, vague, or test-only.

Filter at generation time:

```bash
codetrials generate-suite --from-git --since 180d --quality silver --out suite.yaml
```

## Inspect and promote

```bash
codetrials mine inspect suite.yaml                       # tier histogram + completeness
codetrials mine promote suite.yaml --quality gold --out gold.yaml
```

`promote` keeps only tasks at or above the chosen tier, writing a new suite.

## Validation

Generation validates each task against the repository: that `base_ref` and
`reference_ref` resolve, the reference patch is non-empty, and whether it changes
tests. Use this to drop tasks whose refs have since been rewritten or squashed.

## Seeds from changelogs and issues

Changelog entries and open issues describe *intended* work but have no reference
solution, so they cannot be auto-verified. They are listed as **seeds** — prompt
starting points a maintainer fleshes out into real tasks:

```bash
codetrials mine seeds --from-changelog CHANGELOG.md
codetrials mine seeds --from-issues issues.json
```

`issues.json` is a GitHub-style export: a list of `{number, title, labels,
state}` objects (or an object with an `issues` list). Closed issues are skipped.
