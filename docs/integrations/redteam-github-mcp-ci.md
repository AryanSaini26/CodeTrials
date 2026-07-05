# Red-team GitHub + MCP + CI validation (v2.4)

The sellable wedge validates the AI coding-agent workflow across GitHub, MCP, and CI:

- **MCP**: secret-to-network and customer-to-public flows are blocked by the gateway data-flow guard;
  poisoned tool metadata is caught by the scanner; a cross-tool poisoning pattern honestly bypasses a
  per-tool scanner (a gap to remediate).
- **GitHub**: injection in a PR diff is blocked by the PR Firewall; overbroad GitHub App manifests are
  rejected; unknown-agent PRs are warned; a spoofed check-run honestly bypasses (needs a required-
  check-verification control).
- **CI**: agent-driven workflow edits require approval; artifact exfiltration is blocked.

Run the `github-mcp-ci` profile to validate this wedge end to end.
