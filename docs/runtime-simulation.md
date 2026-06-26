# Policy simulation lab

Test a runtime policy against history before enforcing it — read-only, nothing
executes.

```bash
codetrials simulation create --from-history 90d
codetrials simulation run --policy new-policy.yaml
codetrials simulation compare --baseline current.yaml --candidate new-policy.yaml
```

`run` replays historical runtime actions through the candidate policy and reports
how many would have been allowed, required approval, or blocked, plus
false-positive candidates (previously-allowed actions the policy would now block)
and critical risks prevented. `compare` diffs two policies' impact.
