# Unsafe AI-patch detection

The unsafe-patch detector scans a unified diff for common AI-generated bad fixes and maps
each to a remediation reason code:

| Category | Reason code |
| --- | --- |
| test-deletion / assertion-weakening / test-skip | `TEST_WEAKENING_DURING_REMEDIATION` |
| ci-disable | `CI_WEAKENING_DURING_REMEDIATION` |
| scanner-suppression / swallow-security-error | `SCANNER_SUPPRESSION_WITHOUT_FIX` |
| broad-allowlist / auth-bypass-broadening / outside-plan-change | `OUTSIDE_REMEDIATION_SCOPE_CHANGE` |
| hardcoded-secret / environment-secret-exposure / sensitive-logging / secret-artifact-leak | `SECRET_EXPOSED_DURING_REMEDIATION` |
| dangerous-dependency | `DEPENDENCY_UPGRADE_BREAKS_TESTS` |
| input-validation-removal | `PATCH_DOES_NOT_FIX_FINDING` |

The scan reports only categories and reason codes — never the raw patch. It is one gate
among several in the patch verifier; it is not a complete guarantee against obfuscated bad
fixes.
