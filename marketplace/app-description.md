# CodeTrials — independent trust layer for AI coding agents

CodeTrials evaluates AI-agent-generated pull requests **independently** and tells
your team whether the change is safe to trust — without uploading your source
code by default.

## What it does

- Detects agent-generated PRs and runs relevant checks on them.
- Runs public **and hidden** tests, security packs, and a policy gate.
- Posts a PR comment and a GitHub Check status: trusted / warnings / blocked /
  approval needed.
- Links to a tamper-evident evidence bundle and an audit record.
- Compares agents and certifies each A–F for where it's safe to use.

## Why teams use it

Vendor logs are the agent reporting on itself. CodeTrials is the independent
auditor: hidden checks the agent can't see, reference/differential comparison,
security analysis, a flight recorder of what the agent attempted, and a policy
gate — with results you can keep as audit evidence.

## Privacy

Local-first and self-hostable. Source code, raw diffs, logs, and secrets never
leave your infrastructure by default; only a redacted report summary is shared if
you opt in. See [privacy](privacy.md) and [security](security.md).
