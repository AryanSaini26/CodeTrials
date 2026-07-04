# Skillchain demo script

## 3-minute

1. `codetrials skillchain init`
2. `codetrials skillchain package create --from-playbook <playbook.yaml> --name billing-limits --out billing-limits.ctskill`
3. `codetrials skillchain conformance check billing-limits.ctskill` and `skillchain scan check billing-limits.ctskill`
4. `codetrials skillchain sign billing-limits.ctskill --out signature.json` then `skillchain verify billing-limits.ctskill --signature signature.json`
5. `codetrials skillchain registry publish billing-limits.ctskill --registry .codetrials/skillchain/registry --confirm`
6. `codetrials skillchain install billing-limits --registry .codetrials/skillchain/registry --repo fixtures/skillchain/repos/demo-service --dry-run`

Talking point: a verified playbook packaged, scanned, signed, published, and safely installable —
with no auto-install and no auto-run.

## 10-minute

Walk the full flow: package -> conformance -> permissions -> Skill-BOM -> scan -> tools ->
compatibility -> sandbox -> provenance/sign -> registry publish -> install plan -> install (dry-run
then confirm) -> install proof -> advisory -> revoke. Then open `/app/skillchain/*` and run
`codetrials v2.1 readiness`.

All data is synthetic and local. Trust is scoped to a repo and a policy; a package is never declared
globally safe.
