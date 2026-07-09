# OpenTelemetry export

Export canonical traces as OTLP-style JSON, JSONL, Splunk HEC, Elastic bulk, Sigma rule, or Markdown (`sensor export --format`). Every exporter runs the privacy check first and emits source-free fields only.

All operations are local-first, deterministic, and source-free. See
[the architecture doc](../architecture/agent-telemetry-sensor-runtime.md).
