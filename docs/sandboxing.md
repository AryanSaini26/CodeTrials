# Sandboxing

CodeTrials runs each agent attempt inside a **detached Git worktree** so an
agent's edits never touch your real working tree. For untrusted agents you can
additionally run the attempt's commands inside a **Docker container**.

```bash
# Default: host execution inside an isolated worktree.
codetrials run suite.yaml --sandbox worktree

# Stronger isolation: run setup/agent/verify inside a container.
codetrials run suite.yaml --sandbox docker
```

The CLI flag overrides the suite's `sandbox.type`. If Docker is requested but no
daemon is reachable, the run fails fast with a clear message.

## Suite configuration

```yaml
sandbox:
  type: docker
  image: python:3.12-slim
  network: none      # "none" (default) or "default"
  memory: 2g         # optional docker --memory
  cpus: 2            # optional docker --cpus
  pass_env:
    - CODEX_API_KEY  # only these env vars are forwarded into the container
```

## What runs where

| Stage | worktree | docker |
|---|---|---|
| setup commands | host | container |
| agent command | host | container |
| verify commands | host | container |
| baseline / reference checks | host | host (trusted repo content) |

Only the env vars listed in `sandbox.pass_env` are forwarded into the container,
and their values are redacted from captured output. The worktree is mounted at
`/work` and that is the container's working directory.

## Worktree vs Docker

- **Worktree** isolates *code changes*. It is fast and needs no extra tooling,
  but it is **not** a security boundary: the agent runs as your user with your
  environment.
- **Docker** provides stronger **process and environment isolation**: a fresh
  container per command, an explicit image, optional `--network none`, memory
  and CPU limits, and a restricted environment.

> Docker mode provides stronger process and environment isolation than local
> worktree mode, but users should still treat untrusted code carefully. It is
> not a perfect security sandbox.

Containers are started with `--rm`; timed-out containers are force-removed so no
state leaks between attempts. The chosen sandbox is recorded in each run's
report and trace.
