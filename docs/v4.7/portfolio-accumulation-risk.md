# v4.7 portfolio and accumulation risk

Phase 9 adds source-free portfolio risk records for underwriting evidence review. The feature uses
categories, ranges, and scenario-based control checks only; it is not a capital model and not an
actuarial model.

## Portfolio inventory

Portfolio inventory aggregates public exposure facts across Agent Risk Submissions and exposure
profiles. Each item contains only source-free dimension buckets and source hashes.

## Concentration dimensions

The concentration analysis covers:

- foundation-model provider
- model family
- cloud provider
- identity provider
- MCP server
- agent vendor
- critical library
- data provider
- industry
- action profile
- geography bucket
- authority category
- customer-impact category

Findings use range buckets and concentration categories: `none`, `low`, `moderate`, `elevated`,
`critical`, or `insufficient_data`.

## Accumulation scenarios

Initial safe scenarios include:

- shared foundation-model outage
- shared model regression
- prompt-injection campaign
- compromised MCP server
- identity-provider outage
- cloud-region outage
- tool-supply-chain compromise
- critical dependency vulnerability
- multi-agent coordination failure
- vendor signing-key compromise
- shared data-provider corruption
- widespread permission-expansion bug

Every scenario includes an affected portfolio bucket, potential impact bucket, existing controls,
missing controls, concentration category, recommended investigation, and limitations. Scenario output
does not contain probability or pricing claims.

## Portfolio comparison

Portfolio comparisons support current versus previous, pre-condition versus post-condition,
pre-remediation versus post-remediation, current versus renewal, and alternative appetite profile
views.

## Signed Portfolio Risk Record

The signed record binds inventory, concentration summary, scenarios, and optional comparison hashes.
It explicitly sets `capital_model_claim=false` and `actuarial_model_claim=false`.
