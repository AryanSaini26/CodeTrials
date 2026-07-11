# Demo Site Guide

The demo microsite is a static, local demo of the buyer-visible CodeTrials story. It summarizes
setup, telemetry, agent sessions, ADR, Trust Center, evidence, proof, and assessment deliverables
without exposing private implementation material.

Generate it:

```bash
codetrials market demo-site generate --out site/demo/
codetrials market demo-site validate site/demo/
```

## What to show

- Overview page for the assessment narrative.
- Source-free telemetry and evidence categories.
- Risk, trust, and proof concepts.
- Clear local_demo/sample labeling.
- Links to sample reports and the demo-request schema.

## What not to show

Do not include source code, prompts, implementation logs, raw traces, diffs, repository identifiers,
private names, contact data, secrets, private comments, terminal output, or hidden verification
output.
