# Enterprise gateway demo script (v2.3)

```bash
codetrials enterprise init
codetrials enterprise doctor

codetrials enterprise deploy bundle --target docker-compose --out deploy/docker-compose/
codetrials enterprise deploy bundle --target helm --out deploy/helm/codetrials/

codetrials integrations github-app manifest --out gh-app.json
codetrials integrations github ingest-fixture --from fixtures/enterprise/github/org-events.json --out gh.json
codetrials integrations mcp discover --from-fixture fixtures/enterprise/mcp/servers.json --out mcp.json
codetrials integrations ci github-actions ingest-fixture --from fixtures/enterprise/ci/github-actions-runs.json --out ci.json
codetrials integrations secrets fixture init --out secrets.json

codetrials enterprise inventory build --out inventory.json
codetrials enterprise policy init --profile github-mcp-ci --out policy.yaml
codetrials enterprise evaluate-events --github-events gh.json --mcp-inventory mcp.json --ci-events ci.json --policy policy.yaml --out eval.json

codetrials enterprise audit-log build --out audit.jsonl
codetrials enterprise audit-log verify audit.jsonl
codetrials enterprise proof latest --out proof.json
codetrials enterprise proof verify proof.json
codetrials enterprise report --out enterprise-gateway-report.html
codetrials enterprise pilot-package --out enterprise-pilot-package/
```

The story: a security team installs CodeTrials locally, wires GitHub + MCP + CI + secrets from
fixtures, detects an agent trying to send secret-like data into a network MCP tool, blocks it,
logs signed audit evidence, and produces a buyer report and pilot package — without exposing
any source, logs, prompts, or secrets.
