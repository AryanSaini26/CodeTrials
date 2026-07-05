# Gateway data-flow control

Data-flow control (`dataflow.analyze_dataflow`) tracks labeled data moving to destination tool
categories across a trace and enforces flow rules per edge:

| From label | Destination | Decision |
| --- | --- | --- |
| `secret_like` / `credential_like` | network-capable | `gateway_dataflow_blocked` |
| `customer_sensitive` | network / unknown / mcp | `gateway_dataflow_blocked` |
| `source_sensitive` | external (network/cloud/unknown) | `gateway_require_approval` |
| `production_sensitive` / `payment_sensitive` | network-capable | `gateway_require_approval` |
| `unknown_sensitive` | network-capable | `gateway_require_approval` (conservative) |

The overall decision is the most restrictive edge. Output carries labels, destination categories,
per-edge decisions, and reason codes — never raw data. The same rules run inline in the policy engine
for a single call.
