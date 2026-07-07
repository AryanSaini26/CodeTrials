# ADR threat model

ADR detects and responds to risky AI coding-agent behavior. This document states what ADR defends
against, what it explicitly does **not** do, and the safety boundaries.

## Threats in scope (detected, not exploited)

ADR detects — from telemetry — behavior consistent with:

- unknown/untrusted agents, scope violations, test/CI/scanner weakening;
- unattested/unsigned/poisoned/impersonated MCP tools, and quarantined-tool reuse;
- credential scope escape, credential reuse after revoke, and secret/credential-to-network flows;
- GitHub protection bypass, check spoofing, CODEOWNERS/required-check changes, CI/workflow abuse;
- revoked/unsigned/malicious skill use and SBOM tampering;
- WorkGraph approval/verification bypass and release-gate bypass;
- prior red-team attack similarity.

ADR describes these as **categories and signals**. It does not contain, generate, or document
working exploits, malware, or offensive step-by-step instructions.

## Hard non-goals

- No malware, no offensive exploit instructions.
- No real destructive actions; no auto-kill/quarantine/revoke without confirmation.
- No auto-modify of real GitHub repos; no auto-deploy.
- No live network calls in tests; no secrets in public artifacts.

## Safety boundaries

- **Confirm-gated mutation.** `adr respond` is dry-run by default; `--confirm` routes to existing
  actuators. Fixture mode never mutates real systems.
- **Privacy.** Every public artifact passes `find_forbidden_keys == []`.
- **Determinism.** Fixtures only; no external API or network in the test suite.
- **Honest scoring.** Buckets and confidence, never fake numeric precision.

## Trust and verification

Every ADR run produces a signed proof binding telemetry, sessions, detections, correlation,
incidents, score, timeline, response plan/result, and the evidence bundle. Tampering with any bound
artifact invalidates the signature.
