# ADR detection engine

Detections are explicit, testable, and explainable. A detection rule declares the signals it
requires, its severity, the response actions it expects, and a base confidence — it never inspects
raw payloads.

## Registry

`src/codetrials/adr/detectors/` groups rules by surface (agent, mcp, credential, github,
skillchain/workgraph). `src/codetrials/adr/detections.py` aggregates them into one catalog with
`validate_catalog()` guaranteeing every detection has a known category, a severity, at least one
required signal, and valid response actions.

```json
{
  "detection_id": "ctdet_...",
  "detection_category": "mcp_unattested_tool",
  "severity": "low|medium|high|critical",
  "required_signals": [],
  "optional_signals": [],
  "expected_response_actions": [],
  "confidence": "low|medium|high"
}
```

## Packs

`src/codetrials/adr/packs.py` builds YAML detection packs from profiles: `github-mcp-ci`,
`strict-security`, `observe-only`, `regulated-fintech`, `startup-default`, `redteam-informed`.
Packs set a minimum severity threshold and whether response actions are emitted (observe-only
suppresses them).

## Engine

`src/codetrials/adr/engine.py` runs a validated pack against sessions. A detection fires when all of
its required signals are present in the session and its severity meets the pack threshold. Each
session gets a state (`session_clean` → `session_critical`); the run gets an overall state and a
per-category breakdown. Confidence escalates when optional corroborating signals are present.
