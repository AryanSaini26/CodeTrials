# Public benchmark & static site

Turn a benchmark campaign into a public proof asset — "The 2026 AI Coding Agent
Trust Report" — and publish it as a static site.

```bash
codetrials public-benchmark create 2026-ai-agent-trust --agents claude,codex,copilot,cursor
# run your suites, then link results:
codetrials public-benchmark run 2026-ai-agent-trust --link latest
codetrials public-benchmark report 2026-ai-agent-trust
codetrials public-benchmark publish 2026-ai-agent-trust --out site/
```

`publish` writes a self-contained static site:

```
site/
  index.html    # leaderboard + methodology + limitations
  data.json     # machine-readable results (no private code)
  report.md     # Markdown report
```

## What it includes

A cross-suite leaderboard (attempts, pass rate, averaged trust), an honest
**limitations** section, and a "run this benchmark on your repo" call to action.
The JSON excludes any private source code. This is the same campaign engine as
[`benchmark campaign`](benchmark-campaign.md), with an added static-site output
for publishing.
