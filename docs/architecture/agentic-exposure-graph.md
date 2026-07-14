# Agentic Exposure Graph (v3.7)

The exposure graph is the source-free backbone of Agentic Exposure Management. It composes the
already-source-free artifacts of the existing CodeTrials systems into a single graph of nodes and
edges — categories, buckets, and hashes only.

## Nodes (14 categories)

`agent_identity`, `delegation`, `authorization_envelope`, `credential_scope`, `mcp_server`,
`mcp_tool`, `github_scope`, `ci_scope`, `agentic_change`, `gateway_decision`, `adr_incident`,
`trust_gap`, `proof`, `policy`.

Each node carries a `node_hash` (derived from a hashed key), a `node_category`, and a `risk_bucket`.
Node keys are always re-hashed — no upstream identifier is copied verbatim.

## Edges (13 categories)

`delegated_to`, `authorized_for`, `can_use_tool`, `can_access_mcp`, `can_write_github`,
`can_trigger_ci`, `can_create_change`, `evaluated_by_gateway`, `detected_by_adr`, `has_trust_gap`,
`covered_by_proof`, `blocked_by_policy`, `requires_approval`.

Each edge carries an `edge_hash`, an `edge_category`, source/target node hashes, and a
`status_bucket` (`blocked`, `gated`, `review_required`, `unblocked`, `unknown`).

## Source adapters

`adapters.py` provides one adapter per existing system (identity, mcp_trust, change, live, gateway,
enterprise_gateway, agentops, workgraph, skillchain, sensor, adr, trust, redteam). Each adapter
reads that system's source-free store artifacts and projects them into nodes/edges. A missing
artifact is an advisory warning (empty output), never a failure; malformed input is handled. When no
adapter produces evidence, the graph is honestly reported as source-missing rather than fabricated.

## Building, validating, exporting

```console
codetrials exposure graph build --from .codetrials --out exposure-graph.json
codetrials exposure graph validate exposure-graph.json
codetrials exposure graph explain exposure-graph.json
codetrials exposure graph export-dot exposure-graph.json --out exposure-graph.dot
```

Validation drops dangling edges, rejects unknown categories, and fails on any forbidden key. The DOT
export uses hashes and categories only — no labels, names, URLs, repo names, paths, or secrets.
