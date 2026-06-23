# Data handling

What CodeTrials stores, where, and how it is protected.

## What is stored

Under `.codetrials/` in your repository:

- `codetrials.db` — SQLite run history (suite runs, agent runs, verification
  results, diff summaries, changed files, risk findings).
- `runs/<suite-run-id>/.../` — per-attempt artifacts: `task.json`, `prompt.txt`,
  command stdout/stderr logs, `diff.patch`, `findings.json`, `score.json`,
  `trace.jsonl`, and HTML/JSON reports.
- `worktrees/` — transient evaluation worktrees (removed by default).
- `cache/github/` — cached GitHub API responses when mining PRs.

## What leaves your machine

- **Nothing by default.** No telemetry, no account, no upload.
- The only optional outbound network call is `generate-suite --from-github`,
  which calls the public GitHub REST API for the repository you name.

## Redaction

- Prompts, diffs, command output, and trace fields are scanned for secrets
  (provider keys, private keys, generic assignments) and redacted **in memory**
  before any file, database row, or report is written.
- Values from `pass_env` are redacted from captured command output.
- Runs with detected secrets are blocking and their worktrees are always removed.

## Hidden test output

- Hidden verification output is suppressed by default and only stored/shown when
  `reporting.reveal_hidden_output: true`.

## Export minimization

- `codetrials export --static-site` copies only known text evidence beneath the
  suite root, excludes prompts/task files/SQLite/worktrees, and rejects
  symlinked or escaped sources.

## Retention and deletion

- History and artifacts persist until you remove them.
- `codetrials clean --worktrees` removes managed worktrees but never run
  artifacts. Delete `.codetrials/` to remove all local state.
