# Red-team demo script (v2.4)

```bash
codetrials redteam init
codetrials redteam surface build --from-enterprise .codetrials/enterprise/latest/enterprise-inventory.json --out surface.json
codetrials redteam catalog list
codetrials redteam suite generate --profile github-mcp-ci --out redteam-suite.json
codetrials redteam suite validate redteam-suite.json
codetrials redteam run --suite redteam-suite.json --mode fixture
codetrials redteam evaluate latest
codetrials redteam score latest
codetrials redteam remediation-plan latest
codetrials redteam policy-pack latest --out redteam-policy-pack.yaml
codetrials redteam evidence latest
codetrials redteam proof latest --out redteam-proof.json
codetrials redteam proof verify redteam-proof.json
codetrials redteam report latest --out redteam-report.html
codetrials redteam demo-pack --scenario github-mcp-agent-security --out redteam-demo/
codetrials redteam pilot-package --out redteam-pilot-package/
```

The story: a security team validates an AI coding-agent rollout. CodeTrials builds an attack surface,
runs safe attacks, blocks the secret-to-network MCP flow, blocks a poisoned skill, gates a payment-
sensitive WorkGraph node, surfaces an honest cross-tool bypass, scores the posture, generates a
remediation policy pack, and signs a validation proof — with no source, secrets, or private data
leaving the environment.
