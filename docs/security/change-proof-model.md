# Change Assurance Proof Model

The v3.3 proof binds the public-safe change artifacts into a signed local-demo assurance proof. It is inspired by provenance and attestation patterns, but it remains a local CodeTrials proof rather than a vendor attestation or hosted compliance artifact.

## Bound artifacts

The proof hashes:

- change record
- scanner evidence
- agentic context
- co-active change risk
- policy decision
- evidence bundle
- provenance export
- report artifact

The proof also records recommendation, decision state, CodeTrials version, proof version, proof id, creation time, and signature.

## Verification

Verification recomputes the signature over canonical public-safe JSON. Any tampering with a bound artifact hash or decision field invalidates the proof. A valid proof means the local CodeTrials artifacts are internally consistent; it does not prove that upstream scanners were correct or that code was manually reviewed.

## Privacy

The proof contains hashes and decision metadata only. It must not contain raw code, raw diffs, prompts, completions, logs, terminal output, repository identifiers, network locators, people, credentials, or customer data.
