# Optional MCP Transaction Extension

CodeTrials does not modify core MCP. An additive metadata envelope carries transaction and step IDs,
idempotency fingerprint, resource precondition, reservation handle, prepare token, request kind, and
receipt hash. State handles and long-running tasks retain the same transaction binding.
