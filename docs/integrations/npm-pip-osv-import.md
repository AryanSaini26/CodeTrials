# npm / pip / OSV / Dependabot import

Import dependency findings from common ecosystems:

```bash
codetrials remediate import --from npm-audit npm-audit.json
codetrials remediate import --from pip-audit pip-audit.json
codetrials remediate import --from osv osv.json
codetrials remediate import --from dependabot dependabot.json
```

Each importer extracts the package, affected/fixed versions, and CVE (when present) into a
normalized dependency `Finding`. Public package names and version ranges are allowed in
public artifacts; everything else is hashed.
