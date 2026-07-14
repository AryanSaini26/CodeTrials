# Agentic Exposure — demo script (v3.7)

A five-minute, source-free walkthrough of Agentic Exposure Management. Every command runs locally
against bundled `local_demo` fixtures and makes no external calls.

## 0. Framing (30s)

> "Wiz and Orca show you cloud attack paths. Okta and CyberArk manage human and machine identities.
> Neither answers, for an AI coding agent: **what can it reach, what could it break, which controls
> stop it, and can we prove it?** CodeTrials is that source-free exposure evidence layer. It never
> scans your cloud, your identity provider, or your network — it reasons over the agentic evidence
> you already have."

## 1. Build the exposure graph (1m)

```bash
codetrials exposure init
codetrials exposure graph build --from .codetrials --out exposure-graph.json
codetrials exposure graph explain exposure-graph.json
```

The graph composes Identity, MCP Trust, Change, Gateway, ADR, and Trust evidence into one
source-free graph: `Agent → Delegation → Credential → MCP Tool → GitHub/CI → Change → Control →
Proof`.

## 2. Enumerate paths and simulate blast radius (1m30s)

```bash
codetrials exposure paths enumerate --out exposure-paths.json
codetrials exposure blast-radius simulate --scenario compromised-agent --out blast-radius-simulation.json
codetrials exposure blast-radius explain blast-radius-simulation.json
```

> "If this agent were compromised, here's what it could reach — and it's safe: no live system is
> touched and no exploit is generated."

## 3. Find the controls that stop it (45s)

```bash
codetrials exposure chokepoints find --out control-chokepoints.json
codetrials exposure chokepoints explain control-chokepoints.json
```

> "One control — require MCP auth — cuts the most risky paths. It's a recommendation; CodeTrials
> never applies it."

## 4. Simulate a policy before applying it (45s)

```bash
codetrials exposure policy-simulator run --policy fixtures/exposure/policies/reduce-mcp-network-scope.yaml --out counterfactual-policy-result.json
codetrials exposure policy-simulator explain counterfactual-policy-result.json
```

> "The policy takes blast radius from high to medium — counterfactually. No live policy is applied."

## 5. Score, plan, and prove (1m)

```bash
codetrials exposure scorecard build --out exposure-scorecard.json
codetrials exposure remediation plan --out exposure-remediation-plan.json
codetrials exposure evidence build --out exposure-evidence-bundle.json
codetrials exposure proof latest --out agentic-exposure-proof.json
codetrials exposure proof verify agentic-exposure-proof.json
```

> "The remediation plan is dry-run and confirm-gated — it never changes real systems. The signed
> proof attests the recorded evidence, not global runtime safety."

## 6. It's source-free (30s)

```bash
codetrials exposure demo-pack --out exposure-demo/
codetrials exposure privacy-check exposure-demo/
codetrials exposure-benchmark run all
```

The privacy check reports violation categories only (zero here); the benchmark proves the outcomes
deterministically. Nowhere is a real name, repo, URL, cloud account, IAM principal, token, prompt,
or diff stored.
