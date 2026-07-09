"""CodeTrials Agent Telemetry Sensor Runtime (v2.8).

A source-free telemetry runtime for AI coding agents. Captures GitHub, MCP, CI, and local-agent
events, enforces a privacy policy before storage, normalizes into canonical traces, stores them in
an integrity-checked event store, exports OpenTelemetry/Splunk/Elastic/Sigma formats, replays
sanitized traces through Gateway/ADR/Trust feeds, and produces a signed sensor proof.

This is not a new platform layer. It reuses the same signing helpers, redaction walker, and proof
boundaries as every other CodeTrials area. Public artifacts carry only categories, buckets, hashes,
reason codes, and signatures — never source code, prompts, diffs, logs, secrets, paths, or repo
names.
"""

from __future__ import annotations
