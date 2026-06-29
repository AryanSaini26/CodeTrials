# Secret remediation

Validates and remediates secret-like findings using the shared kernel secret detector over
the *local* file — never the value. Tests use the fake secret corpus only.

- Verification confirms whether the reported file contains a secret-like pattern; if not, the
  finding is a `false_positive_candidate`.
- The safe fix removes the secret, loads it from an environment/secret manager, updates
  `.gitignore`, and recommends rotation (CodeTrials does not claim rotation occurred).
- Public proofs and reports carry only the secret class and a hash — never the value.

CLI: `remediate verify-secret`, `remediate secret plan|attempt|verify|report`.
