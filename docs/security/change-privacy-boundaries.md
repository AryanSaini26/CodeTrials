# Change Privacy Boundaries

CodeTrials v3.3 is source-free by design. The change assurance pipeline stores public-safe buckets and hashes so teams can reason about agentic change risk without copying private implementation material into reports, feeds, or demos.

## Never stored

The change package must not store:

- raw source code
- raw diffs or patches
- raw prompts or completions
- raw logs or terminal output
- exact repository identifiers
- network locators
- file locations
- people or contact identifiers
- credentials
- customer data
- private incident notes

## Allowed fields

Allowed fields are categories and buckets such as change hash, PR hash, agent category, session hash, trace hash, source-system category, tool category, permission category, credential-scope category, MCP posture bucket, scanner category, scanner status bucket, issue-count bucket, severity bucket, scan freshness bucket, CI/review buckets, data label, risk bucket, policy decision, recommendation state, reason code, artifact hash, proof status, signature, and `local_demo`/sample labels.

## Enforcement

Each pipeline stage validates forbidden keys before persisting artifacts. Public outputs reuse the same source-free projection: CLI JSON, reports, feeds, GitHub markdown/check JSON, dashboard responses, and frontend demo data.

When a fixture intentionally represents unsafe evidence, CodeTrials still records only the category or bucket. It must never echo matched private material into a finding, proof, feed, report, dashboard response, or generated demo pack.
