# v4.7 consent-based risk data network

The Agent Risk Intelligence Network is opt-in only. A normal underwriting command never contributes
data to any external network. Phase 11 adds source-free primitives for participants that explicitly
choose to share deidentified aggregate-risk facts.

## Contribution consent

Every contribution records:

- contributor bucket;
- selected artifact categories;
- time period;
- permitted uses;
- retention statement;
- withdrawal behavior;
- aggregate-report eligibility;
- research eligibility;
- commercial-product eligibility;
- prohibited uses.

The default fixture consent prohibits single-participant reports, raw artifact reconstruction, and
regulated insurance decisions. CodeTrials still supplies technical facts and aggregate analytics only;
it does not quote, bind, price, approve, decline, or adjudicate insurance.

## Contribution preview

Before a contribution can be validated, the preview lists the exact source-free top-level fields that
would leave the participant environment and the fields that stay local. Fields are eligible only when
they are both:

1. an allowed underwriting contribution category; and
2. explicitly selected by consent.

Private keys, raw prompts, raw logs, raw diffs, source code, identifiers, URLs, exact private losses,
contracts, policy material, and customer data remain rejected from public artifacts.

## Deidentification

The deidentification step removes or transforms:

- direct identifiers;
- stable public identifiers;
- rare categories;
- exact dates where a bucket is sufficient;
- exact financial values;
- small geographic groups;
- small cohort attributes.

Suspicious free-form strings that look like private identifiers are suppressed before any public
artifact is returned.

## Cohort privacy

Aggregate reports enforce configurable cohort thresholds. Reports are unavailable when the minimum
participant count is not met or when a single-participant report would result. Small cells and rare
events are suppressed. Every aggregate report carries a selection-bias warning and missing-data
limitations.

## Signing, provenance, and withdrawal

Each contribution records consent version, schema version, transformation version, source category,
observed/synthetic/fixture provenance, contributor signature, ingestion-verification status, and
withdrawal status. Withdrawal records distinguish:

- local source-free contribution records that can be deleted;
- future aggregates that can exclude the withdrawn contribution;
- already published aggregate cells that cannot be reconstructed back into individual records.

## Aggregate benchmark reports

Supported report kinds cover exposure distribution, common control gaps, testing-result distribution,
incident and near-miss categories, dependency concentration, remediation duration buckets, and
covenant-breach categories.

Reports disclose sample size, participant count, coverage bucket, provenance, suppression rules,
selection bias, missing-data limitations, and whether independent validity has been established. The
default is no independent validity claim.
