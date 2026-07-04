# Skillchain advisories and revocation

## Advisories

`advisory create --package <name> --reason <reason>` records an advisory:

```json
{
  "advisory_id": "ctadv_...",
  "package_name": "billing-limits",
  "version_range": ">=1.0.0 <1.0.2",
  "severity": "low|medium|high|critical",
  "reason_codes": ["SKILLCHAIN_..."],
  "recommended_action": "update|remove|restrict|approval_required|block",
  "status": "package_advisory_active",
  "evidence_hashes": []
}
```

An active advisory makes install/update **require approval**
(`SKILLCHAIN_ADVISORY_ACTIVE`).

## Revocation

`revoke <package>@<version> --reason <reason> --confirm` records a revocation
(`package_revoked`). A revoked version **blocks** install and update
(`SKILLCHAIN_REVOKED_VERSION`). Revocation is confirm-gated.

## Intelligence feedback

Aggregate advisory/revocation buckets feed the Intelligence Network so future installs of similar
packages can be blocked or gated by policy packs — never raw package content.
