# Runtime conformance and calibration

Existing transaction journals and signed receipts are projected into source-free Runtime Trace
events. Projection does not upgrade trust: missing observations stay missing, unknown observations
stay unknown, and raw payloads never enter Twin artifacts.

Trace conformance classifies modeled, alternative, unmodeled, missing, reordered, state-mismatch,
property-violation, and unknown observations. Signed Conformance Records bind the result to its
Operational Envelope. Selected safety properties can also be evaluated by an online monitor
without granting authority.

Calibration reports observed transition frequencies plus latency and failure-category
distributions. They are samples, not verified probabilities. Calibration may propose a model
update, but cannot approve one or remove an approved property. A distinct, explicit human approval
record is required, and property-weakening proposals fail closed. Material drift is emitted through
the existing namespaced `conformance-status-change` Signal event.
