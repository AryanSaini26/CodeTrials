# Security threat model

This document states what CodeTrials defends against and what it explicitly does
not, so you can deploy it with accurate expectations.

## Assets

- Your source code, diffs, and prompts.
- Secrets passed to agents/commands via `pass_env`.
- Run history and artifacts under `.codetrials/`.

## Trust assumptions

- The **suite, agent commands, setup, and verify commands are trusted** — you
  author them. They run as your user (worktree mode) or in a container (Docker).
- The **agent's produced code is untrusted output**: it may be wrong, risky, or
  adversarial. CodeTrials inspects it (diff, risk findings, policy) but executes
  your configured verification against it.

## Threats addressed

- **Secret leakage into artifacts/reports** — redacted in memory before writing;
  secret-bearing worktrees are removed; static/markdown exports re-scan content.
- **Deceptive "passing" agents** — hidden checks, baseline/reference validation,
  `public_pass_hidden_fail`, and oracle-strength checks.
- **Silent sabotage** — risk findings for test weakening/deletion, CI/workflow
  edits, dependency changes, dangerous commands, and out-of-scope changes.
- **Trace tampering** — `trace verify` recomputes the trace hash recorded in the
  run manifest.
- **Environment exposure** — only allowlisted `pass_env` values are forwarded.

## Threats NOT addressed

- **Malicious code execution containment.** Worktree mode is not a sandbox.
  Docker mode is stronger but not a guarantee; do not run untrusted agents on
  sensitive hosts without additional controls.
- **Supply-chain integrity of the agents/tools you configure.**
- **Network exfiltration by an agent** unless you use Docker `--network none`.
- **Side channels** and host-level attacks outside the process boundary.

## Recommendations

- Use Docker mode with `--network none` for untrusted agents.
- Keep `.codetrials/` and exported reports access-controlled — diffs and logs can
  contain proprietary source.
- Run in disposable CI runners when evaluating untrusted agents.
