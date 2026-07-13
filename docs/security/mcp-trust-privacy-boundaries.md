# MCP Trust privacy boundaries

CodeTrials v3.5 MCP Trust artifacts are source-free by design. The feature may inspect local
fixtures or future confirmed local MCP configuration in memory, but persisted artifacts must contain
only hashes, buckets, categories, counts, reason codes, signatures, labels, and limitations.

## What public artifacts must not contain

- Raw MCP server descriptors, tool descriptions, parameters, prompts, completions, tool outputs, or
  traces.
- Server URLs, hostnames, usernames, email addresses, tokens, passwords, API keys, or secret-like
  values.
- Repository source, diffs, private paths, customer identifiers, production telemetry, or real
  adoption/revenue claims.
- Compliance, certification, audit, or customer-approval claims. MCP Trust outputs are
  readiness and posture signals only; they are not certifications.

## Enforcement

Every managed MCP Trust write uses `assert_mcp_public_artifact` before persistence. The guard checks
recursive forbidden keys, known secret/token patterns, unsupported public claims, and private MCP
substrings. Dashboard, API, SDK, report, feed, proof, demo, and benchmark surfaces consume the same
source-free projections.

`codetrials mcp-trust privacy check` scans a local artifact tree and writes
`mcp-trust-privacy-check.json`. The check:

- rejects symlinked artifact trees and symlinked files;
- ensures scanned files remain under the selected root;
- scans text for secret-like values and unsupported claims;
- parses JSON files to catch structural raw/private MCP keys such as `url`, `token`, or
  `raw_tool_output`;
- records only violation categories and reason codes, never the matched private value.

## Live scanning boundary

v3.5 does not perform unauthorized live MCP scanning. Local discovery remains dry-run and
confirm-gated. The privacy check scans generated local artifacts, not live MCP servers.

## Limitations

The privacy check is a defense-in-depth guard for generated artifacts. It does not sandbox configured
MCP tools, prove runtime safety, replace secret rotation, or certify compliance. Any future live
connector must preserve these boundaries and require explicit authorization before reading local MCP
configuration or contacting external systems.
