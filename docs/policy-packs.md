# Policy packs

Policy packs turn policy-as-code into a product asset: a versioned bundle of a
policy, a README, and decision fixtures for a specific governance posture.

```bash
codetrials policy pack list
codetrials policy pack install fintech-strict
codetrials policy pack test fintech-strict
codetrials policy pack explain fintech-strict
```

## Available packs

`startup-standard`, `fintech-strict`, `healthcare-phi-safe`,
`enterprise-conservative`, `open-source-maintainer`, `ai-agent-rollout`,
`slack-agent-governance`, `github-agent-governance`. Each is versioned and lives
under [policy-packs/](../policy-packs/) with `policy.yaml`, `README.md`,
`meta.yaml`, fixtures, examples, and tests.

## Install and visibility

`install` writes the pack's `policy.yaml` to `codetrials.policy.yaml` and records
the active pack. The active pack then appears:

- on the local `/org` dashboard page, and
- in the generated PR comment header.

## Testing

`policy pack test` validates the pack's policy and runs its decision fixtures
(category set -> expected decision). All packs ship with passing fixtures, and
the suite enforces this.
