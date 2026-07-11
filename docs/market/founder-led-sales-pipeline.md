# Founder-Led Sales Pipeline

CodeTrials uses this pipeline to keep Public Launch Surface follow-up local and source-free.

The market pipeline is a small local tracker for founder-led discovery. It is not a CRM. It stores
category-only lead records so a founder can move a buyer from target to discovery, demo, pilot
scoping, proposal, pilot, or follow-up without storing private names or contact data in launch
artifacts.

Commands:

```bash
codetrials market pipeline init --out .codetrials/market/latest/pipeline.json
codetrials market pipeline add-lead --persona appsec --stage discovery --source warm_intro \
  --out .codetrials/market/latest/pipeline.json
codetrials market pipeline move-lead lead-0001 --stage demo \
  --out .codetrials/market/latest/pipeline.json
codetrials market pipeline summary --out pipeline-summary.md
```

## Stored fields

Lead records use persona category, company-size bucket, industry bucket, source category, stage,
qualification bucket, last-touch bucket, next-action category, optional notes hash, and local
artifact links.

## Privacy rule

Store only buckets and local artifact references. Keep names, emails, company names, URLs,
repository identifiers, raw notes, and secrets outside public launch artifacts.
