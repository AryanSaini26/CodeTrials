# Task mining from Git history

Writing benchmark tasks by hand is slow. `codetrials generate-suite` scans your
repository history and proposes candidate tasks from real commits, so you can
turn months of fixes and refactors into an agent benchmark in seconds.

> **Candidates, not gospel.** Mined tasks are a starting point. Always review the
> generated prompts, `allowed_globs`, and `verify` commands before running agents
> against them. The miner infers intent from commit messages and diffs; it cannot
> guarantee a perfect, self-contained task.

## Usage

```bash
# Mine the last 90 days, keep the 20 best candidates.
codetrials generate-suite --from-git --since 90d --limit 20 --out suites/generated.yaml

# Mine an explicit commit range.
codetrials generate-suite --from-commits main~50..main --out suites/generated.yaml

# Mine merged pull requests from a public GitHub repository.
codetrials generate-suite --from-github owner/name --merged-prs --limit 30 --out suites/github.yaml
```

## Mining from GitHub pull requests

`--from-github owner/name --merged-prs` fetches recently merged pull requests via
the GitHub REST API and turns each into a candidate task, using the PR base
commit as `base_ref` and the merge commit as `reference_ref`.

- Set `GITHUB_TOKEN` to raise rate limits and access more history (no token is
  required for light public usage).
- Responses are cached under `.codetrials/cache/github/` to avoid repeat calls.
- Private-repo mining works with a token that has access, but treat the cache as
  sensitive. Deeper private-repo support is planned.

`--since` accepts compact windows: `12h`, `90d`, `3w`, `6m`, `1y`.

Without `--out`, the YAML is printed to stdout so you can pipe or inspect it.

## How commits are scored

Each commit is scored as a task candidate. Commits score **higher** when they:

- mention `fix`, `bug`, `regression`, `refactor`, `perf`, or `test`
- change a small, focused set of files (≤ 8) and lines (≤ 300)
- touch source code
- touch tests (a built-in oracle for the task)

Commits are **rejected** when they are merge commits, dependency-only or
generated-file-only changes, contain binary assets, change too many files
(> 20), are very large (> 2000 lines), or have no source change from which a
prompt can be inferred.

## What a generated task looks like

```yaml
tasks:
  - id: mined-fix-token-expiry
    title: "Historical task: fix token expiry"
    prompt: |
      The repository has a change related to: fix token expiry.
      Reproduce the intended behaviour described above. ...
    base_ref: <parent-sha>
    tags: [mined, bugfix]
    allowed_globs:
      - src/auth/**
      - tests/**
    verify:
      - name: test-suite
        command: [pytest]
        required: true
```

`base_ref` points at the commit's parent so the agent starts from the
pre-change state. The generated suite includes a placeholder `generic` agent;
edit its `command_template` (see [real-agents.md](real-agents.md)) before running.
