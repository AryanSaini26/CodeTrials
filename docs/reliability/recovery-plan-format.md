# Recovery Plan Format

Recovery plans recommend a public-safe action bucket such as rollback release, revert PR,
disable feature flag, patch forward, restore config, block agent route, tighten release gate,
scale service, restart service, or manual escalation.

Each plan includes alternatives, approval requirements, confirmation requirements, reason codes,
steps, evidence hashes, and limitations. CodeTrials never executes production recovery actions in
v1.7; the plan is an aid for human operators.

Plans avoid production commands, credentials, environment-specific paths, customer data, and raw
logs. Actual rollback or deployment work must happen through the owning team's normal controls.

