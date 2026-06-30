# AI Release Assurance Control Plane

The AI Release Assurance Control Plane decides whether an AI-generated software change is safe
to release, monitors it after release, and proves or rolls back the outcome. It is the layer
between *pre-merge verification* (PR Firewall, ACV, Context Firewall, Kernel, Remediation,
AppSec Twin) and *production*.

## Thesis

CodeTrials already verifies, remediates, and validates AI changes before merge. Release
Assurance moves to release-time:

```
AI-generated PR -> verified evidence -> release risk decision -> deployment gate
  -> runtime monitoring -> rollback -> audit proof -> intelligence feedback
```

It is **not** a deployment platform, scanner, or observability product. It is local-first,
fixture-driven, GitHub-native, and evidence-based. It never auto-deploys and never auto-rolls
back production unless explicitly configured and confirmed.

## Pipeline

```
AI PR
  -> Evidence Collector    (ACV, AI-SBOM, policy/context/kernel/remediation/validation proofs,
                            PR firewall, tests, CODEOWNERS, agent passport, twin manifest)
  -> Release Candidate     (public-safe header: source, change type, agent, evidence hash)
  -> Service & Owner Map    (route/service categories + owner categories)
  -> Blast Radius           (buckets + sensitive-domain flags)
  -> Risk Profile           (low/medium/high/critical + factors + required controls)
  -> Release Policy          (required evidence, sensitive-domain strategy, monitoring, rollback)
  -> Release Plan            (standard/canary/blue_green/staged/manual/hold/block)
  -> Monitor Pack            (monitor categories, SLO + security assertions, rollback triggers)
  -> Release Gate            (allowed / allowed_with_monitoring / requires_approval / hold / blocked)
  -> Release Attestation     (HMAC-signed, binds every artifact)
  -> Evidence Bundle         (verifiable zip)
  -> Post-release Telemetry  (privacy-safe signals)
  -> Outcome                 (healthy / degraded / unsafe / unknown)
  -> Rollback Plan           (plan only; never auto-executed)
  -> Intelligence feedback   (aggregate-only buckets)
```

## Components

All under `src/codetrials/release_assurance/`: `collect`, `model`, `service_map`,
`blast_radius`, `risk_profile`, `policy`, `plan`, `simulate`, `gate`, `monitor_pack`,
`telemetry`, `outcome`, `rollback`, `attestation`, `evidence`, `pr`, `providers`,
`observability`, `failure`, `intelligence_link`, `compliance`, `metrics`, `benchmark`,
`demo_repo`, `demo_pack`, `api`. Surfaces: a `release-assurance` CLI group, `/app/release-assurance/*`
dashboard, `/api/release-assurance/v1/*` API, and Python/TypeScript SDKs.

## Reuse

Release Assurance reuses existing CodeTrials infrastructure — proof signing patterns, evidence
verification, CODEOWNERS parsing, risk maps, telemetry redaction, and the Intelligence Network
— rather than rebuilding them. See
[v1.6-ai-release-assurance-integration-map.md](../engineering/v1.6-ai-release-assurance-integration-map.md).

## Trust boundary

All telemetry is fixture/synthetic by default; provider adapters operate in fixture mode
without credentials and never mutate real systems. See
[release-assurance-threat-model.md](../security/release-assurance-threat-model.md) and
[release-redaction-boundaries.md](../security/release-redaction-boundaries.md).
