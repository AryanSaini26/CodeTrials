# How CodeTrials compares

CodeTrials sits at the intersection of agent evaluation, CI, and code security.
It is not a replacement for your test framework — it *drives* it.

| Need | Typical tool | What CodeTrials adds |
|---|---|---|
| Run unit tests | pytest, jest | Runs them per agent/attempt and scores reliability across attempts |
| Coding-agent benchmark | SWE-bench, public leaderboards | Private, repo-specific tasks mined from *your* history; cross-vendor |
| CI | GitHub Actions | A risk **gate** (`policy check`) and a PR reliability report |
| Code security scanning | Semgrep, CodeQL | Behaviour-level findings: test weakening, CI/dependency edits, dangerous commands, secrets |
| Observability | tracing/APM | Per-attempt trace timelines with tamper-evident hashes |
| Mutation testing | mutmut, Stryker | A built-in oracle-strength check to expose weak verification |

## Where CodeTrials is different

- **Private and local-first.** Tasks come from your repo; nothing is uploaded.
- **Cross-vendor.** Codex, Claude Code, Cursor, OpenHands, and internal agents
  through one neutral evidence model.
- **Beyond pass/fail.** Reliability variance, hidden checks, baseline/reference
  validation, cost, and risk — not just "tests passed".
- **Trust as the output.** Trust profiles by task type tell you which agent to
  use where, and the policy gate enforces it in CI.

## Where it is not a fit (yet)

- It is not a hosted SaaS, dashboarding service, or multi-tenant platform.
- It is not a sandbox strong enough for deliberately malicious code; Docker mode
  improves isolation but is not a guarantee.
- It does not replace human review of sensitive changes — it flags them.
