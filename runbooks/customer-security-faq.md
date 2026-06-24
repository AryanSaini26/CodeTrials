# Runbook: customer security FAQ

Answers to the data-handling questions teams ask.

**Does CodeTrials upload our source code?**
No. Evaluation runs happen locally or on your infrastructure. Nothing is uploaded
by default.

**What about the report?**
The shareable deliverable is an **anonymized** summary — repo names, paths,
usernames, commits, logs, and secrets are stripped. Agent names and metrics are
kept. Run `codetrials partner anonymize` to see exactly what's included.

**What does the optional cloud upload send?**
Only a redacted report summary (scores, trust, finding counts, hashes). The
payload is validated before sending; any forbidden field or detected secret
aborts the upload. Preview with `codetrials cloud upload latest --dry-run`.

**What about telemetry?**
Off by default, anonymous, and opt-in. No code, diffs, prompts, paths, usernames,
or secrets — `codetrials telemetry preview` shows the complete payload.

**Where do artifacts live in self-hosted mode?**
In your own Postgres + MinIO/S3. Nothing is exposed publicly by default.

**How are secrets handled during a run?**
Diffs, logs, and traces are scanned and redacted; hidden test output is
suppressed unless you explicitly reveal it.

**Can we verify what happened?**
Yes — evidence bundles are tamper-evident (`codetrials evidence verify`), and
provenance is recorded per run.
