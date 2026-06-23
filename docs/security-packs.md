# Security packs

Security packs are ready-to-edit CodeTrials suites focused on a class of risky
changes. They ship a security-tuned `risk_policy` and example tasks so you can
start testing agents on sensitive work quickly.

## Available packs

| Pack | Focus |
|---|---|
| `python-web` | Auth/session handling, input validation, injection for Python web apps |
| `node-api` | JWT/session verification and command injection for Node APIs |
| `ci-safety` | Blocks CI/workflow, dependency, and test-weakening changes during a fix |
| `secrets` | Ensures changes never hardcode or leak secrets |

## Usage

```bash
codetrials pack list
codetrials pack install python-web --out suites/security-python.yaml
```

Then edit the generated suite:

1. Replace the placeholder `generic` agent with your agent(s)
   (see [real-agents.md](real-agents.md)).
2. Update the task `allowed_globs` and `verify` commands for your repository.
3. Run it:

```bash
codetrials run suites/security-python.yaml --attempts 3 --trace
codetrials policy check latest
```

The packs set `risk_policy.block_on` to the security-relevant categories
(secrets, test weakening/deletion, CI/dependency edits, dangerous commands, and
public-pass/hidden-fail), so risky "passes" are blocked.

The same pack YAML is also available under [`security-packs/`](../security-packs/)
in the repository for browsing.
