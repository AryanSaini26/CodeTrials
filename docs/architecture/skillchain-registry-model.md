# Skillchain registry model

The registry is a **local, offline, private** directory — no network, no hosted marketplace.

```
registry/
  index.json      # { schema_version, entries: [ {name, version, package_id, package_type,
                  #   content_hash, signature_status, published_at} ] }
  packages/       # <name>-<version>.ctskill (signature + provenance embedded at publish)
  signatures/     # <name>-<version>.json
  sboms/          # <name>-<version>.json
  provenance/     # <name>-<version>.json
  advisories/     # advisory records
  revocations/    # revocation records
```

## Publish

`publish_package` is **confirm-gated**. It signs the package (embedding provenance + signature into
the stored `.ctskill`), generates a Skill-BOM, and appends an index entry. A duplicate `name@version`
is blocked unless an override is confirmed.

## Install-by-name

`install <name> --registry <dir>` resolves the latest (or a specific) version from the registry.
Because publish embeds signature + provenance, a registry-resolved package satisfies the default
policy (which requires both). Install is **dry-run by default** and confirm-gated for any file write;
it writes package content under the target repo's `.codetrials/skills/<name>/` and records an install
manifest. Revoked or advisory-active versions block or require approval.

## Lifecycle

Versions, updates, advisories, and revocations are tracked locally. A revoked version blocks install
and update; an active advisory requires approval. See
`docs/security/skillchain-advisories-and-revocation.md`.
