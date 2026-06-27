# CodeTrials AI-SBOM

The AI Software Bill of Materials describes an agent-generated change at the
runtime-evidence level. It is designed for enterprise reviewers who need to know
what an agent did without receiving raw source code, raw diffs, prompts, logs,
or secrets.

Generate JSON:

```bash
codetrials ai-sbom generate latest --format json --out ai-sbom.json
```

Generate Markdown:

```bash
codetrials ai-sbom generate latest --format markdown --out ai-sbom.md
```

Generate a CycloneDX-inspired extension document:

```bash
codetrials ai-sbom generate latest \
  --format cyclonedx-extension \
  --out ai-sbom.cdx.json
```

Verify against local runtime evidence:

```bash
codetrials ai-sbom verify ai-sbom.json
```

Explain for auditors:

```bash
codetrials ai-sbom explain ai-sbom.json
```

## Included fields

New AI-SBOMs use `ai-sbom/1.0` and include:

- agent identity/version/model placeholders;
- runtime session ID and repo ID;
- intent hash;
- policy proof and ACV package hash slots;
- aggregate file/test/dependency/CI counts;
- command, network, and tool-call categories;
- policy decision counts and approval counts;
- evidence manifest hash.

The artifact intentionally keeps paths/content redacted where exposing them
would leak source structure or private implementation detail.
