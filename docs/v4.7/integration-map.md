# CodeTrials v4.7 Integration Map

This map defines how v4.7 reuses existing CodeTrials systems for the Agent Risk Intelligence Network + Underwriting Evidence Exchange.

CodeTrials provides technical facts, provenance, analytics, and decision support. Binding choices remain with authorized human reviewers outside CodeTrials.

| Capability | Existing owner | v4.7 use | Extension | Duplicate risk |
| --- | --- | --- | --- | --- |
| AuditOps records | `codetrials.auditops` | signed technical testing evidence | evidence-status buckets | low |
| TrustOps evidence | `codetrials.trustops` | underwriting evidence graph projection | evidence graph view | low |
| Exposure profiles | `codetrials.exposure` | authority, tool, dependency, and data-sensitivity normalization | underwriting exposure taxonomy | low |
| Incident timelines | `codetrials.incident` | near-miss and incident categories | impact/frequency buckets | low |
| Continuous signals | `codetrials.signals` | condition and covenant monitoring | renewal deltas | low |
| Assurance contracts | `codetrials.contracts` | technical conditions and renewal comparison | underwriting language projection | low |
| Passports | `codetrials.exchange.passport` | subject identity and posture references | submission links | low |
| Decision receipts | `codetrials.exchange.admission` | non-binding recommendation receipt pattern | appetite/referral labels | low |
| Action permits | `codetrials.exchange.permits` | required-control state pattern | condition status projection | low |
| Control Tower | `codetrials.control_tower` | control coverage summaries | underwriting report section | low |
| Evidence Router | `codetrials.evidence_router` | package routing and manifests | underwriting package route | low |
| Privacy guards | `codetrials.underwriting.privacy` | source-free public artifact enforcement | regulated-activity guard | low |
| Reports | `codetrials.reporting` | offline record, portfolio, and renewal reports | v4.7 templates | low |
| APIs | `codetrials.api` | local dashboard/API conventions | deferred until storage stabilizes | medium |
| SDKs | `codetrials.adapters.sdk` | typed local client pattern | deferred until API stabilizes | medium |
| Commercial tooling | `codetrials.market` / `codetrials.company` | readiness and proof packaging | keep human evidence private | low |

## Data flow

1. Anonymous Agent Risk Submission enters the local underwriting workspace.
2. AuditOps and TrustOps evidence are linked by hash and status.
3. Exposure, authority, tool, dependency, and data-sensitivity categories are normalized.
4. Incident and near-miss categories add technical context.
5. A participant-configured appetite profile produces a non-binding recommendation.
6. Required technical controls become monitored conditions.
7. Continuous signals update condition status and renewal deltas.
8. Portfolio analysis summarizes shared dependency concentration.
9. Signed evidence records and renewal packages are generated as source-free artifacts.

## Ownership boundaries

- Data owner: the local participant that supplied the evidence.
- Decision owner: an authorized human reviewer outside CodeTrials.
- Privacy boundary: public outputs contain anonymous IDs, categories, hashes, statuses, and reason codes only.
- Test owner: focused v4.7 tests plus existing subsystem tests listed in the capability audit.
