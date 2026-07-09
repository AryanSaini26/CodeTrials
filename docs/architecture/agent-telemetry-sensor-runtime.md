# Agent Telemetry Sensor Runtime (v2.8)

CodeTrials v2.8 is a **source-free telemetry runtime** for AI coding agents. It captures GitHub,
MCP, CI, and local-agent events, enforces a privacy policy before storage, normalizes everything
into one canonical trace schema, stores it with hash-chain integrity, exports observability/security
formats, replays sanitized traces through the existing Gateway/ADR/Trust/Red Team feeds, and
produces a signed sensor proof.

This is not a new platform layer. It reuses the existing signing/redaction helpers and downstream
systems; it *reuses, instruments, normalizes, exports, replays, and proves*.

## Pipeline

```text
ingest (github/mcp/ci/local_agent) -> privacy -> normalize -> store -> export -> replay -> feed
  -> proof -> report
```

Every artifact carries only categories, buckets, hashes, labels, and signatures — never source
code, prompts, diffs, logs, secrets, file paths, or repo names.

## Modules

`sensor.{schema,privacy,github,mcp,ci,local_agent,normalize,event_store,export,replay,feeds,
metrics,reliability,migration,proof,report,github_artifacts,schedule,intelligence_link,api,
benchmark_suite,demo_fixture,demo_pack,pilot}`.

## Boundaries

Observe-first: the sensor never auto-blocks, kills, or quarantines real actions. Local-first: there
is no hosted SaaS and no unified console in v2.8.
