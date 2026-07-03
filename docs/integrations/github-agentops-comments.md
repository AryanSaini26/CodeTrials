# GitHub AgentOps Comments and Checks

AgentOps renders GitHub-native artifacts from its decision. All are public-safe: categories,
decisions, reason codes, and verification instructions only — no source, diffs, prompts, or paths.

## PR comment

Marker: `<!-- codetrials-agentops-comment:v1 -->`.

````markdown
<!-- codetrials-agentops-comment:v1 -->

## CodeTrials AgentOps Decision

**Decision:** PAUSE AGENT RUN

**Recommended action:** Switch to fallback agent or require human review
**Observed agent:** Claude Code
**Recommended fallback:** Codex
**Confidence:** Medium

**Why**
- Current run touched CI outside the task plan.
- Current run added a test skip.

**Verification**
```bash
codetrials agentops proof verify agentops-proof.json
```
````

## Check run

`render_check` produces a check-run payload with `conclusion` mapped from the monitor decision:
`monitor_continue` → success, `monitor_warn` → neutral, pause/switch/human/rollback →
action_required, `monitor_block` → failure.

## Issue comment

Marker: `<!-- codetrials-agentops-issue-comment:v1 -->`. Summarizes the routing decision, preferred
and fallback agents, and guardrails, and states that routing is local and not a global ranking.

## CLI

```bash
codetrials agentops pr-comment latest --out agentops-pr-comment.md
codetrials agentops pr-check latest --out agentops-pr-check.json
codetrials agentops issue-comment latest --out agentops-issue-comment.md
```
