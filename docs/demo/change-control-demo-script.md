# Change Control Demo Script

This is a deterministic local demo for CodeTrials v3.3. It uses sample fixtures only and makes no customer, revenue, production, or compliance claims.

## One-minute framing

“CodeTrials is not another code scanner. Scanners already inspect code and dependencies. CodeTrials sits above them as a source-free assurance layer for AI-agent-authored changes. It asks whether the change has enough trusted evidence to approve, review, or block—and it can prove why.”

## Commands

```bash
uv run codetrials change init --out .codetrials/change/latest
uv run codetrials change demo-fixture create --scenario mcp-network-tool-review --out change-demo-fixture.json
uv run codetrials change-benchmark run all --out .codetrials/change-benchmarks/latest
uv run codetrials change feed trust --out trust-change-feed.json
uv run codetrials change feed intelligence --out intelligence-change-feed.json
uv run codetrials change report --out change-assurance-report.html
uv run codetrials change pr-comment latest --out change-pr-comment.md
uv run codetrials change check latest --out change-check.json
uv run codetrials change demo-pack --scenario agentic-change-assurance --out change-demo/
uv run codetrials v3.3 readiness
```

## Talk track

1. Show the change record: it contains hashes and categories, not source code.
2. Show scanner evidence: scanner status is evidence, not a duplicated scanner result.
3. Show agentic context: MCP and Gateway posture change the recommendation even when scanner evidence passes.
4. Show policy: recommendation is transparent and reason-code backed.
5. Show proof: artifacts are bound by hashes and signature.
6. Show frontend `/change`: Evidence Graph makes the decision understandable without private material.

## Expected outcome

The default demo can produce review/block outcomes depending on fixture. That is intentional. A non-approve result demonstrates the assurance layer working; it does not claim a real vulnerability or real customer incident.
