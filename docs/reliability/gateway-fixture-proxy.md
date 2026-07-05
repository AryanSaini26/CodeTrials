# Gateway fixture proxy

The Gateway runs **fixture-first**: every decision is deterministic and offline, so tests never make
real network calls and no real credentials are used.

- Tools, servers, calls, traces, and payloads are registered/evaluated from JSON fixtures under
  `fixtures/gateway/`.
- The MCP proxy runs in fixture mode only; a real proxy mode is out of scope and confirm-gated.
- Credentials are fixture leases (scope + TTL + hash); secret values are never generated.
- Demo fixtures and the benchmark suite exercise allow, approval, block, data-flow block,
  quarantine, and kill paths deterministically.

This makes the Gateway safe to demo and CI-test without touching any real system.
