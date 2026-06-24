# Independent verification of ingested work

An external agent saying "done" is a *claim*. `verify-work` checks it
independently: it applies the agent's diff to a clean checkout and runs your
verification commands itself.

```bash
# Diff-level only (security + injection + routing gate):
codetrials verify-work latest

# Checkout-and-run: apply the diff onto a base and run checks:
codetrials verify-work latest --base-ref main \
  --check "pytest -q" --check "ruff check ."
```

## Modes

- **diff-only** — no `--check` given. Runs the diff-level gate and passes unless
  it blocks.
- **checkout** — `--check` commands given. Creates a detached worktree at the
  base ref, applies the work item's diff with `git apply`, and runs each check.
  Independent pass requires the diff to apply cleanly *and* every check to pass.

If the diff does not apply to the base, verification fails with a note rather
than a crash — a meaningful signal that the agent's change is stale or malformed.

## Output

The result records the **agent's claim** beside CodeTrials' **independent
result** and is written to `verification.json` in the work item's directory.
`verify-work` exits non-zero when verification fails, so it slots into CI.
