# Cloud report upload

CodeTrials can optionally upload a **redacted report summary** to a backend (your
own self-hosted one, or a hosted beta) so reports can be shared via a URL. It
never uploads your source code.

```bash
codetrials cloud login --url http://localhost:8765 --token <token>
codetrials cloud status
codetrials cloud upload latest --dry-run     # show the exact payload, send nothing
codetrials cloud upload latest --private
codetrials cloud upload latest --public
```

## What is uploaded

- Suite/score summary and the benchmark leaderboard (trust, cost, verdicts)
- Finding **metadata** — counts by category and severity (no messages, no paths)
- Policy decisions and evidence/artifact hashes
- CodeTrials version and visibility flag

## What is never uploaded

Source code, raw diffs, raw logs, hidden test output, secrets, Slack content, or
unredacted prompts. The payload is validated before sending: any forbidden key
(`diff`, `logs`, `secret`, …) or any string that looks like a secret **aborts the
upload**.

Always preview first:

```bash
codetrials cloud upload latest --dry-run
```

`--dry-run` prints the complete payload that would be sent. Uploading requires an
explicit `cloud login`; with no backend configured, upload fails with a friendly
message instead of sending anything.
