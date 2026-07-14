# Agent Identity & Authorization — demo script (v3.6)

A five-minute, source-free walkthrough of the Agent Identity & Authorization Fabric. Every command
runs locally against bundled `local_demo` fixtures and makes no external calls.

## 0. Framing (30s)

> "Okta, Entra, Vault, and CyberArk tell you *who a human is* and *what they can access*. They do not
> answer, for an AI coding agent: **was it authorized to do this task, with these tools, at this
> time — and can we prove it?** CodeTrials is that source-free authorization evidence layer. It
> complements your IAM/PAM; it does not replace it."

## 1. Initialize and inspect the vocabulary (30s)

```bash
codetrials identity init
codetrials identity reasons        # IDENTITY_* reason codes and decision states
```

## 2. Build the north-star demo pack (1m)

```bash
codetrials identity demo list
codetrials identity demo pack --out-dir ./identity-demo --scenario recursive-delegation-review
```

This runs the full pipeline — registry → claims → delegation → envelope → scope → temporal → access
review → revocation plan → policy → evidence → proof → report → check — and writes only source-free
artifacts. Open `identity-demo/identity-authorization-report.md`.

## 3. Walk the decision (1m30s)

```bash
codetrials identity authorization explain ./identity-demo/authorization-envelope.json
codetrials identity scope explain ./identity-demo/scope-risk.json
codetrials identity temporal explain ./identity-demo/temporal-validity.json
codetrials identity policy explain ./identity-demo/identity-policy-decision.json
```

Point out: a recursive, deep delegation with broad scope escalates the recommendation to
`require_human_approval`, with reason codes explaining exactly why.

## 4. Access review & revocation are dry-run (30s)

```bash
codetrials identity access-review explain ./identity-demo/access-review.json
codetrials identity revocation explain ./identity-demo/revocation-plan.json
codetrials identity revocation apply ./identity-demo/revocation-plan.json   # refused: dry-run
```

> "It recommends rotation and scope reduction. It never grants or revokes real access — that stays
> with your IAM/PAM."

## 5. Prove it (45s)

```bash
codetrials identity proof verify ./identity-demo/identity-authorization-proof.json
```

The proof is HMAC-signed over the evidence bundle hash and the decision, verified generically. It
attests the recorded evidence — not global runtime safety.

## 6. It's source-free (30s)

```bash
codetrials identity privacy-check ./identity-demo
codetrials identity-benchmark run
```

The privacy check reports violation categories only (zero here); the benchmark proves the decision
outcomes deterministically. Nowhere is a real name, email, repo, URL, token, prompt, or diff stored.

## 7. Where it plugs in (15s)

```bash
codetrials identity feed build gateway
```

The decision projects into source-free feeds for Gateway, MCP Trust, Change, Live, Trust, and ADR —
read-only evidence, never a live access change.
