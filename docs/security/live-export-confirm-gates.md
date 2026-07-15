# Live export confirm gates

Live exports are **dry-run by default and confirm-gated**. This document describes the gate.

## The gate

Every live-export command (`codetrials evidence-router export <destination> …`) defaults to
`--dry-run`. A live send requires **all** of:

1. an explicit `--confirm` (with `--no-dry-run`),
2. a config with `allow_live_exports: true` (false by default),
3. a transport wired up out-of-band by the operator.

With only a dry-run, the router returns a preview and an export proof and **executes nothing**. With
`--confirm` but `allow_live_exports: false`, the router returns a confirm-required scaffold and still
executes nothing.

## No live network calls in tests

Even when confirmed and `allow_live` is set, the default transport (`NullTransport`) makes **no
network call** — it records the intent of a source-free payload for an out-of-band operator. Tests
inject a **mocked transport** that records a delivery attempt without any network I/O. There are no
live external calls anywhere in the test suite.

## Secret and identifier handling

Secrets are resolved by environment-variable **name** only; values are never read, printed, or
persisted, and destination identifiers are never stored. See
[integration-export-boundaries.md](integration-export-boundaries.md).
