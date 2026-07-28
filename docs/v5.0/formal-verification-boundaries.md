# Formal-verification boundaries

## Claim taxonomy

| Technique | Honest claim | Completion requirement | Never claim |
| --- | --- | --- | --- |
| Formal proof for declared model | `invariant_proved_for_declared_model` | Backend semantics justify the property for the exact reviewed model and assumptions | Universal real-world or LLM correctness |
| Exhaustive finite exploration | `state_space_exhausted_no_violation` | Every reachable state and enabled transition in the declared finite model was explored | Coverage outside that finite model |
| Bounded model checking | `no_counterexample_within_bound` | No violation exists within the declared path/domain bounds under backend semantics | Unbounded safety |
| Symbolic model checking | Backend-specific proved/bounded status | Compiler mapping, assumptions, limits, and completeness are recorded | Safety beyond the encoded model |
| Simulation / Monte Carlo | Simulation observation and estimates | Runs, seed, scenarios, and coverage are recorded | Proof or exhaustive coverage |
| Fuzzing / random exploration | Sampled observation | Seed, bound, generated schedules, and coverage are recorded | Absence of counterexamples |
| Runtime verification | Observed property status | A selected property was monitored over observed runtime events | Unobserved-path safety |
| Trace conformance | Conformance/divergence status | Journal/receipt projection was compared with the approved transition model | Proof that future traces conform |

## Fail-closed rules

- Timeout, memory exhaustion, backend unavailability, malformed output, disagreement, missing
  assumption, unreviewed generated artifact, or unknown behavior yields inconclusive, invalid,
  unsupported, or review-required—not safe.
- Liveness claims record fairness assumptions explicitly.
- Probabilities remain simulation inputs and estimates.
- State-space exhaustion is emitted only after the native visited frontier is empty without a
  bound terminating the run.
- A result is stale after a material plan, participant, model, property, assumption, bound,
  authority, policy, runtime identity, or environment change.
- An Operational Envelope is admissible only while every binding verifies and every required
  runtime guard and approval is satisfied.

## Backend boundary

External checkers are pinned, isolated subprocesses with wall-clock and memory limits. Unit tests
use deterministic fixture outputs and never require installed third-party checkers or network.
Adapters report availability, compiler mapping, configured bounds, assumptions, completeness, raw
result hash, normalized status, counterexample projection, and limitations. Backend disagreement
requires review; CodeTrials never silently selects the most permissive result.
