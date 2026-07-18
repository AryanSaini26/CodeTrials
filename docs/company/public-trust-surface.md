# CodeTrials public trust surface

Primary public message:

> CodeTrials independently proves whether an external AI agent remains trustworthy enough for a
> protected enterprise action.

This v4.4.1 surface deliberately avoids broad platform messaging. The public story is one workflow:
an agent vendor has an enterprise security blocker, CodeTrials verifies source-free evidence, and
the enterprise uses local policy to admit, require approval, attenuate, or revoke one protected MCP,
GitHub, or CI action.

## Vendor path

The vendor path explains:

- why enterprise deals stall when independent agent-trust evidence is missing;
- what source-free evidence the vendor receives;
- how CodeTrials avoids collecting source code, prompts, raw logs, diffs, repository names, names,
  emails, or URLs;
- how the enterprise remains in control through local relying-party policy;
- what one paid pilot tests;
- what the vendor must provide before customer-specific work begins.

Generate it with:

```bash
uv run codetrials commercial public-trust landing --audience vendor --out vendor-trust.md
```

## Enterprise path

The enterprise path explains independent public-key verification, local policy control, protected
MCP/GitHub/CI actions, continuous assurance signals, permit revocation, Signal Response Receipts,
self-hosted or sandbox deployment, and the security-review CTA.

Generate it with:

```bash
uv run codetrials commercial public-trust landing --audience enterprise --out enterprise-trust.md
```

## Free lead magnet

The free lead magnet is the **CodeTrials Agent Trust Readiness Check**. It verifies deterministic
public Passport and Signal fixtures, validates supported public conformance artifacts, and produces a
source-free readiness report. It is not a SaaS product and requires no source-code upload.

```bash
uv run codetrials commercial public-trust readiness-check --out public-trust-check
```

## Public sample evidence

The sample evidence package includes a sample Assurance Passport, trust-status event, enterprise
decision, revoked permit, Signal Response Receipt, executive report, verification instructions, and
honest limitations.

```bash
uv run codetrials commercial public-trust sample-evidence --out public-sample-evidence
```

## Analytics boundary

Public analytics may record only bucketed events:

- landing-page views;
- sample-report views;
- trust-check starts;
- trust-check completions;
- demo requests;
- discovery requests.

It must not collect names, emails, account identifiers, visitor/session IDs, URLs, IPs, repositories,
source code, prompts, raw logs, diffs, or secrets.
