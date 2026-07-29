# CI and assurance suites

Verification regression checks rerun whenever the frozen Transaction Plan, participant contracts,
properties, policy, model, or relevant runtime evidence changes. The portable CI projection
contains verification status, per-property results, explicit bounds, a source-free counterexample
summary, Operational Envelope hash, and required action. Its GitHub Check payload grants only
`contents: read` and `checks: write`; artifacts upload even after a failed evaluation.

The conformance and adversarial catalogs cover all 24 required scenarios. Cross-language golden
vectors are checked by Python, the TypeScript runtime, and `codetrials-verify`. Performance results
are local observations, not service-level claims. Reliability scenarios always recover fail closed,
and the privacy audit rejects private keys, raw source/prompt fields, identifiers, and secret-like
values across every supplied artifact.
