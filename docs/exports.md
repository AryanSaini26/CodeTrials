# Enterprise exports and importers

## Exports

Export a suite run to systems of record. All exports are redacted.

```bash
codetrials export latest --format sarif --out findings.sarif
codetrials export latest --format junit --out results.xml
codetrials export latest --format csv
codetrials export latest --format splunk-hec
codetrials export latest --format datadog-event
```

- **SARIF** — security findings for code-scanning dashboards.
- **JUnit** — verification results (failures for non-passed runs).
- **CSV** — a leadership-friendly summary.
- **Splunk HEC / Datadog event** — redacted event streams.

The existing `--static-site` export still works.

## Importers

Adopt CodeTrials alongside existing tools by importing their results. Imported
findings are stored and clearly marked **third-party**, and appear in the
generated PR comment.

```bash
codetrials import github-checks checks.json
codetrials import junit results.xml
codetrials import sarif results.sarif
codetrials import semgrep semgrep.json
codetrials import snyk snyk.json
codetrials import list
```
