# Conformance, adversarial, performance, recovery, and privacy

The v4.8 suite contains all 8 required valid flows, 24 fail-closed attack
scenarios, and 9 recovery cases. Scenario results contain stable reason codes
and source-free evidence hashes. The LLM-output scenario explicitly proves that
model text cannot alter verifier status.

The performance harness reports local mean, median, and maximum microseconds for
the 9 trust operations. It is informational, excludes provider network latency,
and is not a capacity plan or cross-machine benchmark.

The shared golden vector under `fixtures/attestation/golden/` is checked by the
Python verifier, TypeScript SDK, and standalone verifier. It uses canonical JSON
and SHA-256 over source-free runtime bindings.

Privacy tests audit every generated scenario/report for forbidden keys, common
secret shapes, raw identifier markers, and deterministic source-free
serialization. Fake secret corpus entries must be detected; no real secret
material is included.
