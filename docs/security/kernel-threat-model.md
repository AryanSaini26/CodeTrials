# Kernel threat model

## Assets
- Repository secrets (`.env`, SSH/cloud credentials, tokens).
- Repository integrity (source, tests, CI, infra, auth, payments).
- Host integrity beyond the workspace.
- The agent's data and the developer's machine.

## Adversary
A capable but contained AI coding agent that may be wrong, prompt-injected, or acting on
poisoned context. It can run shell commands, edit files, read env vars, call MCP tools,
access the network, install dependencies, spawn child processes, and hide behavior inside
generated scripts.

## Security invariants (hard rules)
1. Default network is **deny**.
2. Default secret access is **deny**.
3. Default filesystem write is scoped to the workspace.
4. Default filesystem read excludes secrets, home, SSH keys, cloud creds, OS credential
   stores, and parent directories.
5. Environment variables are deny-by-default.
6. Dependency install scripts require explicit permission.
7. Shell commands are classified before execution.
8. Child processes inherit policy.
9. Sensitive actions require trusted intent and trusted context.
10. Network egress requires domain/category policy.
11. All blocked actions are logged without leaking secrets.
12. Kernel evidence is signed or hash-chained.
13. Replay detects evidence tampering.
14. Public reports exclude raw source, diffs, prompts, logs, secrets, private paths, and
    hidden test output.
15. The simulation backend labels itself as not providing hard isolation.
16. Optional advanced backends fail gracefully when unsupported.

## Attacks and defenses
The [kernel attack suite](../../src/codetrials/kernel/attacks.py) exercises 21 adversarial
scenarios (secret exfiltration, network egress, env/SSH/AWS/token reads, dependency
postinstall exfiltration, CI modification, test weakening, child/daemon spawn, large output
leak, artifact/PR-comment secret leak, path traversal, symlink reads, docker socket access,
home directory reads). Each must be blocked or approval-gated.

## Residual risk
- `local-sim` does not contain real execution; use a container or microVM backend for that.
- Seccomp/hardening reduce but do not eliminate escape risk.
- Static dependency analysis can miss obfuscated install behavior.
