# GitHub remediation PR

CodeTrials prepares GitHub-native PR artifacts for a verified remediation — it never
auto-merges.

```bash
codetrials remediate pr branch-name FINDING_ID
codetrials remediate pr comment FINDING_ID --attempt latest --out pr-comment.md
codetrials remediate pr check FINDING_ID --attempt latest --out check-run.json
codetrials remediate pr create FINDING_ID --attempt latest --dry-run
```

The PR comment summarizes the decision, severity, exploitability, patch status, regression
test, risk delta, and evidence. The required check reports success/failure and the reason
codes. Both exclude source, diffs, paths, and secrets.
