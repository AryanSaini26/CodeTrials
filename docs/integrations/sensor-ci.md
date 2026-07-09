# CI sensor

Ingest CI workflow/check/job telemetry (`sensor ci ingest-fixture`). Suspicious CI or test suppression is represented by risk buckets and categories — never raw logs, job names, repo names, or URLs.

All operations are local-first, deterministic, and source-free. See
[the architecture doc](../architecture/agent-telemetry-sensor-runtime.md).
