# Local agent wrapper

Capture local agent/command execution (`sensor run`). Modes: fixture (default), dry-run, and local-confirmed (confirm-gated). Stores command/tool categories, exit/duration buckets, and hashes — never raw command output, prompts, code, diffs, paths, or secrets.

All operations are local-first, deterministic, and source-free. See
[the architecture doc](../architecture/agent-telemetry-sensor-runtime.md).
