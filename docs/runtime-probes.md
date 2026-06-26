# Auto-generated probes

CodeTrials can generate stronger verification automatically. Generated probes are
**untrusted** until validated and promoted; only promoted probes may become
trusted/hidden tests.

```bash
codetrials probes generate --task TASK-1 --repo .
codetrials probes validate --task TASK-1
codetrials probes run latest
```

Probe types: regression, boundary, security, property, api_contract,
differential, dependency_vuln, ci_integrity. `validate` rejects weak/flaky probes
and promotes strong ones.
