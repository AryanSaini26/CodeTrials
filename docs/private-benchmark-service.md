# Private benchmark service

CodeTrials can be delivered as a **private AI-agent reliability report**: we run
it against a team's repo and tell them which agents are safe to trust.

```bash
codetrials partner init acme
codetrials partner collect-repo-info acme        # intake checklist
codetrials generate-suite --from-github acme/app --quality gold --limit 30 --out suites/acme.yaml
codetrials run suites/acme.yaml --agents codex,claude,copilot,cursor --attempts 3
codetrials partner report latest --name "Acme" --out acme-report.html
codetrials partner anonymize latest --out acme-anonymized.json
```

## The report answers

- Which agent is safest overall, and best for bug fixes?
- Which agent weakens tests, touches risky files, or fails hidden checks?
- Which agent is cheapest per *trusted* patch?
- Where should each agent be **allowed**, **reviewed**, or **blocked**
  (auth/infra/security)?

The HTML report has 12 sections — executive summary through a 30-day rollout
plan — and is polished enough to deliver to a paying customer.

## Privacy

`partner anonymize` produces a shareable summary with repo names, paths,
usernames, commits, logs, and secrets stripped — agent names and metrics are
kept. Nothing about the customer's private code is exposed.

## Pricing hypothesis

$500–$2,000 one-time; free for the first few design partners. See
[pricing](pricing.md) and the [delivery runbook](design-partner-runbook.md).
