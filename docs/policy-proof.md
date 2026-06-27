# CodeTrials Policy Proof

Policy proofs are public-safe audit artifacts for CodeTrials policy decisions.
They explain why a suite run or PR gate decision happened without embedding raw
source code, diffs, logs, prompts, or secrets.

Generate a proof for the latest suite run:

```bash
codetrials policy proof latest --out policy-proof.json
```

Verify it:

```bash
codetrials policy proof verify policy-proof.json
```

Explain it:

```bash
codetrials policy proof explain policy-proof.json
```

## What is inside

Each proof contains:

- `policy_proof_version`: the proof schema version.
- `policy_hash`: SHA-256 of the redacted policy snapshot.
- `input_hash`: SHA-256 of the redacted decision input summary.
- `decision`: `allow`, `warn`, `block`, or `require_approval`.
- `matched_rules`: rule IDs, expression hashes, reason codes, and decisions.
- `unmatched_required_rules`: configured rules that did not fire.
- `evaluation_time_ms`: measured proof build time.
- `decision_engine_version`: the CodeTrials decision-engine label.
- `signature`: a deterministic SHA-256 signature over the proof payload.

Verification recomputes the policy hash, input hash, and signature. Editing the
decision, matched rules, input summary, policy snapshot, or hashes causes
verification to fail.

## Privacy boundary

Policy proofs include only summarized metadata such as run IDs, agent names,
task IDs, reason categories, and risk scores. They intentionally avoid raw
diffs, source code, command logs, prompts, hidden-check output, and secret
values. Those remain in the appropriate protected CodeTrials evidence bundles.
