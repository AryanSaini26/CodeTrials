# Gateway kill switch and quarantine

Enforcement (`enforcement`) provides confirm-gated quarantine and kill actions.

- `quarantine tool <id> --confirm` and `quarantine server <id> --confirm` mark a subject
  `tool_quarantined` (`gateway_quarantine_tool`). The policy engine blocks future calls to a
  quarantined tool (`GATEWAY_MCP_TOOL_POISONING_RISK`).
- `kill session <id> --confirm` and `kill agent <id> --confirm` produce a kill event
  (`gateway_kill_session`, `GATEWAY_KILL_SWITCH_TRIGGERED`); a killed agent is blocked from future
  calls.

Every action requires `--confirm` and produces a public-safe event (subject hash, reason code,
decision, status). Quarantine and kill events feed Incident Forensics as aggregate signals and are
bound into the gateway evidence bundle and proof.
