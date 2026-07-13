# MCP Trust Fabric demo script

This script demonstrates CodeTrials v3.5 MCP Trust without provider credentials, live MCP calls, or
network access. Everything is local demo data and source-free.

## Three-minute version

```console
uv run codetrials mcp-trust demo pack trusted-local-github --out mcp-trust-demo/
```

1. Open `mcp-trust-demo/README.md` and state the boundary: local demo, source-free artifacts, no
   live MCP scanning, no compliance claim.
2. Show `mcp-trust-demo/artifacts/normalized-mcp-inventory.json` for hashed server/tool identity.
3. Show `mcp-trust-demo/artifacts/mcp-policy-decision.json` for the policy decision.
4. Open `mcp-trust-demo/artifacts/mcp-trust-report.html`.
5. Point to `gateway-mcp-feed.json`, `change-mcp-feed.json`, `trust-mcp-feed.json`,
   `live-mcp-feed.json`, and `adr-mcp-feed.json` as downstream integration contracts.

## Ten-minute version

```console
uv run codetrials mcp-trust demo fixture blocked-secret-network --out blocked-fixture.json
uv run codetrials mcp-trust demo pack approval-oauth-write --out mcp-trust-approval-demo/
uv run codetrials mcp-trust benchmark run all --out .codetrials/mcp-trust/benchmarks/latest
uv run codetrials mcp-trust benchmark report latest --out mcp-trust-benchmark.html
uv run codetrials mcp-trust privacy check --target mcp-trust-approval-demo/
```

1. Explain the problem: an AI coding agent may see many MCP tools, but teams need neutral evidence
   about tool posture before trusting those tools.
2. Show the fixture summary. It contains decisions, hashes, buckets, and reason codes, not raw tool
   descriptors or private values.
3. Walk the demo pack artifacts in order: inventory, auth/OAuth, descriptor/drift/permission risk,
   attestation, policy decision, MCP-BOM, evidence bundle, and proof.
4. Open the HTML report, PR comment, and check artifact to show how the same evidence can fit a
   review or CI workflow.
5. Open the benchmark report and note that scenarios cover trusted, blocked, approval-required,
   insufficient-evidence, proof, feed, and report outcomes.
6. Run the privacy check and explain that it records violation categories only. It is a guard for
   generated artifacts, not a substitute for sandboxing or secret rotation.
7. End with limitations: v3.5 does not proxy live MCP calls, does not certify compliance, and does
   not contact external services.

## Dashboard walkthrough

```console
uv run codetrials dashboard
```

Open `/mcp-trust` for the overview. Section pages cover inventory, auth/OAuth, risk, attestation,
policy, MCP-BOM, evidence/proof, reports, and feeds. Artifact links are allowlisted and
traversal-safe.
