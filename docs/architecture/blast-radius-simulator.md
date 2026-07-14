# Blast-radius simulator (v3.7)

The blast-radius simulator estimates what a compromised agent, stale authorization, poisoned MCP
tool, overbroad credential, GitHub/CI abuse, missing proof, or control gap could reach — **before**
it causes damage. Simulations are safe, deterministic, and non-exploitative: no live system is
touched and no exploit payload is ever generated.

## Scenarios

`compromised-agent`, `stale-authorization`, `poisoned-mcp-tool`, `overbroad-credential`,
`github-write-abuse`, `ci-write-abuse`, `missing-proof-before-merge`, `gateway-policy-gap`,
`trust-evidence-stale`, `adr-detection-missing`.

## How it works

Each scenario seeds from the node categories it stresses, then walks the graph edges. A `blocked`
edge stops propagation; `unblocked` and `review_required` edges are counted. The simulator reports:

- `reachable_node_count_bucket`, `reachable_tool_categories`, `reachable_permission_categories`,
  `reachable_change_categories`
- `blocked_path_count_bucket`, `unblocked_path_count_bucket`, `review_required_path_count_bucket`
- `missing_control_categories`, `missing_evidence_categories`
- `blast_radius_bucket` (`none`/`low`/`medium`/`high`/`critical`/`unknown`)

The blast-radius bucket is derived from reachability, unblocked propagation, missing controls,
missing evidence, and the worst reachable node risk. A `critical` radius emits
`EXPOSURE_BLAST_RADIUS_CRITICAL`.

```console
codetrials exposure blast-radius simulate --scenario compromised-agent --out blast-radius-simulation.json
codetrials exposure blast-radius explain blast-radius-simulation.json
```

Simulations never scan real clouds, identity providers, or networks, and never generate exploit
payloads. Output is source-free: buckets and categories only.
