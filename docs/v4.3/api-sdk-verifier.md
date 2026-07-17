# v4.3 API, SDKs, and standalone verifier

## Exchange v2 API (Ticket 041)

`register_exchange_v2_api` adds `/api/exchange/v2/*` alongside the preserved v1 surface: `health`,
`issuer`, `passports/verify`, `receipts/verify`, `admission/evaluate`, `pilot/status`, `metrics`.
Requests reject raw/private keys before processing; responses pass the source-free guard. The API and
CLI call the same underlying services (no separate policy implementation).

## SDKs (Tickets 042-043)

- **Python:** `ExchangeV2Client` (local `repo_root` or HTTP `base_url`) plus named views
  `IssuerClient`, `PassportClient`, `ReceiptClient`, `AdmissionClient`, `PilotClient`. Local mode
  verifies passports/receipts in-process with a public key; HTTP mode calls the API.
- **TypeScript:** `ExchangeV2Client` calls the `/api/exchange/v2/*` API. Signature verification is
  performed server-side (browser-safe boundary); local Ed25519 verification lives in the Python CLI
  and `codetrials-verify`.

## Standalone verifier (Ticket 044)

`codetrials-verify <artifact> --public-key <hex>` recognizes Envelope v2 artifacts (passport,
receipt, revocation, evidence-manifest) and verifies them **offline** with the issuer's public key
only — no server, no checkout, no signing secret. Without a public key the artifact is recognized but
reported unverified; a wrong key or tampered artifact fails. Legacy verification remains available.

## Pilot UI (Ticket 045)

A single focused `/exchange/pilot` page renders the bilateral flow, admission decisions, the attack
suite, and observed-vs-target performance, reusing the existing design system. It renders only
source-free fixture data, labels `local_demo`, and never shows private artifact bodies or fake
customer logos.
