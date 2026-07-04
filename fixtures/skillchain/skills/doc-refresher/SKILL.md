---
name: doc-refresher
description: Refresh documentation sections and changelog entries safely, then run the docs check.
---

# Doc refresher

A safe, low-risk agent skill for documentation upkeep.

## What it does

- Updates documentation files and changelog entries.
- Runs the documentation check before proposing changes.
- Opens a pull request for human review; it never merges or deploys.

## Guardrails

- Read the repository, write documentation files only.
- No shell commands, no network access, no credential handling.
