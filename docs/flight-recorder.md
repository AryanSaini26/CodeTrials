# Command & network flight recorder

When you want to know *what an agent actually did* — which commands it ran, what
it cloned, whether it reached the network — enable the flight recorder.

```bash
codetrials run suite.yaml --record-commands
```

For each attempt CodeTrials prepends a directory of tiny `sh` **shims** to
`PATH`. When the agent (or anything it spawns) calls a recorded command — `git`,
`curl`, `wget`, `pip`, `npm`, `ssh`, package managers, and more — the shim logs
the invocation and then re-executes the real binary. The agent's behaviour is
unchanged; you simply get a record.

## Viewing results

```bash
codetrials flight commands latest   # every recorded invocation
codetrials flight network latest    # invocations that reached the network
```

Both read structured artifacts written under each run:

- `flight/commands.json` — timestamp, command name, and arguments.
- `flight/network.json` — classified network attempts (host and target where
  detectable), derived from `git clone/fetch/push`, `curl`/`wget`, package
  installs, remote shells, and similar.

Network attempts also appear in the execution trace as `network_attempt`
events, and a `commands_recorded` summary event records the total.

## Redaction

Command arguments frequently carry secrets (auth headers, tokens, URLs with
credentials). They are run through the same secret scanner as every other
artifact, so the stored JSON is redacted. The raw shim log is deleted once the
structured artifacts are written.

## Scope and limits

- This is **observability, not a sandbox**. A process can defeat it by calling a
  binary via its absolute path or by resetting `PATH`. For real isolation, run
  under `--sandbox hardened-docker` and combine the two.
- Recording applies to the default `worktree` sandbox (host execution). Under
  Docker sandboxes commands run inside the container and are not shimmed; the
  flag is ignored there.
- Shims and logs live outside the Git worktree, so they never pollute the
  captured diff.
