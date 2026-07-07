# Trust evidence sources

The Trust Center indexes evidence that existing CodeTrials layers already produce. It reads each
area's `.codetrials/<area>/latest` projection — it does not re-run those systems.

| Source system | Artifacts indexed | Evidence category |
| --- | --- | --- |
| AgentOps | `agentops-proof.json` | proof |
| WorkGraph | `workgraph-proof.json`, `incident-feedback.json` | proof, incident |
| Skillchain | `skillchain-proof.json`, `install-proof.json` | proof |
| Gateway | `gateway-proof.json`, `gateway-policy.yaml` | proof, policy |
| Enterprise | `enterprise-proof.json`, `audit-log.jsonl`, `enterprise-policy.yaml` | proof, audit_log, policy |
| Red Team | `redteam-proof.json`, `redteam-policy-pack.yaml` | proof, policy |
| ADR | `adr-proof.json`, `adr-incidents.json` | proof, incident |
| Readiness | `.codetrials/readiness/*.json` | readiness |

## What is indexed

Only categories and hashes: `source_system`, `evidence_category`, `artifact_hash`, `proof_status`,
`created_at`, and `freshness_bucket`. Proof signatures are verified generically (see
[trust-evidence-index](../architecture/trust-evidence-index.md)). Raw payloads, file paths, repo
names, and private data are never indexed.

## Refreshing evidence

Run each area's own commands (for example `codetrials adr proof latest`, `codetrials redteam run`)
to produce fresh evidence, then `codetrials trust evidence index` to re-index. Freshness is measured
against a policy (see [trust-evidence-freshness](../security/trust-evidence-freshness.md)).
