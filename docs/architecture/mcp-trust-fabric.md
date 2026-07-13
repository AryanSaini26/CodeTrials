# MCP Trust Fabric architecture

CodeTrials v3.5 adds a source-free posture layer for MCP servers and agent tools. It composes
existing CodeTrials evidence systems rather than rebuilding Gateway, Sensor, Context Firewall,
Skillchain, ADR, Trust Center, Change Assurance, Live GitHub, or the proof framework.

## Flow

```text
raw local fixture or confirmed local MCP config
  -> normalized source-free MCP inventory
  -> auth and OAuth posture
  -> descriptor, drift, and permission risk
  -> capability attestation
  -> trust policy decision
  -> MCP-BOM
  -> evidence bundle
  -> signed proof
  -> reports, PR/check artifacts, feeds, dashboard/API/SDK, demo pack, privacy check
```

The raw fixture/config input is used only in memory. Persisted artifacts must contain only hashes,
buckets, categories, counts, reason codes, signatures, labels, and limitations.

## Core artifacts

- `normalized-mcp-inventory.json`: server/tool identity hashes, categories, permission buckets, and
  attestation/auth declarations.
- `mcp-auth-posture.json` and `mcp-oauth-posture.json`: auth, OAuth, DCR, redirect, resource, and
  delegated-auth posture buckets.
- `tool-descriptor-risk.json`, `tool-drift-risk.json`, and `tool-permission-risk.json`: descriptor
  poisoning, rug-pull, permission expansion, and data-flow risk buckets.
- `capability-attestation.json`: signed source-free capability attestation fixture.
- `mcp-policy-decision.json`: trusted/warn/approval/block/insufficient-evidence decision.
- `mcp-bom.json`: source-free MCP bill of materials over required evidence hashes.
- `mcp-trust-evidence-bundle.json` and `mcp-trust-proof.json`: evidence hash bundle and signed
  proof.
- `mcp-trust-report.html`, `mcp-trust-report.md`, `mcp-trust-pr-comment.md`, and
  `mcp-trust-check.json`: human and CI-facing summaries.
- `*-mcp-feed.json`: Gateway, Change, Trust, Live, and ADR integration feeds.
- `mcp-trust-privacy-check.json`: source-free privacy-boundary check result.

## Runtime and security boundaries

MCP Trust is not a sandbox and does not execute or proxy MCP calls. It classifies posture from local
evidence and produces policy/proof artifacts that other CodeTrials systems can consume. Configured
agent and MCP tool execution still requires the existing Gateway/runtime controls.

v3.5 remains fixture-first and local-first. Local discovery is dry-run and confirm-gated. The
implementation does not scan arbitrary third-party MCP servers or contact external systems.

Public artifacts are guarded by `assert_mcp_public_artifact` and can be audited with:

```console
uv run codetrials mcp-trust privacy check --target .codetrials/mcp-trust/latest
```

See [MCP Trust privacy boundaries](../security/mcp-trust-privacy-boundaries.md) for the exact
source-free rules and limitations.

## Demo path

For a credential-free local demo:

```console
uv run codetrials mcp-trust demo pack trusted-local-github --out mcp-trust-demo/
uv run codetrials mcp-trust benchmark run all --out .codetrials/mcp-trust/benchmarks/latest
uv run codetrials mcp-trust benchmark report latest --out mcp-trust-benchmark.html
uv run codetrials dashboard
```

The deterministic demo pack includes reports, proofs, feeds, PR/check artifacts, benchmark evidence,
scripts, architecture notes, and local-demo limitations.
