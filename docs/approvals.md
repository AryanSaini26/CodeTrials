# Approval workflow

When a policy decides a change needs a human sign-off (`require_approval`),
CodeTrials records a **pending approval**. A reviewer resolves it, and the
decision becomes part of the audit trail.

```bash
codetrials approvals list                 # all approvals
codetrials approvals list --pending        # only pending
codetrials approvals show <APPROVAL_ID>
codetrials approvals approve <APPROVAL_ID> --reason "Reviewed auth changes"
codetrials approvals reject  <APPROVAL_ID> --reason "Hidden test failed"
```

## What an approval contains

- Agent and source (PR, local diff, Slack thread)
- PR link and number of files changed
- The policy rule that triggered it
- Risk findings and hidden/public status
- A recommended decision

## Lifecycle

`pending → approved` or `pending → rejected`. A resolved approval cannot be
re-resolved. The decision and reason are recorded with a timestamp and flow into
the [audit export](audit-export.md), so governance of AI changes is reviewable
after the fact.
