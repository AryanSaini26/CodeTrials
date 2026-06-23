# Patch quality (reference distance)

Passing tests tells you an agent's change works. **Patch distance** tells you how
its change compares to the known-good human solution — useful for spotting
agents that "pass" with sprawling, off-target, or under-tested patches.

For tasks with a `reference_ref`, CodeTrials compares the agent's diff to the
reference patch (base → reference).

```bash
codetrials patch compare latest
codetrials patch compare <agent_run_id>
```

## Metrics

- **File overlap** — Jaccard overlap of changed file sets.
- **Files only in agent / only in reference** — where the agent strayed or missed.
- **Size ratio** — agent changed lines ÷ reference changed lines.
- **Test changes** — whether each side touched tests.

## Review flags

Low similarity is **not** an automatic failure — there are many valid solutions —
but these are surfaced for review:

- low file overlap with the reference,
- patch much larger than the reference (size ratio > 2),
- touches files the reference did not,
- reference changed tests but the agent did not.

The current implementation uses text/path heuristics and needs no parser; an
AST-based similarity can be layered in later behind the same interface
(`codetrials.patch.text_similarity`).
