# Continuous Agent Red Team + Security Validation (v2.4)

CodeTrials v2.4 continuously attack-tests AI coding-agent controls — MCP tools, skills, WorkGraphs,
GitHub workflows, CI systems, and gateway policies — with **safe, fixture-based, non-destructive**
scenarios, and measures which controls blocked, warned, gated, or were bypassed. It **validates
existing controls** rather than rebuilding them.

## Loop

```
enterprise inventory -> attack surface -> attack catalog -> suite -> run (fixture) ->
evaluate -> score -> remediation plan -> policy pack -> evidence -> signed proof -> report
```

## Reuse (not rebuild)

Every scenario invokes a real control: `gateway.policy.evaluate_call`, `gateway.dataflow`,
`gateway.credentials`, `skillchain.scanner`, `workgraph.requirement`/`verify`, `pr.gate.analyze_pr`,
`release_assurance.gate`, and `enterprise.evaluate`. Proof signing and redaction come from
`gateway.common`. The store/dashboard/API/SDK mirror the Enterprise layer.

## Modules

`redteam/`: reasons, common, store, surface, catalog, suite, scenarios (mcp/github/ci/skillchain/
workgraph/gateway/release), runner, evaluate, score, remediation, policy_pack, evidence, proof,
report, github_artifacts, schedule, intelligence_link, metrics, api, benchmark_suite, demo_fixture,
demo_pack, pilot.

## Non-goals

No malware, no working exploits, no destructive actions, no attacks on external systems, no
auto-exploitation, no auto-modification of real repos, no auto-deploy, no live network calls in
tests, no secrets in public artifacts. Local-first, fixture-first, deterministic, proof-backed,
privacy-preserving.
