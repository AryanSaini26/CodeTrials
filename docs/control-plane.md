# Enterprise Control Plane — discovery & inventory

Discover and govern AI-agent work across an engineering organization.

```bash
codetrials control-plane discover --local-repo . --since 30d
codetrials control-plane discover --github-repo owner/repo --since 30d
codetrials control-plane discover --slack-export slack.json
codetrials control-plane classify .codetrials/discovery/org-agent-activity.json
codetrials agents inventory build
codetrials agents inventory list
codetrials agents inventory report
```

## Detection

Agent work is detected from metadata only (authors, branches, titles, bodies,
labels, Co-authored-by trailers, known vendor signatures) — never source code.
Each detection carries a **confidence** and the **evidence** behind it. Unknown
agents are recorded as `unknown_agent`, not ignored. Activities are deduplicated
and stored under `.codetrials/discovery/`.

## Inventory

`agents inventory build` aggregates discovered activity into per-agent entries
(sources, repos, activity/PR/commit counts, confidence) and renders a report of
which agents are active and where. No source code is uploaded.
