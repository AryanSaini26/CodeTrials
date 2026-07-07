# Agent Detection & Response (ADR)

CodeTrials Agent Detection & Response (v2.5) is the detection-and-response layer for AI coding
agents. It turns the existing Gateway, Enterprise Gateway, Red Team, AgentOps, Skillchain,
WorkGraph, and Incident Forensics layers into one product that answers:

> Which AI-agent sessions are risky right now, what caused the risk, what tools/data/credentials
> were involved, what controls fired, what response should happen, and what evidence proves it?

## Pipeline

```text
Enterprise telemetry
  -> agent session normalization
  -> detection rules
  -> behavioral baselines
  -> correlation graph
  -> risk scoring
  -> investigation timeline
  -> response recommendation
  -> confirm-gated response action
  -> signed incident evidence
  -> SOC/SIEM export
  -> Intelligence feedback
```

Each stage is a thin module under `src/codetrials/adr/`. ADR **reuses** existing controls as
telemetry sources and response actuators; it does not rebuild AgentOps, WorkGraph, Skillchain,
Gateway, Enterprise Gateway, Red Team, proof signing, Intelligence, dashboards, APIs, SDKs, or demo
infrastructure.

## Design principles

- **Local-first, fixture-first, deterministic.** No live network calls in tests; no background jobs.
- **Non-destructive.** Response actions are confirm-gated and route to existing actuators; fixture
  mode never mutates real systems.
- **Privacy-preserving.** Every public artifact carries only categories, buckets, decisions, reason
  codes, artifact hashes, and signatures — verified by an automated forbidden-key check.
- **Proof-backed.** Each run produces a tamper-evident, independently verifiable HMAC proof.

## Not real-time production monitoring

ADR is a detection-and-response *workflow* driven by ingested telemetry and (optionally) external
CI. It does not claim always-on, real-time production coverage; the highest supported conceptual
cadence is hourly, via external schedulers.

See also: [ADR telemetry model](adr-telemetry-model.md), [ADR session model](adr-session-model.md),
[ADR detection engine](adr-detection-engine.md), [ADR correlation graph](adr-correlation-graph.md).
