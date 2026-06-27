# Demo pack and standard website

Batch 12 packages the Agent Change Verification Standard into demo-ready
artifacts:

```bash
codetrials demo-pack generate --out demo-pack/
codetrials site standard --out site/standard
codetrials v1.2 readiness
```

`demo-pack generate` writes a self-contained narrative, north-star script,
sample report, ACV sample JSON, and screenshot placeholders.

`site standard` writes offline HTML pages for the schema, docs, examples,
external verifier, AI Agent PR Firewall, and funding narrative.

`v1.2 readiness` checks that the ACV package model, standard docs, verifier,
PR Firewall, policy compiler, badges/registry, Trust Index v2 docs, demo pack,
and standard-site generator are present.
