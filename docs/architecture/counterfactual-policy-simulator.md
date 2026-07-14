# Counterfactual policy simulator (v3.7)

The counterfactual policy simulator estimates the effect of a policy change on the exposure blast
radius **before** the policy is applied. No live policy is ever applied.

## Policy changes

`require_approval_for_mcp_network_tools`, `block_tools_without_auth`,
`require_valid_identity_envelope`, `reduce_ci_write_scope`, `require_proof_before_pr_success`,
`require_scanner_evidence`, `expire_stale_authorizations`, `rotate_overbroad_credentials`.

## How it works

The simulator re-labels the graph edges the policy would gate or block (a `block_` policy blocks;
the rest gate to `review_required`), re-runs the blast-radius simulation on the modified graph, and
reports:

- `before_blast_radius_bucket` and `after_blast_radius_bucket`
- `direction` — `improved`, `unchanged`, or `worsened`

```console
codetrials exposure policy-simulator template --out exposure-policy-simulation.yaml
codetrials exposure policy-simulator validate exposure-policy-simulation.yaml
codetrials exposure policy-simulator run --policy exposure-policy-simulation.yaml --out counterfactual-policy-result.json
codetrials exposure policy-simulator explain counterfactual-policy-result.json
```

The simulation is counterfactual only — it never applies a live policy or changes any real system.
Output is source-free: policy-change categories and blast-radius buckets only.
