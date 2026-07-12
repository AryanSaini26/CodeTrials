# Scanner Evidence Boundaries

CodeTrials complements scanner products by ingesting scanner status as source-free evidence. It does not implement a scanner and does not compete with scanner findings.

## What scanners own

External scanners own code and dependency analysis, rule execution, SARIF generation, finding descriptions, remediation suggestions, and vendor-specific severity logic.

## What CodeTrials owns

CodeTrials owns:

- translating scanner status into buckets
- combining scanner posture with agent/MCP/ADR/Trust/Gateway evidence
- deciding whether the agentic change should be approved, reviewed, blocked, or marked insufficient
- binding the decision into an evidence bundle and proof
- producing source-free reports and artifacts

## Integration boundary

Scanner integrations should provide a sanitized projection. If a future importer reads raw scanner output, it must reduce that output in memory and persist only allowed buckets, counts, categories, reason codes, and hashes. Raw finding descriptions, code excerpts, locations, repository identifiers, network locators, and private metadata must be dropped before storage.
