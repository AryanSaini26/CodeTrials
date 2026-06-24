# Cloud upload security

Cloud upload sends only a redacted report summary — scores, trust, finding counts, and hashes. Source, raw diffs, logs, hidden-test output, and secrets are never uploaded. Preview the exact payload with `codetrials cloud upload latest --dry-run`.
