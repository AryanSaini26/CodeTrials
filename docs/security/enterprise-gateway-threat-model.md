# Enterprise gateway threat model (v2.3)

## Assets

Agent identities, tool/MCP surfaces, repos, CI systems, credential scopes, and the audit
trail. All are represented as buckets, categories, hashes, and decisions — never raw data.

## Threats and mitigations

- **Unsafe tool/data flow** (secret-like data to a network tool) → data-flow control blocks it
  (`GATEWAY_SECRET_TO_NETWORK_BLOCKED`).
- **Unsigned/unauthenticated MCP tools** → flagged at discovery; signature-invalid tools block.
- **Tool poisoning** (hidden instructions, impersonation) → metadata-risk scan quarantines.
- **Agent-driven supply-chain risk in CI** → CI evaluation requires approval for agent-triggered
  deploys and workflow edits.
- **Credential scope abuse** → fixture broker denies sensitive scopes under strict policy; no
  secret values exist to leak.
- **Evidence tampering** → hash-chained audit log and HMAC-signed proof detect any change.

## Trust boundaries

Local-first; no live external calls in evaluation or tests. Blocking, quarantine, kill, and
credential revocation are confirm-gated.
