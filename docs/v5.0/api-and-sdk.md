# Operational Twin API and SDKs

The v5.0 API is local-first and source-free. `create_twin_api(repo_root)` exposes
`/api/twin/v1` and the following areas:

`models`, `snapshots`, `participants`, `transitions`, `properties`, `assumptions`,
`abstractions`, `verification-runs`, `simulations`, `counterexamples`, `suggestions`,
`envelopes`, `gates`, `traces`, `conformance`, `calibration`, and `readiness`.

The local dashboard registers the same routes. A configured bearer token is checked on every
request. API operations verify portable artifacts; they do not execute a Transaction Plan or
mutate an external system.

Python callers can use `codetrials.twin.sdk.TwinClient` or the
`sdk/python/codetrials_twin` export. TypeScript callers use `TwinClient` from
`@codetrials/runtime`. Both clients expose the same area vocabulary, readiness, verification,
pilot-appliance, and commercial-offer semantics. The TypeScript client uses the local HTTP API;
the Python client can operate in-process without a network listener.

The shared `fixtures/twin/golden/operational-twin-vector.json` vector is verified independently by
Python, TypeScript, and the standalone `codetrials-verify` surface.

## Trust boundary

- Inputs and responses contain source-free categories, hashes, counts, statuses, bounds, and
  limitations.
- External mutations are disabled by default.
- Formal backends are optional isolated tools. Unavailability is reported as `unsupported`.
- A bounded result is not a universal proof.
- Human review remains required for imported models, properties, and suggested guards.
