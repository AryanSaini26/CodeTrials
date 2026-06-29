# Network egress broker

Controls network requests during agent execution.

- **Default** is deny.
- **Categories**: `package_registry | github | unknown_external | internal | blocked`.
- Package-registry egress is allowed only when policy permits; unknown external
  destinations are blocked (strict modes) or approval-gated (relaxed modes).
- Payloads are never stored; destinations are categorized and hashed; out-bytes are
  bucketed.
- Egress attempts are included in the kernel proof.

CLI: `kernel egress latest`, `kernel egress explain <id>`, `kernel egress policy explain`.
