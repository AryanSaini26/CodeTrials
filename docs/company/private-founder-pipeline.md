# Private founder pipeline

Phase 5 defines the private target-list schema and founder pipeline stages without adding real
targets to public repository artifacts.

Real names, emails, research, call notes, proposals, contract status, and customer feedback belong
under:

```text
.codetrials/commercial/private/
```

Generate the private target-list schema:

```bash
uv run codetrials commercial founder-pipeline target-schema --out target-list-schema.json
```

Generate an empty CSV template:

```bash
uv run codetrials commercial founder-pipeline target-template --out .codetrials/commercial/private/target-list.csv
```

Generate the founder pipeline template:

```bash
uv run codetrials commercial founder-pipeline pipeline-template --out .codetrials/commercial/private/pipeline.json
```

Summarize source-free counts:

```bash
uv run codetrials commercial founder-pipeline summary .codetrials/commercial/private/pipeline.json
```

Run hygiene checks:

```bash
uv run codetrials commercial founder-pipeline hygiene .codetrials/commercial/private/pipeline.json
```

## Human work not completed by code

- Build the first target list: 50 agent vendors, 30 enterprise security/platform leaders, and 20
  consultancies or partners.
- Build the warm-introduction map from authorized personal/professional networks.
- Record real outcomes only.
