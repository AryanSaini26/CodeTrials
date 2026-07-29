# v5.0 verification pilot guide

The contained pilot appliance combines exactly ten components: a fixture agent, the v4.9
transaction coordinator, the local Twin model service, native explorer, optional isolated formal
backend runner, source-free participant fixtures, deterministic fault injector, fail-closed
execution gate, journal/receipt trace collector, and offline verifier. External mutation is
disabled by default.

The recommended paid pilot pairs one AI-agent vendor with one enterprise platform, security, or
reliability team. The parties select one high-impact workflow spanning three to five independently
managed participants and review five to fifteen properties. The pilot must produce:

1. one concurrency counterexample;
2. one fault counterexample;
3. one human-approved guardrail change;
4. one signed Operational Envelope;
5. one controlled runtime execution;
6. one trace-conformance result; and
7. one recorded annual gateway or SDK purchase decision.

Fixture completion is technical evidence only. A paid, live, or commercially proven state is
reported only from private human-entered evidence under
`.codetrials/twin/private/commercial-evidence.json`. Public artifacts never contain customer
identifiers, workflow payloads, source code, secrets, interview notes, pricing negotiations, or
unverified revenue claims.

## Acceptance sequence

```console
uv run codetrials twin init
uv run codetrials twin model import-transaction --plan fixtures/twin/transactions/software-release-plan.json
uv run codetrials twin state snapshot --from fixtures/twin/state/release-environment.json
uv run codetrials twin model compile
uv run codetrials twin property install --profile safe-software-release
uv run codetrials twin model review --confirm
uv run codetrials twin property review --confirm
uv run codetrials twin check --backend native
uv run codetrials twin simulate --scenario concurrent-release-and-rollback --runs 1000
uv run codetrials twin demo run --scenario concurrent-agents-violate-release-invariant
uv run codetrials twin-conformance run all
uv run codetrials v5.0 readiness
```

The native safe fixture exhausts its declared finite state space. The deliberately unsafe demo
produces a shortest-step, source-free counterexample. Monte Carlo output always carries
`proof_claim: false`.
