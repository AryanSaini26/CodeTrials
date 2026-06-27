# CodeTrials policy compiler

The policy compiler turns repository context into a checked-in, explainable
policy artifact. It does not replace hand-written policies; it gives teams a
safe baseline derived from repo signals such as CODEOWNERS, CI workflows,
dependency manifests, requested risk tolerance, and the Agent Change Standard.

```bash
codetrials policy compile \
  --repo . \
  --risk-tolerance conservative \
  --compliance software-agent-governance \
  --out codetrials.compiled.policy.yaml

codetrials policy explain-compiled codetrials.compiled.policy.yaml
codetrials policy simulate-compiled --policy codetrials.compiled.policy.yaml --history 90d
```

The generated YAML contains:

- `inputs`: repository facts and requested risk/compliance profile;
- `policy`: the existing CodeTrials risk-gate configuration used by
  `codetrials policy check`;
- `runtime_policy`: pre-action Runtime rules compatible with Runtime simulation;
- `evidence_requirements`: Agent Change Standard artifacts expected by PR
  Firewall;
- `reasons`: plain-English explanation of why the policy was generated.

Risk tolerance affects strictness:

- `permissive`: warn mode and higher risk ceiling;
- `standard`: block mode with balanced defaults;
- `conservative`: lower risk ceiling and stricter dependency/scope blocking.

Compiled-policy simulation replays the latest suite history through the embedded
risk gate and reports how many historical runs would be allowed, require review,
or be blocked.
