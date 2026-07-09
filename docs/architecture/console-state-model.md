# Console state model

One `console-state.json` powers every page:

```json
{
  "schema_version": "1.0",
  "generated_at": "...",
  "mode": "local | local_demo",
  "setup": {},
  "sessions": [],
  "incidents": [],
  "trust": {},
  "evidence": {},
  "reports": [],
  "recommended_next_actions": [],
  "privacy": {},
  "proofs": {}
}
```

`console.state.build_state(base)` reads whatever `.codetrials/<area>/latest` artifacts exist and
delegates to the summary models (`setup`, `sessions`, `incidents`, `trust`, `evidence`) plus the
recommended-actions engine. Missing optional systems become warnings, not hard failures. Every field
is a category, bucket, hash, reason code, or timestamp; `find_forbidden_keys` guards the state before
it is returned.
