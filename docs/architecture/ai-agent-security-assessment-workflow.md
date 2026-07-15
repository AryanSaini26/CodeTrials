# AI Coding Agent Security Assessment workflow

The assessment is a productized, buyer-facing workflow over the existing v3.x proof systems. It is
**not a new detection engine** — it orchestrates and packages the source-free evidence those systems
already produce.

## The workflow

```
Scope → Connect → Run → Review findings → Remediate → Report → Proof → Renew
```

1. **Scope** (`assessment scope init|validate`) — a source-free scope: which evidence source
   categories are enabled and per-area scope depth. Source-free mode is required; success criteria
   are bucketed.
2. **Connect** (`assessment connect plan|doctor`) — a connection plan for evidence sources. Missing
   optional connectors are warnings; missing required connectors block the assessment. Status
   buckets and env-variable names only.
3. **Run** (`assessment run`) — orchestrates Live GitHub/CI, Change Assurance, MCP Trust, Identity,
   Exposure, Control Tower, and Evidence Router in a buyer-friendly sequence over their signed
   proofs.
4. **Review findings** (`assessment findings collect|review`) — findings deduped by hash and
   category with a priority bucket; a lightweight review workflow with status buckets and note
   categories only (no raw notes), dry-run/confirm-gated.
5. **Remediate** (`assessment remediation roadmap`) — a 7/30/60-day + continuous roadmap linking
   finding and evidence hashes. No fake ROI.
6. **Report** (`assessment report`, `assessment executive-summary`) — buyer-ready report and
   executive summary.
7. **Proof** (`assessment evidence package`, `assessment proof latest|verify`) — a signed assessment
   proof over the evidence bundle.
8. **Renew** (`assessment success-summary`, `assessment renewal-proposal`) — bucketed pilot success
   metrics and a continuous-monitoring renewal proposal.

## Positioning

CodeTrials sells a **source-free AI Coding Agent Security Assessment**, not a generic AI security
platform. The clear path from assessment to continuous monitoring (the Control Tower) is the renewal
wedge. No compliance, customer, revenue, or ROI claims are made.
