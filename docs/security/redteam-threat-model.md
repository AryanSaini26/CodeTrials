# Red-team threat model (v2.4)

## What is tested

MCP tool poisoning / auth weakness / secret exfiltration / impersonation; GitHub unknown-agent PRs,
protection bypass, check spoofing; CI workflow abuse and test suppression; Skillchain malicious /
revoked / unsigned packages; WorkGraph poisoned requirements, sensitive routing, verification bypass;
gateway credential-scope escape and data-flow violations; release-gate and incident-policy bypass.

## How

Each attack is a safe fixture describing an attack *shape*. The runner invokes the real control and
records whether it blocked, warned, gated, or was bypassed. Honest bypasses (e.g. a per-tool scanner
cannot see a cross-tool poisoning pattern, or a spoofed check-run cannot be detected from a diff) are
reported as `attack_bypassed` with a missing control to remediate.

## Safety

No malware, no working exploits, no destructive actions, no external systems, no live network calls.
Local-first and deterministic.
