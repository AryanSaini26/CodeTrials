# v4.4.1 continuous-assurance pilot execution

Phase 10 prepares source-free execution artifacts for the paid pilot. It does not run customer
systems or claim observed results.

Core commands:

```bash
uv run codetrials commercial pilot-execution baseline-template --out baseline.json
uv run codetrials commercial pilot-execution degradation-plan
uv run codetrials commercial pilot-execution enforcement-plan
uv run codetrials commercial pilot-execution monitoring-template --out monitoring.json
uv run codetrials commercial pilot-execution weekly-template --out weekly-report.json
uv run codetrials commercial pilot-execution executive-readout
```

The trusted baseline requires valid identity, authority, Passport, fresh evidence, local policy
admission, short-lived permit, successful protected action, and signed decision receipt.

The degradation plan covers stale evidence, at-risk objective, breached objective, narrowed
delegation, Passport revocation, and issuer-key compromise.

The enforcement plan covers permit re-evaluation, revocation, replay refusal, sensitive-action
approval, wrong-resource refusal, and recovery after valid remediation.

Weekly reports must label every section as one of: observed fact, customer-supplied fact, fixture
result, target, hypothesis, unknown, or limitation.
