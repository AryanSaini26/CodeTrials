# Gateway demo script

## 3-minute

1. `codetrials gateway init`
2. `codetrials gateway agents register claude-code`
3. `codetrials gateway tools register --from-fixture fixtures/gateway/tools/github-mcp.json`
4. `codetrials gateway context create --from-workgraph .codetrials/workgraph/latest/workgraph.json --node node_backend_api`
5. `codetrials gateway call evaluate --from-fixture fixtures/gateway/calls/safe-github-pr-create.json` (allowed)
6. `codetrials gateway call evaluate --from-fixture fixtures/gateway/calls/secret-to-network.json` (data-flow blocked)
7. `codetrials gateway proof latest` then `codetrials gateway proof verify .codetrials/gateway/latest/gateway-proof.json`

Talking point: a secret-to-network exfiltration attempt blocked, proven, and signed — with no real
credentials and no real network.

## 10-minute

Walk the full flow: agent identity → tool registration → attestation → permissions → policy →
context → credential plan/lease → safe call (allow) → risky call (data-flow block) → quarantine the
tool → kill the session → evidence → proof → report. Then open `/app/gateway/*` and run
`codetrials v2.2 readiness`.

All data is synthetic and local. Nothing is auto-granted or auto-run; quarantine and kill are
confirm-gated.
