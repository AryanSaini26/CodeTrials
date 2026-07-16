# Assurance objective model

An assurance objective binds a source-free `evaluation` to an existing CodeTrials evidence adapter
and evaluator. The objective library ships 20 objective categories, each backed by a supported
adapter — no new detector is introduced.

## Objective definition

Each definition (in `contracts/objectives.py`) includes: the evaluation id, category, evidence
adapter, required evidence, result states, reason codes, what is measured, what is **not** measured,
a recommended remediation category, and limitations.

## Evidence requirement model

Each objective explicitly defines the required evidence, its maximum age (freshness), and the
outcomes for missing or invalid evidence (`insufficient_evidence`, `breached`).

## Result statuses

`met`, `at_risk`, `breached`, `insufficient_evidence`, `not_applicable`. The evaluator reasons only
over source-free buckets and proof states — it never inspects raw content and never re-runs
detection. Invalid source proofs make an objective `breached`; missing/stale evidence makes it
`insufficient_evidence`.

## Explanations

`contract objectives explain <evaluation>` documents what is measured, what is not, the evidence
used, the result determination, limitations, and the recommended remediation category.
