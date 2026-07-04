# Skillchain sandbox validation

`sandbox validate <pkg> --mode fixture` validates a package safely and deterministically **offline**,
combining scan + conformance + permission signals with the same guardrail posture that Runtime,
Kernel, and Context Firewall would enforce. It returns `package_sandbox_passed` or
`package_sandbox_failed` with `monitor_signals` buckets (`scan_blocked`, `nonconformant`,
`critical_permission`, or `clean`).

`--mode local --confirm` is available for a confirm-gated local run; without `--confirm` it refuses.
A package with a failed scan, nonconformant structure, or a critical permission fails validation; a
clean package passes. Output carries statuses and signal buckets only.
