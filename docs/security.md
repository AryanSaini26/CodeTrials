# Security model

Git worktrees isolate changes from the source checkout; they are not process sandboxes. Setup,
agent, and verification commands run as the current operating-system user. Use trusted commands,
least-privileged credentials, and throwaway machines or containers for untrusted agents or repos.

The command runner does not invoke an implicit shell. String commands are parsed with `shlex`, and
argument arrays are preferred. The child environment contains a small safe baseline plus explicit
`pass_env` variables. Forwarded values are redacted from captured output.

CodeTrials scans prompts, diffs, stdout, stderr, trace fields, and nested trace data for common
provider keys, private keys, and generic secret assignments. Detection happens in memory. Matched
values are replaced before any patch, event, result, log, report, database row, or dashboard
response is written. Findings contain only pattern type/source and redacted context. Markdown and
static exports scan their completed content again as defense in depth. Runs with detected secrets
are blocking and their worktrees are removed even when retention was requested.

Additional policy findings cover forbidden paths, scope expansion, dependency manifests, deleted
tests, CI workflow edits, and large changes. Suites decide which categories block delivery.

## Security-focused agent findings

Beyond scope policy, CodeTrials flags ways an agent can "pass" while degrading the codebase:

- **`test_weakening`** — tests skipped or marked `xfail`/`skip` (Python and JS/TS), or assertions
  removed/weakened. Blocking by default.
- **`test_deletion`** — deleted test files. Blocking by default.
- **`ci_workflow_change`** — edits under `.github/workflows/**` that could disable checks.
- **`dependency_change`** — edits to dependency manifests and lockfiles.
- **`auth_code_change` / `payment_code_change`** — changes to authentication or payment code paths.
- **`infra_change`** — changes to Dockerfiles, Terraform, Kubernetes/Helm/Ansible, and deploy dirs.
- **`dangerous_command`** — destructive command patterns (e.g. `rm -rf`, `curl | sh`, force pushes)
  in setup or agent commands.
- **`large_scope_change`** — an unusually broad change touching many files.

These detections are heuristic and meant to surface changes for human review. Suites choose which
categories block delivery via `defaults.risk_policy.block_on`.

The dashboard binds to `127.0.0.1` by default and serves artifacts only after resolving the path
beneath the repository's `.codetrials/runs` root. It has no authentication and should not be bound
to an untrusted network.

Static export accepts only known text evidence beneath the selected suite root. It rejects
symlinked/escaped sources, excludes prompts, task files, unknown files, SQLite, and worktrees, and
requires an empty destination. This is containment and data minimization, not a guarantee that
source diffs or logs are non-sensitive. Optional container execution is future work.
