"""Generate buyer-facing pilot documents from workspace state."""

from __future__ import annotations

from datetime import date

from codetrials.pilot.pricing import PricingPreset, format_price
from codetrials.pilot.workspace import PilotRecord


def proposal_markdown(record: PilotRecord, preset: PricingPreset | None) -> str:
    price = format_price(preset) if preset is not None else "to be confirmed"
    plan_line = f"{preset.label} ({price})" if preset is not None else "to be confirmed"
    return f"""\
# CodeTrials pilot proposal: {record.company}

## The problem

AI coding agents now open pull requests directly. Vendor logs are the agent
reporting on itself. {record.company} needs an independent answer to one
question: can this agent safely modify our codebase?

## What we will test

- The agents your team already uses (configured in `agents.yaml`).
- Real task types from your repositories (no source code leaves your
  environment by default).
- Public and hidden checks, security analysis, and a policy gate.

## Repos and tasks

Scoped in `intake.yaml` and `repo-access.md`. We start with the least access
that works: local diffs or a read-only PR token.

## Deliverables

- An executive pilot report (HTML + Markdown).
- Per-agent risk certification (A-F) by task type.
- Security findings and a recommended rollout policy.
- An anonymized summary you may share internally.

## Timeline

- Week 1: intake and configuration.
- Week 2: evaluation runs.
- Week 3: report review and rollout recommendation.

## Privacy and data handling

Local-first and self-hostable. Source code, raw diffs, logs, and secrets never
leave your infrastructure by default; only a redacted report summary is shared
if you opt in. Reproduce the redaction proof with
`codetrials security redaction-test`.

## Price

{plan_line}

## Success criteria

Defined in `success-criteria.yaml`. The pilot succeeds when {record.company} can
make a confident rollout decision per agent and task type.

## Next steps

1. Confirm scope and pricing.
2. Sign off on `repo-access.md`.
3. We run the evaluation and deliver the report.
"""


def invoice_draft_markdown(record: PilotRecord, preset: PricingPreset | None) -> str:
    today = date.today().isoformat()
    price = format_price(preset) if preset is not None else "TBD"
    label = preset.label if preset is not None else "Pilot engagement"
    cadence = preset.cadence if preset is not None else "one-time"
    return f"""\
# Invoice draft (not a tax document)

- Date: {today}
- Bill to: {record.company}
- Reference: CodeTrials pilot {record.pilot_id}

| Item | Cadence | Amount |
| --- | --- | --- |
| {label} | {cadence} | {price} |

This is a draft for internal review. Generate a final invoice through your own
billing/accounting system. CodeTrials does not store payment details.
"""


def renewal_plan_markdown(record: PilotRecord, preset: PricingPreset | None) -> str:
    price = format_price(preset) if preset is not None else "to be confirmed"
    return f"""\
# Renewal plan: {record.company}

## Where the pilot landed

- Pilot state: {record.state}
- Pricing during pilot: {price}

(Reference the delivered pilot report and certification for specific results;
this plan should cite the agents evaluated and the rollout recommendation.)

## Proposed continuation

- Move from a one-time report to recurring evaluation on every agent PR.
- Add the GitHub App so checks and comments run automatically.
- Expand to the next set of repositories and task types.

## Recurring value

- Monthly trust report and alerting on new agent versions.
- Audit evidence for security and procurement review.
- A rollout policy that tightens as confidence grows.

## Next steps

1. Review pilot results together.
2. Choose a recurring plan.
3. Schedule onboarding for the next repositories.
"""
