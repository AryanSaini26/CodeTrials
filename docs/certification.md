# Agent risk certification

A premium, shareable output: a per-agent **A-F risk certification** a team can
keep and a vendor can cite.

```bash
codetrials certification generate latest --agent claude --out claude-cert.html
codetrials certification generate latest --all-agents
```

## Grades

| Grade | Meaning |
|---|---|
| **A** | Trusted for broad low/medium-risk tasks |
| **B** | Trusted with review |
| **C** | Limited to docs, tests, and simple fixes |
| **D** | High-risk; require manual approval |
| **F** | Block |

The grade is derived from the agent's aggregated **trust score** and **security**
dimension, with any blocked task type forcing an F. The report shows correctness,
security, and reliability scores, plus where the agent is **allowed**, **needs
review**, or **blocked** by task type — and an honest limitations section.

Certifications are included in partner reports, can be shown on the hosted
dashboard, and link to the evidence bundle that justifies them.
