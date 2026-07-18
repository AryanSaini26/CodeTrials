# Founder-led outreach

Phase 6 adds editable outreach assets. CodeTrials generates templates only; Aryan sends messages
manually after real research.

Generate vendor messaging:

```bash
uv run codetrials commercial founder-outreach vendor --out vendor-outreach.json
```

Generate enterprise messaging:

```bash
uv run codetrials commercial founder-outreach enterprise --out enterprise-outreach.json
```

Generate partner messaging:

```bash
uv run codetrials commercial founder-outreach partner --out partner-outreach.json
```

Generate the five-touch sequence:

```bash
uv run codetrials commercial founder-outreach sequence --out five-touch-sequence.json
```

Generate the human-only execution checklist:

```bash
uv run codetrials commercial founder-outreach checklist --out outreach-checklist.json
```

## Boundary

Claude/Codex may generate templates, but must not send outreach. Aryan performs personalization,
warm-introduction requests, public posts, follow-ups, and recording of real outcomes.
