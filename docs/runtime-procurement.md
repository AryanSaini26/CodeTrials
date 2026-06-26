# CodeTrials Runtime — procurement one-pager

**What it is.** CodeTrials Runtime is a repo-aware pre-action enforcement layer
for AI coding agents. It intercepts each agent action before execution and
decides allow / block / stage / require-approval based on repo policy, the
user's intent, code ownership, security risk, agent trust history, and
blast-radius budgets.

**Why it matters.** AI agents now open pull requests directly. Vendor logs are
the agent grading itself. Runtime is the independent control plane that ensures
agents cannot exceed the task, weaken tests, edit CI, leak secrets, or touch
sensitive areas without approval.

**How it protects you.**
- Pre-action decisions with stable reason codes (auditable).
- Intent binding: permissions narrow to the actual request; they never expand
  static policy.
- Blast-radius budgets cap files, lines, commands, and network calls per session.
- Staged/transactional changes: risky writes are staged for review, not applied
  blindly.
- Signed evidence for every decision; SIEM/SARIF/JUnit exports.

**Data handling.** Local-first and self-hostable. Source code, raw diffs, and
logs never leave your infrastructure by default; only redacted summaries are
shared if you opt in. Reproduce the redaction proof with
`codetrials security redaction-test`.

**Deployment.** Local CLI, self-hosted runtime, or hosted beta. SSO/OIDC and
RBAC available. No marketplace purchase flow or production billing is required to
evaluate.

**Get started.** Run `codetrials demo run --scenario runtime-enforcement`, then a
paid pilot (`codetrials pilot create`).
