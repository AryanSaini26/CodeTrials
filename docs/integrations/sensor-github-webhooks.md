# GitHub webhook sensor

Ingest GitHub webhook deliveries (`sensor github ingest-fixture`), verify HMAC-SHA256 signatures (`verify-signature`), and dedupe by delivery id. Never stores PR/issue/comment text, branch/repo names, usernames, or emails — only categories and hashes.

All operations are local-first, deterministic, and source-free. See
[the architecture doc](../architecture/agent-telemetry-sensor-runtime.md).
