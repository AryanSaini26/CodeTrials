# v4.4.1 paid pilot close playbook

The paid pilot close is a human-owned workflow. Use CodeTrials only to generate source-free
templates, checklists, and gate summaries.

## Technical scoping

Freeze the agent category, identity source, Passport profile, event stream, protected workflow,
action profile, assurance objectives, failure scenarios, data boundary, deployment model, timeline,
and support responsibilities.

```bash
uv run codetrials commercial design-partner scoping-template
```

## Paid proposal

The proposal must include business problem, scope, architecture, deliverables, success criteria,
responsibilities, timeline, price band, payment schedule, limitations, and annual decision. Legal
review is required before use.

```bash
uv run codetrials commercial design-partner proposal-checklist
```

## Security and legal review

Track questionnaire, architecture review, data-processing questions, key-management questions,
hosting questions, required changes, contract comments, and final approval.

```bash
uv run codetrials commercial design-partner review-tracker
```

## Market Gate B

The pilot may begin only after vendor, enterprise, technical owners, decision-maker, signed scope,
price band, payment status, and accepted success criteria are recorded privately.

```bash
uv run codetrials commercial design-partner gate-b-template --out gate-b.json
uv run codetrials commercial design-partner gate-b gate-b.json
```
