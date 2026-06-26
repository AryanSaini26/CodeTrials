# Shadow evaluation

Evaluate alternative agents continuously without giving them production
authority. Shadow runs are **non-production**: they never modify the repo and
never open a PR.

```bash
codetrials shadow run --issue ISSUE-42 --agents claude-code,codex,cursor
codetrials shadow compare latest --baseline claude-code
codetrials shadow report latest
codetrials shadow report latest --signals      # trust-model signals JSON
```

Each candidate gets a deterministic, isolated simulated outcome (seeded so runs
are reproducible). `compare` ranks the candidates and reports which would have
beaten the baseline. `report --signals` emits advisory trust signals that can
feed the trust model — always marked non-production.
