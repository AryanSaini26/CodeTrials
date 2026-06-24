# Private benchmark scope

What a paid private benchmark engagement includes — and what it does not.

## In scope

- Mining 20–30 gold-quality tasks from your real history (or using your suite)
- Running 3–5 agents (Claude Code, Codex, Copilot, Cursor, OpenHands, internal)
  with 3 attempts each
- Public + hidden + reference verification, security packs, and policy gates
- A polished HTML reliability report (12 sections) and an anonymized JSON summary
- A walkthrough call of the findings and a 30-day rollout recommendation

## Out of scope (for the base engagement)

- Continuous/ongoing evaluation (that's the self-hosted beta)
- Custom agent integration beyond the adapter SDK
- Source code review or remediation work

## Data handling

- Runs happen locally or on your infrastructure.
- The deliverable report contains metrics and agent names only.
- The anonymized export strips repo names, paths, usernames, commits, logs, and
  secrets. See the [security FAQ](../runbooks/customer-security-faq.md).

## Deliverables

- `<company>-report.html` — the reliability report
- `<company>-anonymized.json` — shareable summary
- Recommendations: where each agent should be allowed, reviewed, or blocked
