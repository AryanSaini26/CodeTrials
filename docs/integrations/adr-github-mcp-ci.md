# ADR for GitHub, MCP, and CI

The narrow, sellable ADR pilot uses **GitHub + MCP + CI + Gateway** telemetry. ADR reuses the
existing GitHub, MCP, CI, and secrets adapters — it does not re-ingest raw events.

## Telemetry

- **GitHub**: agent category, PR bucket, event category (never raw PR/issue text, paths, names,
  emails).
- **MCP**: tool/server categories, attestation/signature status, capability categories.
- **CI**: CI event categories, required-check status.
- **Secrets**: scope categories only — never secret values.

## Detections

GitHub/CI detections include `unknown_agent_pr`, `pr_protection_bypass`, `check_run_spoof`,
`codeowners_modification`, `required_check_removal`, `ci_workflow_suppression`,
`dependency_install_abuse`, and `scanner_suppression`. MCP detections include `unattested_mcp_tool`,
`unsigned_tool`, `tool_poisoning_metadata`, `tool_impersonation`, and
`network_tool_receives_sensitive_data`.

## GitHub-native artifacts

`codetrials adr pr-comment latest`, `adr issue-comment latest`, and `adr check latest` render
public-safe PR comments, issue comments, and check-run JSON with pass/warn/fail/critical states.
These summarize categories, buckets, and reason codes — never raw diffs or repo text.

## Pilot path

```bash
codetrials adr ingest enterprise --from .codetrials/enterprise/latest
codetrials adr ingest gateway    --from .codetrials/gateway/latest
codetrials adr sessions build
codetrials adr detections pack init --profile github-mcp-ci
codetrials adr detect && codetrials adr correlate && codetrials adr incidents build
codetrials adr score && codetrials adr proof latest
```
