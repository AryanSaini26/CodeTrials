# Dependency remediation

Validates dependency vulnerabilities against local manifests and remediates them with a safe
version bump.

- Verification confirms the package is declared, classifies direct/transitive/dev, checks for
  a published fixed version, and notes lockfile presence. Unsupported ecosystems are marked
  `unsupported`.
- The safe fix bumps to the minimal fixed version and updates the lockfile, avoiding
  unrelated dependency churn. A wildcard/git dependency is flagged dangerous.
- Install scripts are sandboxed by the Agent Execution Kernel; registry egress is policy
  controlled.

CLI: `remediate verify-dependency`, `remediate dependency plan|attempt|verify|report|graph`.
