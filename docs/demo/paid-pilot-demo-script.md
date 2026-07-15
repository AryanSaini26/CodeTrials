# Paid pilot demo script

A source-free, `local_demo` / `pilot_candidate` walkthrough. It makes no external calls and stores no
private data.

## 3-minute demo

```
uv run codetrials pilot-appliance init --out .codetrials/pilot-appliance/latest
uv run codetrials pilot-appliance compose generate --out deploy/pilot/compose.yaml
uv run codetrials pilot-appliance health --out .codetrials/pilot-appliance/latest/pilot-health.json
uv run codetrials assessment init --out .codetrials/assessment/latest
uv run codetrials assessment scope init --out .codetrials/assessment/latest/assessment-scope.yaml
uv run codetrials assessment connect plan --out .codetrials/assessment/latest/connection-plan.json
uv run codetrials assessment run --out .codetrials/assessment/latest/assessment-run.json
uv run codetrials assessment findings collect --out .codetrials/assessment/latest/assessment-findings.json
uv run codetrials assessment proof latest --out .codetrials/assessment/latest/assessment-proof.json
uv run codetrials assessment proof verify .codetrials/assessment/latest/assessment-proof.json
```

## 10-minute demo

Walk the full pilot: install the self-hosted appliance, run the fresh-clone install doctor, scope the
assessment, plan connectors, run the orchestration over the v3.x proof systems, review findings,
generate the remediation roadmap, sign the evidence proof, produce the buyer report and executive
summary, generate the security review package, and present pilot success metrics plus the
continuous-monitoring renewal proposal. Show the Assessment workflow at `/assessment`.

## Guarantees

- Source-free: categories, buckets, and hashes only.
- `local_demo` / `pilot_candidate` labels are visible on every artifact and page.
- No external calls; deterministic and offline.
- No fabricated customers, revenue, production, compliance, or ROI claims.

The demo pack (`codetrials assessment demo-pack`) writes every artifact plus 3-minute and 10-minute
scripts, a screenshot checklist, and the security review package.
