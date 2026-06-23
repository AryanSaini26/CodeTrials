# Evidence bundles and provenance

Every CodeTrials run already hashes its artifacts. An **evidence bundle** rolls
those hashes up into a single, verifiable manifest so a suite run becomes
tamper-evident and auditable — useful for compliance, disputes, or trusting a
report you did not produce yourself.

## Build

```bash
codetrials evidence build latest
```

Writes `.codetrials/runs/<suite-run-id>/evidence/`:

```text
evidence/
  manifest.json        # suite + per-run artifact hashes, suite/policy/remote hashes
  manifest.sha256      # hash of manifest.json
  artifacts.sha256     # sha256sum-style listing of every artifact
  provenance.json      # CodeTrials version, Python, platform, repo HEAD
  suite-report.json    # copied for convenience
  suite-report.html
```

The manifest records, for each attempt: artifact paths and SHA-256s, the trace
hash, the report hash, plus the suite file hash, policy file hash, base commit,
and a hashed (not raw) git remote.

## Verify

```bash
codetrials evidence verify latest
# or, equivalently:
codetrials provenance verify latest
```

Verification recomputes every recorded artifact's hash from disk and compares it
to the manifest. Any modified or missing artifact fails the check (exit 1), so
post-hoc edits to diffs, logs, traces, or reports are detectable.

## Export

```bash
codetrials evidence export latest --out evidence.zip
```

Zips the evidence directory into a single shareable archive. Hidden verification
output is never written to artifacts in the first place, so it is not present in
the bundle.

## Notes

- The bundle references artifacts by repo-relative path so it stays valid when
  the repository moves.
- The git remote is stored only as a SHA-256, not in clear text.
