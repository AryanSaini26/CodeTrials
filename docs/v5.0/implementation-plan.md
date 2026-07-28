# CodeTrials v5.0 implementation plan

Implementation follows the 16 roadmap phases and preserves v4.9 compatibility. Each phase receives
a focused commit after Ruff, Pyright, pytest, and release checks pass. External formal backends are
optional and fixture-tested; all native tests are deterministic and offline.

The critical path is:

`reviewed bounded IR → native explorer → normalized results → counterexample and suggestions →
signed envelope → existing transaction admission → runtime conformance`.

Frontend, APIs, SDKs, pilot packaging, and commercial readiness are projections over those core
objects and never own formal semantics.
