# Running a pilot

CodeTrials runs a full paid pilot from first contact to a renewal decision,
entirely local-first. Each pilot gets a workspace under
`.codetrials/pilots/<id>/` (gitignored).

## Lifecycle

```text
created -> intake_started -> configured -> running -> report_ready
        -> reviewed -> converted | lost | paused
```

## Commands

```bash
codetrials pilot create acme --company "Acme Corp"
codetrials pilot intake acme        # complete intake.yaml + success-criteria.yaml
codetrials pilot configure acme --pricing team-beta-299-month
codetrials pilot run acme           # grounds a report in local results
codetrials pilot report acme --out acme-report.html        # html (default)
codetrials pilot report acme --format markdown
codetrials pilot report acme --format zip
codetrials pilot status             # all pilots, or `status acme` for one
codetrials pilot close acme --outcome converted
```

## Conversion documents

```bash
codetrials pilot proposal acme --out proposal.md
codetrials pilot invoice-draft acme --out invoice-draft.md
codetrials pilot renewal-plan acme --out renewal.md
```

The invoice draft is **not** a tax document — generate the final invoice in your
own billing system. CodeTrials never stores payment details.

## Pricing presets

`free-design-partner`, `paid-private-report-500`, `paid-private-report-1000`,
`paid-private-report-2000`, `team-beta-299-month`, `self-hosted-beta-999-month`,
`enterprise-custom`. These are pricing hypotheses, not enforced billing.

## Privacy

The pilot report and all documents contain only redacted summaries. Source code,
raw diffs, and logs never leave the pilot environment by default. Reproduce the
redaction proof with `codetrials security redaction-test`.
