# Incident Forensics Threat Model

CodeTrials incident forensics is local-first, fixture-first, and evidence-oriented. It helps
reconstruct an AI-change incident from public-safe signals, release evidence, timelines,
causal graph hints, recovery plans, and proof bundles. It is not an incident-management
platform, production observability backend, or automatic rollback system.

## Assets protected

- Raw logs, stack traces, customer identifiers, production URLs, and secrets.
- Private incident-provider payloads and observability records.
- Managed incident evidence under `.codetrials/incidents/`.
- Public reports, postmortems, proofs, bundles, dashboard pages, API responses, and SDK output.

## Trust boundary

The v1.7 implementation trusts local fixture inputs and explicit user-provided files. It
redacts known private fields and emits public-safe summaries, categories, hashes, reason codes,
and local artifact references. Provider integrations are fixture adapters unless the user adds
their own wrapper outside the core milestone.

## In-scope threats

- Accidentally copying raw provider payloads into reports or proof bundles.
- Treating weak correlation as certain causality.
- Generating recovery instructions that imply production execution without manual review.
- Publishing incident reports that include secrets, private links, or customer-specific data.
- Confusing local demo metrics with production/customer/revenue measurements.

## Current controls

- Incident signals reject private summaries and keep private references in `raw_private_ref`.
- Public artifacts avoid raw logs, raw paths, customer records, and secret values.
- Attribution and recovery output includes confidence language and limitations.
- Recovery execution is confirm-gated and fixture-only.
- Proofs and evidence bundles hash public-safe artifacts instead of embedding private payloads.
- API, dashboard, Markdown, HTML, and SDK surfaces recursively redact private fields.

## Deferred controls

Production provider authentication, hosted storage, automated rollback, live incident creation,
container isolation, and organization-wide incident workflows remain deferred. Teams should keep
using their existing incident-management and observability systems as the operational source of
truth.
