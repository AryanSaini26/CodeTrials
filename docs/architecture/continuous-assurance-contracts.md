# Continuous Assurance Contracts (v4.1)

CodeTrials Continuous Assurance turns a completed v4.0 assessment into a continuously evaluated,
machine-readable **AI Agent Assurance Contract**. It composes and evaluates the source-free evidence
the existing v3.x/v4.0 systems already produce — it is **not a new detector**, SIEM, IAM, generic
fleet manager, legal contract platform, compliance certification product, automated remediation
service, hosted SaaS, or billing platform, and it never guarantees security or fabricates ROI.

## The pipeline

```
Contract → Compile → Run → Results → Exceptions/Remediation → Manifest → Proof → Reports → Renew
```

1. **Contract** (`contract create`) — a versioned, source-free contract of measurable objectives.
   Profiles are templates (not compliance claims). Scope is expressed as buckets and counts.
2. **Compile** (`contract compile`) — a deterministic, hashable evaluation plan; the same contract
   always produces the same plan. Unsupported objectives are labelled, never silently dropped.
3. **Run** (`contract run`) — evaluates each objective from its adapter's source-free evidence
   summary. Idempotent: the same evidence yields the same result hash. Runs are hash-chained in a
   source-free result ledger.
4. **Results** (`contract results`) — objective statuses (`met`, `at_risk`, `breached`,
   `insufficient_evidence`, `not_applicable`) and an aggregate contract status (`healthy`,
   `at_risk`, `breached`, `insufficient_evidence`, `expired`). No fake numeric grades.
5. **Exceptions / remediation** (`contract exceptions`, `contract remediation`) — accountable
   follow-through without changing any customer system. Escalation recommends a category only.
6. **Manifest & proof** (`contract evidence`, `contract proof`) — a signed proof over the evidence
   manifest, independently verifiable offline with `codetrials-verify`.
7. **Reports** (`contract report weekly|executive|qbr`) — recurring buyer-facing reports.
8. **Renew** (`contract renewal readiness|package`) — evidence-backed renewal readiness and an
   expansion package based on real uncovered surfaces.

## Reuse, never rebuild

The run composes existing subsystem artifacts through source-free adapters (Identity, MCP Trust,
Change, Live, Exposure, Control Tower, Gateway, ADR, Trust, Evidence Router, Assessment). See the
[integration map](../engineering/v4.1-assurance-contracts-integration-map.md).
