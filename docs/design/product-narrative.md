# CodeTrials v3.2 — Product Narrative

## One-line

Security and trust evidence for AI coding agents.

## Buyer message

CodeTrials helps security and platform teams safely roll out AI coding agents by capturing
source-free telemetry, detecting risky behavior, validating controls, and generating signed trust
evidence across GitHub, MCP, CI, and agent workflows — without storing source code, prompts, raw
logs, diffs, repo names, URLs, or secrets.

## The narrative arc

```text
connect -> observe -> detect -> investigate -> trust -> prove
```

1. **Connect** — GitHub, MCP, CI, and local agent sessions.
2. **Observe & detect** — source-free telemetry feeds Gateway, ADR, Red Team, and Trust Center.
3. **Prove** — incidents, trust evidence, reports, remediation summaries, and signed proofs.

## The Evidence Graph (signature visual)

```text
Agent -> Tool -> Permission -> Decision -> Incident -> Trust Gap -> Proof
```

Concrete demo path (one risky session):

```text
Claude Code
  -> Session hash
  -> MCP network tool
  -> Permission: network_access
  -> Data label: unknown_sensitive
  -> Decision: approval_required
  -> ADR incident: suspicious_tool_chain
  -> Trust gap: MCP auth evidence missing
  -> Proof: valid
```

## Who it is for

- Security engineers rolling out AI coding agents who need visibility and evidence.
- Platform teams integrating agents with GitHub/MCP/CI who need guardrails.
- Security reviewers and buyers who need signed, source-free proof of what agents did.

## Landing page 60-second story

Hero → problem (agents are unobserved, MCP/tool risk, no evidence for reviews) → 3-step how-it-works
→ interactive threat demo preview → Evidence Graph preview → console preview → sample reports →
privacy & proof model → who it's for → local demo / assessment CTA → FAQ.

## Honesty guardrails

No fake customers, logos, testimonials, revenue, production, or compliance claims. Everything shown
is `local_demo` / `sample` and clearly labeled. The product tells the truth about what it does and
does not verify.
