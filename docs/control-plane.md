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

## PR classification & risk map

```bash
codetrials pr classify https://github.com/org/repo/pull/123 --branch claude/fix
codetrials pr classify --repo owner/repo --since 30d
codetrials control-plane risk-map --since 30d --format markdown
```

`pr classify` labels a PR **human / agent / hybrid / unknown** with confidence and
evidence (hybrid = both agent- and human-authored commits). `control-plane
risk-map` aggregates discovered agent activity, repo-graph criticality, and local
findings into top risky agents, file categories, and repos — rendered as
markdown/JSON/CSV and on the `/control-plane/risk-map` dashboard page.

## GitHub enforcement & owner routing

```bash
codetrials enforcement install github --repo owner/repo --policy policy.yaml --dry-run
codetrials enforcement install github --repo owner/repo --policy policy.yaml --confirm
codetrials enforcement doctor github --repo owner/repo
codetrials enforcement uninstall github --repo owner/repo --confirm
codetrials owners parse
codetrials owners explain src/auth/session.py
codetrials approvals route latest
codetrials pr gate --url https://github.com/org/repo/pull/123 --branch claude/fix
```

The installer is **dry-run by default** and only writes the Actions workflow on
`--confirm` (never destructive without it). The doctor reports workflow,
CODEOWNERS, token, and branch-protection readiness. CODEOWNERS parsing uses
GitHub's last-match-wins semantics; `approvals route` maps a session's changed
files to owners with a fallback. `pr gate` applies **strict** policy to
agent/hybrid PRs and normal sensitivity to human PRs.
