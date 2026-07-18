# CodeTrials v4.5 integration map — Agent TrustOps + Enterprise Security Review Exchange

v4.5 reuses the v4.0-v4.4.1 systems already in CodeTrials and adds a review-answer layer above
them. It does not create a second runtime gateway, policy engine, evidence store, signing system, or
commercial pipeline.

## Reused systems

| Existing system | v4.5 role | Boundary |
| --- | --- | --- |
| Assessment and Trust evidence | Supplies source-free evidence categories, hashes, freshness, and limitations. | No raw code, diffs, prompts, completions, logs, private names, or destinations enter public review artifacts. |
| Exchange and Signals | Supplies admission, receipt, proof, revocation, and change-signal evidence. | Enterprise policy decisions remain local; v4.5 only summarizes evidence support. |
| Commercial Proof v4.4.1 | Supplies market-proof gates, private-field boundaries, and honest-readiness states. | Technical readiness never becomes commercial proof without observed human evidence. |
| Privacy guards | Reject forbidden keys, secrets, destinations, fake customer/revenue/certification claims, and unsafe public exports. | Private review workspaces are local, excluded from git, and deletable. |
| Release readiness | Exposes milestone readiness with required technical checks and human-evidence warnings. | Missing market evidence keeps the release in `fixture_research`. |

## New TrustOps layer

The new package is `codetrials.trustops`. It owns:

- source-question intake metadata and requirement normalization;
- review requirement status evaluation;
- answer support statuses and reason codes;
- answer evidence records, trust-center summaries, buyer-room receipts, and change impact summaries;
- private/public storage separation under `.codetrials/trustops/`;
- source-free CLI, reports, and readiness surfaces.

## Data flow

Questionnaire or fixture input is normalized into anonymous source-question categories, mapped to
versioned requirements, joined with evidence hashes and freshness, evaluated into one of the allowed
answer-support statuses, optionally approved by a human, then rendered as a signed answer evidence
record. Buyer rooms verify records independently and record only source-free decision categories.
Signals can later mark evidence stale or invalid; TrustOps may only maintain or worsen answer status
until new evidence is attached and approved.

## Non-goals

v4.5 is not a questionnaire chatbot, GRC suite, SOC 2/ISO automation product, public ranking site,
certification, auditor replacement, billing system, marketplace, hosted SaaS, or automatic buyer
approval workflow. Any customer-specific review text, contracts, account names, reviewer names,
emails, private destinations, prompts, logs, source paths, and source code remain private and outside
git/public artifacts.

