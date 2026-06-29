# Remediation demo script

A self-contained demo of the Verified Remediation Factory. No external APIs; safe fixtures.

```bash
# 1. Import a finding from a scanner.
codetrials remediate import --from sarif fixtures/remediation/codeql-sqli.sarif \
  --out .codetrials/remediation/findings.json
codetrials remediate findings list

# 2. Verify exploitability with a safe regression test.
codetrials remediate verify FINDING_ID --generate-regression-test

# 3. Plan and run a kernel-backed patch attempt.
codetrials remediate plan FINDING_ID --out plan.json
codetrials remediate sqli attempt FINDING_ID

# 4. Verify the patch and compare risk.
codetrials remediate verify-patch FINDING_ID --attempt latest
codetrials remediate compare-risk FINDING_ID --attempt latest

# 5. Prove it and prepare the PR.
codetrials remediate proof latest --out remediation-proof.json
codetrials remediate proof verify remediation-proof.json
codetrials remediate pr comment FINDING_ID --attempt latest --out pr-comment.md

# 6. Reject unsafe fixes.
codetrials remediation-attack run all

# 7. Demo pack.
codetrials remediation demo-pack --scenario sql-injection --out remediation-demo/
```

Story: the scanner found it, CodeTrials verified it, the agent's weak fix was blocked, the
correct fix was verified, and the proof checks out offline.
