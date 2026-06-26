# Repo risk knowledge graph

A local graph of files, tests, dependencies, owners, and findings that powers
risk queries and graph-aware risk scoring.

```bash
codetrials graph build
codetrials graph query "show auth files without hidden tests"
codetrials graph query "files with findings"
codetrials graph risk latest
```

Nodes: file, test, dependency, owner, finding. Edges: tested_by, owned_by,
depends_on, introduced_finding. File **criticality** (0-1) combines sensitivity
(auth/payments/ci/infra), missing tests, and finding count, and feeds the
enterprise change-risk score.
