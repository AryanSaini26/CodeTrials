# Runbook: design-partner call (15 minutes)

## Goals

1. Understand their agent usage and risk.
2. Agree on what a successful benchmark looks like.
3. Get permission to run (locally or on their infra).

## Questions

- Which agents are you using today? (Claude Code, Codex, Copilot, Cursor, Devin,
  internal?)
- Where do agents touch sensitive code (auth, payments, infra, CI)?
- Have you had an agent weaken a test, leak a secret, or break CI?
- What's your risk tolerance — permissive, standard, or security-sensitive?
- Which repos/tasks should we evaluate first?

## Close

- "I'll run a private benchmark on a slice of your repo and show you which agents
  are safe to trust. No code leaves your infrastructure."
- Set up `partner init` and send the intake checklist.
- Book the findings walkthrough.
