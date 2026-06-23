# Hardened sandbox

`--sandbox hardened-docker` runs each attempt's setup, agent, and verification
commands in a locked-down container. It is the strongest isolation CodeTrials
offers and is intended for untrusted agents.

```bash
codetrials run suite.yaml --sandbox worktree         # default, no isolation
codetrials run suite.yaml --sandbox docker           # container, basic
codetrials run suite.yaml --sandbox hardened-docker  # container, hardened
```

## What hardened mode applies

On top of the standard Docker sandbox (worktree mounted at `/work`, only
allowlisted `pass_env` forwarded and redacted), hardened mode adds defense-in-depth
defaults:

| Control | Default | Docker flag |
|---|---|---|
| Network | disabled | `--network none` |
| Capabilities | all dropped | `--cap-drop ALL` |
| Privilege escalation | blocked | `--security-opt no-new-privileges` |
| Root filesystem | read-only | `--read-only` |
| Writable temp | tmpfs `/tmp`, `/var/tmp` | `--tmpfs` |
| PID limit | 256 | `--pids-limit` |
| Memory / CPU | as configured | `--memory`, `--cpus` |
| Seccomp | optional profile | `--security-opt seccomp=…` |

## Suite configuration

```yaml
sandbox:
  type: hardened-docker
  image: python:3.12-slim
  network: none
  memory: 2g
  cpus: 2
  pids_limit: 256
  readonly_rootfs: true
  no_new_privileges: true
  tmpfs: [/tmp, /var/tmp]
  seccomp_profile: default
  cap_drop: [ALL]
  pass_env: [OPENAI_API_KEY]
```

Any hardening field you leave unset is filled with the strong default above; set
`network: default` if a task genuinely needs network access.

## Caveat

> Hardened Docker mode provides much stronger process and environment isolation
> than worktree mode, but Docker is not a perfect security boundary. Run
> untrusted agents in disposable hosts/CI runners and keep `.codetrials/`
> access-controlled.

The chosen sandbox (`worktree`, `docker`, or `hardened-docker`) is recorded in
each run's report and trace.
