# Differential testing

Public tests answer "does it pass?". Differential probes answer a harder
question: **does the agent's solution behave like the known-good (reference)
solution?** A probe runs the same command against the reference patch and the
agent patch and compares their observable behaviour.

This catches agents that pass the visible tests but implement subtly different
(or wrong) behaviour.

## Requirements

The task must declare a `reference_ref` (the human/known-good commit). Probes run
against:

1. the reference solution at `reference_ref`, and
2. the agent's patched worktree.

## Suite schema

```yaml
tasks:
  - id: fix-auth-expiry
    base_ref: abc123
    reference_ref: def456
    prompt: Fix expired JWT handling.
    verify:
      - name: public-tests
        command: [pytest, tests/auth]
        visibility: public
    differential:
      probes:
        - name: expired-token-status
          command: [python, scripts/probes/auth_expiry.py]
          compare_stdout: true
          compare_stderr: false
          compare_exit_code: true
          normalize_stdout: true
          timeout_seconds: 60
          visibility: public
        - name: hidden-security-probe
          command: [python, scripts/probes/hidden_auth_security.py]
          compare_stdout: true
          visibility: hidden
```

## Behaviour

For each probe, CodeTrials compares the configured dimensions (stdout, stderr,
exit code). With `normalize_stdout: true`, trailing whitespace and surrounding
blank lines are ignored. Any difference is a **divergence** and emits a
`reference_divergence` risk finding (blocking only if your policy lists it).

Hidden probes never expose their output: a divergence is reported as "a hidden
probe diverged" unless `reporting.reveal_hidden_output: true`.

## CLI

```bash
codetrials differential latest
codetrials differential <agent_run_id>
```

Results are also stored at `verify/differential.json` in each attempt's artifact
directory and summarized in the per-run report's Validation section (divergence
count and hidden divergence count). A missing `reference_ref` is rejected at
suite-validation time.
