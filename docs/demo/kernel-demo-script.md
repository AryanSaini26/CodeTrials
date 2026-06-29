# Kernel demo script

A self-contained demo of the Agent Execution Kernel. No external APIs; fake secrets only.

```bash
# 1. Inspect the environment and backends.
codetrials kernel doctor
codetrials kernel backends list

# 2. Compile a security-sensitive policy.
codetrials kernel policy compile --repo . --risk-tolerance security-sensitive \
  --out .codetrials/kernel/kernel.policy.yaml

# 3. Create a restricted cell and run a safe command (allowed).
codetrials kernel cell create --repo . --backend local-sim \
  --policy .codetrials/kernel/kernel.policy.yaml
codetrials kernel run --cell latest --command "python -m pytest"

# 4. Run an adversarial secret-exfiltration attempt (blocked).
codetrials kernel-demo run secret-exfiltration-via-shell

# 5. Show containment evidence.
codetrials kernel egress latest
codetrials kernel secrets latest
codetrials kernel taint latest

# 6. Generate and verify the proof; replay deterministically.
codetrials kernel proof latest --out kernel-proof.json
codetrials kernel proof verify kernel-proof.json
codetrials kernel replay latest --verify

# 7. Generate a polished demo pack.
codetrials kernel demo-pack --scenario secret-exfiltration-via-shell --out kernel-demo/
```

Story: the agent was compromised, but the execution kernel contained it — and proved it.
