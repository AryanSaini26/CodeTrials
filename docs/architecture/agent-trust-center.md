# Agent Trust Center

CodeTrials Agent Trust Center (v2.6) is the AI-governance evidence-automation layer. It turns the
evidence that existing layers already produce — Gateway, Enterprise Gateway, Red Team, ADR,
Skillchain, WorkGraph, AgentOps, audit logs, policy packs, and signed proofs — into a unified trust
and governance product. It answers:

> Can we prove which AI coding agents exist, what they can access, what controls protect them, what
> incidents occurred, what red-team tests were run, what evidence exists, what gaps remain, and how
> this maps to AI governance frameworks?

## Pipeline

```text
CodeTrials evidence
  -> evidence index
  -> governance inventory
  -> control library
  -> framework mapping
  -> evidence freshness
  -> trust score
  -> governance gaps
  -> security questionnaire answers
  -> trust center export
  -> signed trust proof
  -> buyer-ready report
```

Each stage is a thin module under `src/codetrials/trust/`. The Trust Center **indexes, maps, scores,
and packages** existing evidence; it does not rebuild AgentOps, WorkGraph, Skillchain, Gateway,
Enterprise Gateway, Red Team, ADR, proof signing, Intelligence, dashboards, APIs, SDKs, or demo
infrastructure.

## Honesty and non-goals

- **No legal advice.** Nothing here is legal guidance.
- **No certification or compliance claims.** Framework mappings are *readiness/mapping* artifacts —
  never ISO, SOC 2, EU AI Act, or auditor claims.
- **No fabricated customers, revenue, usage, compliance status, or certifications.**
- **No fake audit evidence.** Demo data is clearly labeled and never treated as production evidence.
- Every public artifact carries only categories, buckets, hashes, reason codes, and signatures, and
  passes an automated forbidden-key check.

See also: [evidence index](trust-evidence-index.md), [governance inventory](trust-governance-inventory.md),
[control library](trust-control-library.md), [framework mapping](trust-framework-mapping.md),
[questionnaire engine](trust-questionnaire-engine.md).
