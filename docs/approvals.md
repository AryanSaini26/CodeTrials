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

Runtime enforcement approvals use the same local queue, but are scoped under the
Runtime command group so reviewers can stay in the pre-action workflow:

```bash
codetrials runtime approvals list --pending
codetrials runtime approvals show <APPROVAL_ID>
codetrials runtime approvals approve <APPROVAL_ID> --reason "Reviewed proposed test edit"
codetrials runtime approvals reject  <APPROVAL_ID> --reason "Outside declared intent"
```

## What an approval contains

- Agent and source (PR, local diff, Slack thread)
- PR link and number of files changed
- The policy rule that triggered it
- Risk findings and hidden/public status
- A recommended decision
- Runtime session/action IDs and action summary, when the request came from
  `codetrials runtime proxy --mode enforce`

## Lifecycle

`pending → approved` or `pending → rejected`. A resolved approval cannot be
re-resolved. The decision and reason are recorded with a timestamp and flow into
the [audit export](audit-export.md), so governance of AI changes is reviewable
after the fact.

For Runtime approvals, the runtime session dashboard also shows the pending or
resolved approval next to the action timeline and staged changes. Slack/GitHub
notifications should carry only this redacted approval summary; direct API
posting remains an integration-layer concern rather than a Runtime side effect.
