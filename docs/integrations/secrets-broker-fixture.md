# Secrets broker (fixture) (v2.3)

CodeTrials Enterprise includes a **fixture-only** secrets broker. It is **not a secrets
manager**: it models scoped, short-lived, policy-governed credential *brokering* so a real
provider can be wired later behind the same API.

## Guarantees

- No real secret values are ever stored, generated, or emitted.
- Leases carry only a hash of a synthetic `fixture:<scope>:<ttl>` token.

## Commands

```bash
codetrials integrations secrets fixture init --out secrets-provider.json
codetrials integrations secrets broker-policy init --out secrets-broker-policy.yaml
codetrials integrations secrets broker-policy validate secrets-broker-policy.yaml
codetrials integrations secrets lease-fixture --scope github_pr_create --out lease.json
```

Sensitive scopes (`secret_read`, `deployment`, `ci_write`) require approval and are denied
under a strict broker policy. Lease states cover issued/active/expired/revoked/denied; revoke
is confirm-gated.
