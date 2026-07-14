# Control choke points (v3.7)

A control choke point is a single control that, if applied, would reduce the greatest number of
risky exposure paths. The finder ranks controls by **bucketed impact** — never fake precision — and
every recommendation is non-executing.

## Choke-point categories

`require_human_approval`, `reduce_github_scope`, `reduce_ci_scope`, `block_mcp_tool`,
`require_mcp_auth`, `expire_authorization`, `rotate_credential`, `enforce_gateway_policy`,
`require_scanner_evidence`, `require_proof_before_merge`, `refresh_trust_evidence`,
`enable_adr_detection`.

## How it works

The finder considers the risky, non-blocked exposure paths and, for each choke-point category,
counts how many of them contain a node category the control would neutralize. Each choke point
reports:

- `covered_path_count_bucket` — how many risky paths it touches
- `impact_bucket` — `none`/`low`/`medium`/`high`, derived from coverage ratio
- `worst_risk_reduced_bucket` — the worst path risk it would cut

Choke points are sorted by impact then by worst risk reduced.

```console
codetrials exposure chokepoints find --out control-chokepoints.json
codetrials exposure chokepoints explain control-chokepoints.json
```

Recommendations are advisory only — the finder never grants, revokes, blocks, or applies a control.
Output is source-free: choke-point categories and buckets only.
