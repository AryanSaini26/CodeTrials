# Enterprise change-risk scoring

Predict whether an agent change should be allowed, reviewed, or blocked.

```bash
codetrials risk score latest
codetrials risk explain RUN_ID
```

The 0-100 score combines eleven weighted dimensions: code criticality (from the
[repo graph](repo-graph.md)), test coverage, agent trust, diff size, dependency
risk, secret risk, CI risk, security domain, historical failure rate, blast
radius, and intent alignment. Bands: `allow` (<40), `review` (40-69), `block`
(>=70). `explain` lists the top drivers so the score is defensible.
