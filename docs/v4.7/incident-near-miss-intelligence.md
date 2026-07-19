# v4.7 Incident and Near-Miss Intelligence

The v4.7 incident profile reuses CodeTrials incident-forensics concepts and normalizes them into
source-free categories for underwriting evidence review.

The versioned taxonomy includes:

- hallucinated information
- unauthorized external action
- incorrect tool invocation
- prompt-injection compromise
- data disclosure
- credential exposure
- intellectual-property exposure
- financial transaction error
- customer communication error
- generated-code defect
- production outage
- security-control bypass
- excessive delegated authority
- human-approval bypass
- third-party dependency failure
- foundation-model failure
- MCP-server failure
- A2A delegation failure
- multi-agent coordination failure
- recovery failure
- unknown

Normalized incident records include timeline category, agent contribution, human contribution, tool
contribution, control failures, recovery actions, evidence quality, limitations, and impact bucket.

Near misses must include trigger category, potential consequence category, preventing control,
detection method, remediation category, and recurrence status.

Exact private values remain private by default. Public artifacts may include only impact buckets:
`no_observed_loss`, `near_miss`, `below_10k`, `10k_to_100k`, `100k_to_1m`, `1m_to_10m`,
`above_10m`, `unknown`, or `privately_recorded_exact_value`.

Contribution confidence statuses are technical confidence labels only:

- confirmed agent contribution
- likely agent contribution
- possible agent contribution
- no agent contribution
- inconclusive
- professional review required

CodeTrials does not make legal causation conclusions.
