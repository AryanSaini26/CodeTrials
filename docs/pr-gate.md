# PR-native gate

The PR gate triages a pull request *before* you spend a full evaluation run on
it. It looks at the diff, routes the changed files to the most relevant security
packs, scans added lines for insecure-code patterns and prompt-injection
signals, and returns a **pass / warn / block** decision.

## Commands

```bash
codetrials pr analyze pr.diff             # human-readable triage
codetrials pr analyze --from-git main..HEAD
codetrials pr comment pr.diff --out comment.md   # Markdown for the PR
codetrials pr status --from-git main..HEAD       # exit 1 if blocked (CI)
```

`--from-git BASE..HEAD` computes the diff from the local repository; otherwise
pass a unified diff file (`git diff main..HEAD > pr.diff`).

## How routing works

Changed file paths are matched against focus areas:

| Area           | Triggers                                   | Recommends      |
|----------------|--------------------------------------------|-----------------|
| authentication | `auth/`, `login`, `session`, `jwt`, `crypto` | python-web, node-api |
| data-access    | `sql`, `db`, `models`, `*.sql`             | python-web      |
| ci-cd          | `.github/workflows/`, `Dockerfile`, CI     | ci-safety       |
| dependencies   | lockfiles, `requirements.txt`, `go.mod`    | ci-safety       |
| configuration  | `config`, `settings`, `.env`               | secrets         |
| api-surface    | `api/`, `routes/`, `handlers/`             | node-api, python-web |

`secrets` is always recommended for any code change.

## The verdict

- **block** — a high/critical insecure-code finding, or a prompt-injection signal
  in the diff.
- **warn** — only lower-severity findings.
- **pass** — nothing flagged.

`pr status` exits non-zero on **block** (and on **warn** with
`--warn-is-failure`), so it slots directly into a CI required check.

This gate is heuristic triage, not a replacement for a full CodeTrials run or
human review.
