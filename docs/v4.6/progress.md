# v4.6 progress

## Current state

- Phase 0 complete: authority and commercial-state boundaries are documented and encoded.
- Phase 1 complete: the integration map, product RFC, architecture, and boundary docs are present.
- Phase 2 complete: AuditOps storage, privacy, CLI, readiness reports, and foundation tests are
  implemented.
- Phase 3 complete: engagement creation, capability scoping, scope-risk assessment,
  fixture-signed scope records, TrustOps-backed public-readiness controls, and applicability
  evaluation are implemented and verified with focused tests.
- Phase 4 complete: public/informational framework profiles, AIUC-1/OWASP/NIST/CSA/MCP/A2A
  mappings, framework diffing, affected-test and affected-record projections, and migration plans
  are implemented and verified with focused tests.
- Phase 5 complete: deterministic technical test-plan compilation, dependency graphing, coverage
  analysis, and explicit human approval are implemented and verified with focused tests.
- Phase 6 complete: fixture-mode controlled execution, no-network provenance, normalized results,
  cleanup/reproducibility metadata, and integrity proof hashes are implemented and verified with
  focused tests.
- Phase 7 complete: evidence sampling provenance, reviewer assignments, independence findings, and
  signed immutable reviewer judgments are implemented and verified with focused tests.
- Phase 8 complete: source-free findings, signed exception approvals, remediation plans,
  evidence-backed remediation verification, and overdue/material-risk signals are implemented and
  verified with focused tests.
- Phase 9 complete: targeted re-testing, before/after comparison, quarterly/annual cycle artifacts,
  and expiration checks are implemented and verified with focused tests.
- Phase 10 complete: signed Technical Testing Records, standalone offline verification,
  source-free explanations, buyer summaries, supersession links, and TrustOps/Trust Center
  publication projections are implemented and verified with focused tests.
- Phase 11 complete: partner workspaces, tenant-isolation verdicts, enterprise portfolio views,
  buyer verification requests, and non-fabricated partner performance metrics are implemented and
  verified with focused tests.
- Phase 12 complete: source-free underwriting-ready technical-facts exports, insurance-boundary
  statements, incident/near-miss safeguards, and signed future-partner evidence packages are
  implemented and verified with focused tests.
- Phase 13 complete: conformance scenarios, adversarial fail-closed cases, deterministic performance
  measurements, and recovery playbooks are implemented as source-free testing catalogs with focused
  tests.
- Phase 14 complete: local API, Python and TypeScript SDK surfaces, focused frontend projection,
  commercial pilot packages, extended standalone verifier support, and final readiness hooks are
  implemented and verified with focused tests.

## Verification

- `uv run ruff check .`
- `uv run pyright`
- `uv run pytest`
- `uv run codetrials v4.6 readiness`
- `uv run codetrials release check`

## Hard boundaries

- CodeTrials does not certify, accredit, issue audit opinions, or make insurance decisions.
- Technical success never becomes certification status.
- Private audit material remains local, gitignored, deletable, and excluded from public artifacts.
