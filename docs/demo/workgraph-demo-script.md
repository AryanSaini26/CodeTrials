# Agentic WorkGraph demo script

A 10-minute walkthrough over safe, local fixtures. Nothing runs a real agent, merges a PR, or
deploys.

## Setup

```bash
uv sync --all-groups
codetrials workgraph init
codetrials workgraph requirement create --from-file fixtures/workgraph/requirements/billing-limits.md
codetrials workgraph impact analyze
codetrials workgraph compile
codetrials workgraph validate .codetrials/workgraph/latest/workgraph.json
```

## Story

1. **Requirement + ambiguity** — the billing requirement is classified as a payment-domain feature;
   the ambiguity guard flags release risk.
2. **Impact + compile** — impact analysis picks the `payment-change` template with human review and
   release assurance.
3. **Simulate + route** — `codetrials workgraph simulate latest` and `codetrials workgraph route
   latest`: sensitive nodes route to human ownership.
4. **Run (fixture)** — `codetrials workgraph run latest --mode fixture`: independent nodes verify,
   human/sensitive nodes stop for approval, downstream nodes block.
5. **Monitor + verify + retry** — pauses, verification statuses, and retry planning.
6. **Conflicts + integrate + release gate** — `codetrials workgraph integrate latest` and
   `codetrials workgraph release-gate latest`.
7. **Proof + report** — `codetrials workgraph proof latest`, `codetrials workgraph proof verify
   ...`, `codetrials workgraph report latest --out workgraph-report.html`.
8. **Playbook** — `codetrials workgraph playbook compile latest` on a fully verified graph.

## Talking points

Confirm-gated execution, human review for sensitive nodes, no auto-merge/deploy, honest limitations,
and a verifiable proof. A one-command demo pack is available: `codetrials workgraph demo-pack`.
