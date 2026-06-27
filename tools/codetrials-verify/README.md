# codetrials-verify

`codetrials-verify` is the lightweight offline verifier for CodeTrials Agent
Change Verification artifacts.

It does not need a repository checkout, database, network access, or source
code. It verifies portable JSON/ZIP artifacts such as:

- Agent Change Records / ACV packages;
- AI-SBOM JSON summaries;
- signed agent attestations;
- evidence ZIP bundles.

Usage:

```bash
codetrials-verify acv-package.json
codetrials-verify ai-sbom.json
codetrials-verify attestation.json
codetrials-verify evidence.zip
```

The command prints `VERIFIED` or `FAILED` and exits nonzero on invalid artifacts.
