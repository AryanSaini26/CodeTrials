# CodeQL / SARIF import

Import CodeQL (or any SARIF 2.1.0) results:

```bash
codetrials remediate import --from sarif codeql.sarif --out findings.json
```

CodeTrials maps the SARIF `ruleId`, `level`, CWE tags, and location to a normalized
`Finding`. The raw message and path are reduced to a category, a path hash, and a redacted
summary. CodeTrials does not run CodeQL; it imports its output.
