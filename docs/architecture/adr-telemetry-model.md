# ADR telemetry model

ADR ingests telemetry from systems that already exist and projects each source into a **public-safe**
view: categories, buckets, decisions, and artifact hashes only.

## Sources

`enterprise`, `gateway`, `redteam`, `skillchain`, `workgraph`, `agentops`, `github`, `mcp`, `ci`,
`secrets`, `runtime`, `release`, `incident`.

Each source is read from its `.codetrials/<area>/latest` projection (a directory or a single JSON
file). Missing sources are recorded (not fatal); malformed sources are handled safely.

## Projection

`src/codetrials/adr/ingest.py` walks each source and keeps only whitelisted, public-safe keys
(category/hash/decision/bucket/status families). It then runs the shared `find_forbidden_keys`
walker as a belt-and-suspenders check. Output per source:

```json
{
  "schema_version": "1.0",
  "source": "gateway",
  "present": true,
  "status": "present",
  "categories": ["network", "block"],
  "artifact_hashes": ["..."],
  "record_count": 6,
  "projection": { "...public-safe fields only..." },
  "public_safe_summary": "gateway: present; 2 categories, 1 hashes"
}
```

## Manifest

`src/codetrials/adr/telemetry.py` builds a `telemetry-manifest.json` recording, per source, whether
it was present/missing/malformed plus a content hash and category count. The manifest is the entry
point of the pipeline and the first slot in the evidence bundle.

## Privacy

Public telemetry artifacts never contain source code, diffs, logs, traces, prompts, file paths,
repo names, company names, usernames, emails, or secret values.
