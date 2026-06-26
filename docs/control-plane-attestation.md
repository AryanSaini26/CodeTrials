# Agent attestation & AI-SBOM

## Signed agent attestations

A PR can *claim* to be authored by an agent; an attestation makes the claim
verifiable. It binds an agent identity to a CodeTrials runtime session and commit
range, signed with HMAC-SHA256 (key from `CODETRIALS_ATTESTATION_KEY`).

```bash
codetrials attest create latest --out attestation.json --repo owner/repo
codetrials attest verify attestation.json
codetrials attest attach-pr https://github.com/org/repo/pull/123 --attestation attestation.json
codetrials pr classify <url> --attestation attestation.json   # boosts confidence
```

A tampered or spoofed attestation fails verification and is ignored by the
classifier.

## AI-SBOM

An AI Software Bill of Materials describes exactly what an agent did in a runtime
session: identity, intent, files/categories changed, commands, network/tool
calls, policy decisions, approvals, and an evidence-manifest hash.

```bash
codetrials ai-sbom generate latest --out ai-sbom.json    # or .md
codetrials ai-sbom verify ai-sbom.json
```

Secrets, raw logs, and raw hidden-test output are **excluded by default**;
`ai-sbom verify` recomputes the evidence manifest from local history and rejects
a mismatch.
