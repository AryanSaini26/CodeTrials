# Skill-BOM format

A Skill-BOM (bill of materials) binds a package's components by hash so tampering is detectable.

```json
{
  "bom_id": "ctbom_...",
  "package_id": "ctpkg_...",
  "schema_version": "1.0",
  "manifest_hash": "sha256(manifest)",
  "component_hashes": { "content/playbook.yaml": "sha256(...)", "content/assets/x": "sha256(...)" },
  "provenance_hash": "sha256(provenance) | ''"
}
```

`generate_sbom` hashes the manifest and every `content/` file. `verify_sbom` recomputes the hashes
from a package and reports `mismatches` (tampered) and `missing` (absent) components; a package with
any mismatch or missing component fails verification. The Skill-BOM contains **names and hashes
only** — no raw content, so it is always public-safe.
