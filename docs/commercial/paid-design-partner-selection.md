# v4.4.1 paid design-partner selection

The first paid pilot should be a narrow bilateral pair:

- one AI-agent vendor with a real enterprise prospect;
- one enterprise relying-party policy owner;
- one protected GitHub, MCP, CI, or internal-platform workflow;
- technical contacts on both sides;
- agreed data boundary;
- agreed end-of-pilot decision.

CodeTrials can generate source-free templates and checklists, but it cannot mark a real pair as
selected without human evidence in `.codetrials/commercial/private/`.

Useful commands:

```bash
uv run codetrials commercial design-partner pair-template --out pair.json
uv run codetrials commercial design-partner score-pair pair.json
uv run codetrials commercial design-partner scoping-template --out technical-scoping.json
```

Customer-specific implementation stays blocked until a paid scope and payment commitment exist.
