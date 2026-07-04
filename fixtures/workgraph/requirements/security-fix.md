# Fix authentication token leakage vulnerability

Fix a security vulnerability where authentication session tokens can leak through an unsanitized log
path. Sanitize the affected code and add a regression test.

## Acceptance criteria

- Session tokens are never written to logs.
- A regression test fails before the fix and passes after.
- Security validation passes.

## Constraints

- Change must pass AppSec validation.
- Requires human review before merge.
