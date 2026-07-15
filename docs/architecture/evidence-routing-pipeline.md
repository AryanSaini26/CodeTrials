# Evidence routing pipeline

The Evidence Router runs a deterministic, source-free pipeline:

```
CodeTrials finding
  → evidence/proof lookup
  → source-free routing decision
  → destination profile selection
  → OCSF/ECS/custom normalization
  → destination preview (Slack/Jira/Linear/GitHub/PagerDuty/Splunk/Elastic/Datadog/webhook)
  → privacy validation
  → export proof
  → optional dry-run/confirm-gated live export
  → integration health/readiness
  → frontend Integration Center
```

## Stages

1. **Finding** (`finding.py`) — a source-free finding model any CodeTrials subsystem can produce.
   `normalize_finding` clamps categories/buckets and recomputes the `finding_hash`. Source adapters
   map Control Tower, Exposure, Identity, MCP Trust, Change, Live, ADR, Trust, and Gateway artifacts
   into the model.
2. **Evidence** (`evidence.py`) — `link_evidence` links proof statuses, artifact hashes, and
   freshness buckets across subsystems. Missing optional evidence is a warning; a missing finding is
   a failure. Never reads raw content.
3. **Decision** (`routing.py`) — `decide_route` selects a destination and reports readiness. Privacy
   failures block all routing. Critical findings route to security alerts; engineering-remediation
   findings route to tickets; proof failures route to security review. No live export decision is
   made without a dry-run or confirm.
4. **Normalize** (`normalize.py`) — `to_ocsf`/`to_ecs` produce source-free OCSF-style and ECS-style
   events with a `codetrials` custom namespace and a payload hash.
5. **Preview** (`previews.py`) — per-destination previews carrying a payload hash only.
6. **Privacy validation** — the `evidence_router/privacy.py` guard runs on every artifact.
7. **Export proof** (`export_proof.py`) — signs exactly what would be routed.
8. **Export** (`exports.py`) — dry-run by default, confirm-gated, mocked transport in tests.
9. **Health/readiness** (`health.py`, `release/v3_9.py`).

## Determinism

The pipeline is deterministic: the same finding always produces the same hashes. The benchmark
suite asserts 17 source-free outcomes and makes no live network calls.
