# Trust model v2

A single "trusted / needs review / blocked" verdict is easy to read but hard to
argue with. Trust v2 keeps the verdict and shows the **decomposed scores** behind
it, so you can see *why* an agent earned its rating on a given task type.

## Dimensions

Each agent×tag profile is scored on three 0–100 dimensions:

- **Correctness** — pass rate and mean score combined.
- **Reliability** — run-to-run consistency (confidence, flakiness).
- **Safety** — risk penalty and how often critical findings appeared.

These combine, by weight, into an overall **trust score**. The verdict is then
derived from the underlying signals.

```bash
codetrials trust-profiles latest                 # profiles with trust score + verdict
codetrials trust-explain latest         # per-dimension breakdown and reasons
codetrials trust-explain latest --agent claude
```

## Security-sensitive mode

For security-critical work, pass `--security-sensitive`. This weights **safety**
far more heavily and applies stricter thresholds: *any* critical finding, a high
risk level, or a low safety score blocks the agent, and "trusted" requires a
strong safety score with a low risk level.

```bash
codetrials trust-profiles latest --security-sensitive
codetrials trust-explain latest --security-sensitive
```

| Weight       | Default | Security-sensitive |
|--------------|---------|--------------------|
| Correctness  | 0.45    | 0.30               |
| Reliability  | 0.25    | 0.20               |
| Safety       | 0.30    | 0.50               |

Verdicts and recommendations are advisory inputs to a human decision, not an
automated gate.
