# v4.7 conformance, adversarial, reliability, recovery, and privacy suites

Phase 13 adds deterministic source-free scenario catalogs for validating the underwriting workflow.
The suite checks expected outcomes; it does not execute a second underwriting engine and does not let
an LLM decide evidence status, appetite results, incident severity, loss, or insurance outcomes.

## Conformance scenarios

The conformance catalog covers complete and partial submissions, stale testing, conflicting
authority, near misses, appetite outcomes, covenant breaches, renewal changes, portfolio
concentration, claims evidence packages, consent contributions, and small-cohort suppression.

## Adversarial scenarios

The adversarial catalog is fail-closed. It includes fake testing records, submission substitution,
appetite downgrades, hidden or deleted incidents, wrong subjects/deployments, dependency omissions,
condition bypass, stale recommendation replay, forged human decisions, cross-tenant portfolio access,
contribution without consent, reidentification, small-cohort inference, fixture/observed-data mixing,
regulated insurance overclaims, and LLM recommendation mutation.

## Reliability scenarios

Reliability metrics are bucketed and deterministic. Phase 13 covers submission processing, evidence
graph construction, appetite evaluation, portfolio aggregation, scenario execution, covenant update,
renewal comparison, claims package creation, and contribution transformation.

## Recovery scenarios

Recovery scenarios cover interrupted submissions, partial evidence writes, appetite compilation
failure, portfolio rebuilds, covenant replay, claims package rebuilds, consent withdrawal, and
participant deletion.

## Privacy scenarios

Privacy scenarios exercise public source-free artifacts and network contribution boundaries. Private
identifiers and regulated-activity overclaims are expected to be blocked.

## Report semantics

The conformance report records counts, expected outcomes, actual outcomes, privacy coverage,
recovery requirements, reliability metrics, and whether all expected outcomes matched. It is a
technical readiness artifact only and cannot create commercial proof or regulated insurance actions.
