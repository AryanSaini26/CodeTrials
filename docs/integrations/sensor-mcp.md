# MCP sensor

Ingest MCP tool-call telemetry (`sensor mcp ingest-fixture`) and derive authorization posture categories (`auth-check`). Rejects raw tool inputs/outputs; stores tool/server/permission/scope categories and hashes only.

All operations are local-first, deterministic, and source-free. See
[the architecture doc](../architecture/agent-telemetry-sensor-runtime.md).
