# Skillchain package format (`.ctskill`)

A `.ctskill` package is a zip archive:

```
manifest.json        # PackageManifest (public-safe metadata)
content/<name>       # payload files: playbook.yaml OR SKILL.md, plus scripts/assets
provenance.json      # optional: hashes of source/manifest/sbom/conformance/scan/sandbox
signature.json       # optional: HMAC signature over manifest + content + provenance
```

## Manifest

```json
{
  "package_id": "ctpkg_...",
  "schema_version": "1.0",
  "name": "billing-limits",
  "version": "1.0.0",
  "package_type": "workgraph_playbook",
  "source_kind": "workgraph_playbook | skill_md | skillset | mcp_bundle | policy_pack | unknown",
  "source_hash": "...",
  "description_hash": "...",
  "capability_categories": [],
  "permission_categories": [],
  "required_guardrails": [],
  "supported_agents": [],
  "supported_task_categories": [],
  "provenance": {},
  "created_at": "..."
}
```

The manifest carries **categories, buckets, and hashes only** — never source, prompts, paths, names,
or secrets. Raw content lives under `content/` inside the package and is referenced publicly only by
`source_hash` / `description_hash` / Skill-BOM component hashes.

Package names are lowercase kebab-case; versions are semantic (`x.y.z`); package types and permission
categories are validated against the canonical vocabularies in `codetrials.skillchain.reasons`.

## Skillset (`.ctskillset`)

A `.ctskillset` bundles multiple `.ctskill` packages plus shared assets (`shared-assets/`) under a
`skillset.json` manifest. Duplicate skill names and same-name/same-version content conflicts are
rejected.
