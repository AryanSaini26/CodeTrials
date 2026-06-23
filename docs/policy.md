# Policy gate

CodeTrials is not just a reporter — it can act as a **safety gate**. A policy
turns the risk findings from a run into a pass/block decision you can enforce in
CI.

`codetrials init` writes a starter `codetrials.policy.yaml`. You can edit it or
delete it to fall back to the built-in defaults.

## Policy file

```yaml
policy:
  mode: warn            # warn = report only; block = exit nonzero when blocked
  block_on:
    - secret_detected
    - test_deletion
    - test_weakening
    - ci_workflow_change
    - dangerous_command
    - baseline_invalid
    - public_pass_hidden_fail
  require_approval_on:
    - auth_code_change
    - payment_code_change
    - infra_change
  max_risk_score: 80     # block if a run's risk penalty exceeds this
```

## Commands

```bash
# Apply the gate to the latest suite run. Exits nonzero in block mode if blocked.
codetrials policy check latest

# Explain every decision and the reasons behind it.
codetrials policy explain latest
```

## Decisions

Each agent run is classified:

- **allowed** — no `block_on` or `require_approval_on` categories present and the
  risk score is within `max_risk_score`.
- **review_required** — a `require_approval_on` category is present (e.g. an
  auth/payment/infra change) but nothing blocks.
- **blocked** — a `block_on` category is present, or the risk score exceeds
  `max_risk_score`.

In `warn` mode, `policy check` always exits 0 so you can adopt it gradually. In
`block` mode it exits 1 when any run is blocked, making it a CI gate.

## CI usage

```yaml
- run: uv run codetrials run suite.yaml --attempts 3
  continue-on-error: true
- run: uv run codetrials policy check latest   # fails the job in block mode
```
