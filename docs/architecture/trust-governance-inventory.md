# Trust governance inventory

`src/codetrials/trust/inventory.py` builds a canonical, **category-level** governance inventory from
the evidence index. It reports *which categories of governance assets have evidence* and a coverage
bucket per category — never individual asset names, paths, or identities.

## Categories

`agent`, `tool`, `mcp_server`, `skill_package`, `workgraph`, `github_integration`, `ci_workflow`,
`credential_scope`, `data_label`, `policy`, `control`, `incident`, `redteam_suite`, `adr_detection`,
`audit_log`, `proof`, and `unknown`.

Each category is backed by the source systems whose evidence supports it (for example `skill_package`
is backed by Skillchain evidence). Coverage is `high` when a valid proof backs the category, `medium`
when evidence is present, `low` when weakly backed, and `unknown` when absent. Unknown assets are
represented honestly and lower confidence.

`src/codetrials/trust/coverage.py` summarizes inventory completeness across coverage dimensions
(`agent_inventory_coverage`, `tool_inventory_coverage`, `mcp_server_coverage`,
`credential_scope_coverage`, `data_label_coverage`, `policy_coverage`, `control_coverage`,
`proof_coverage`, `unknown_asset_bucket`) with an overall bucket and confidence.

The inventory is public-safe and passes the forbidden-key check.
