# Migration to v5.1

v5.1 is additive. Existing CodeTrials APIs, CLI commands, plans, permits, receipts, attestations,
Twin artifacts, databases, and reports remain readable. Initialize `.codetrials/memory` separately;
the feature neither imports private backend content nor changes existing records. Optional memory
bindings serialize only when present, preserving older signed payloads.

Start with a fixture backend, run the complete memory conformance suite, review privacy output, and
verify portable records offline. Production adapters must define content ownership, transactional
guarantees, identity and authority mapping, deletion semantics, failure recovery, and explicit human
approval before enabling any external mutation.
