# Developer UX

CodeTrials includes lightweight local developer integrations.

## Pre-commit hook

Install:

```bash
codetrials precommit install
```

Run manually:

```bash
codetrials precommit run
```

The hook analyzes the staged Git diff with the same local PR gate used by the PR
Firewall. It blocks obvious risky agent changes such as insecure-code patterns
before they leave the workstation.

## VS Code scaffold

Export:

```bash
codetrials ide export-vscode --out integrations/vscode
```

The scaffold is local-only. It reads `.codetrials/runs/**/suite-report.json`
from the current workspace and shows a concise status summary. It does not send
source, diffs, prompts, logs, or reports to a network service.
