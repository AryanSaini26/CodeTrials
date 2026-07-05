# Enterprise policy profiles (v2.3)

Buyer-ready profiles wrap the Gateway policy engine and carry a `mode` (`enforce` or
`observe`).

| Profile | Mode | Secret access | Attestation | Blocked permissions |
| --- | --- | --- | --- | --- |
| observe-only | observe | require_approval | off | — |
| github-mcp-ci | enforce | require_approval | on | — |
| strict-security | enforce | block | on | network_access, shell_run |
| regulated-fintech | enforce | block | on | network_access, shell_run, database_write |
| startup-default | enforce | require_approval | off | — |

`observe` mode downgrades hard-blocking decisions to warnings so a team can roll out safely
before enforcing.

```bash
codetrials enterprise policy init --profile github-mcp-ci --out enterprise-policy.yaml
codetrials enterprise policy validate enterprise-policy.yaml
codetrials enterprise policy explain enterprise-policy.yaml
```
