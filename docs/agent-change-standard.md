# CodeTrials Agent Change Verification Standard

CodeTrials defines a versioned evidence standard for AI-generated software
changes. The goal is to answer a merge-blocking question in plain terms:

> Do we have enough independent evidence to prove this AI-generated change is
> safe enough to merge?

The top-level artifact is an **Agent Change Record**. It links the required
evidence pieces for one change:

1. Intent Certificate
2. Agent Attestation
3. Runtime Decision Log
4. AI-SBOM
5. Policy Decision Record
6. Verification Summary
7. Code Owner Approval Trail
8. Intelligence Advisory Mapping
9. Signed Evidence Bundle
10. PR Firewall Verdict

Export the public JSON Schemas:

```bash
codetrials standard export --out standards/agent-change/
codetrials standard list
codetrials standard show agent-change-record
```

Validate and explain records:

```bash
codetrials standard validate agent-change-record.json
codetrials standard explain agent-change-record.json
codetrials standard validate-pr --pr https://github.com/org/repo/pull/123 --record agent-change-record.json
```

`validate-pr` is deliberately local-first. It does not fetch private PR data; it
checks a supplied record, or creates a conservative skeleton for the PR URL and
reports which standard evidence is missing.

The schemas are structural. The validator adds semantic checks, such as whether
the Agent Change Record has all required evidence references and a valid agent
attestation.

## External verifier

For auditors or CI jobs that only have portable files, use the external verifier:

```bash
codetrials verify-standard record agent-change-record.json
codetrials verify-standard evidence evidence.zip
codetrials verify-standard ai-sbom ai-sbom.json
codetrials verify-standard attestation attestation.json
```

These commands are offline. They validate standard structure, verify signed
attestations, check evidence archive manifest hashes, and sanity-check AI-SBOM
runtime/evidence references without needing the full local CodeTrials database.
