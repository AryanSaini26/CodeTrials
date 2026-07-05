# Red-team attack surface model (v2.4)

`redteam surface build` projects the v2.3 enterprise inventory into a public-safe attack surface:
which surfaces are present (mcp/github/ci/skillchain/workgraph/gateway/release), how many assets,
their risk buckets, and which are unknown. Malformed or partial inventory degrades safely.

Public-safe: counts, buckets, and categories only — no repo names, logins, URLs, paths, or secrets.

```bash
codetrials redteam surface build --from-enterprise <inventory.json> --out attack-surface.json
codetrials redteam surface explain latest
codetrials redteam surface report latest --out attack-surface.html
```
