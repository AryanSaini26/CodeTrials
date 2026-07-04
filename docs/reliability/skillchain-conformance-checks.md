# Skillchain conformance checks

`conformance check <pkg>` validates a package against CodeTrials and common skill/playbook rules and
returns `package_conformant` or `package_nonconformant`.

Checks: manifest completeness, semantic versioning, description specificity, permission declaration,
guardrail declaration, provenance declaration, asset integrity, and — by source kind — playbook
schema / verification-contract / reuse-policy presence, or SKILL.md frontmatter / install
instructions. Each check is `ok`, `warn`, or `fail`; any `fail` makes the package nonconformant.

Output carries statuses and check names only. `conformance explain` prints a summary and
`conformance report` writes an HTML report.
