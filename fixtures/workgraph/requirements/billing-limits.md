# Add organization-level billing usage limits

Add organization-level billing usage limits with audit logs and an admin UI so that admins can cap
monthly usage and review changes.

## Acceptance criteria

- Admins can set a monthly usage limit per organization.
- Usage is checked against the limit before allowing new billable actions.
- Every limit change is written to an audit log.
- An admin UI page shows the current limit and recent changes.
- Backend API exposes read and update endpoints for the limit.

## Constraints

- Billing changes must go through human review.
- No customer data may appear in logs.

## Non-goals

- Do not change the existing pricing model.
- Do not add new payment providers.
