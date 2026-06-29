# Semgrep import

Import Semgrep JSON results:

```bash
codetrials remediate import --from semgrep semgrep.json --out findings.json
```

CodeTrials maps `check_id`, `extra.severity`, `extra.metadata.cwe`, and the location to a
normalized `Finding`. Raw messages and paths are reduced to categories and hashes.
