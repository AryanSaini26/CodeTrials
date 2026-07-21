# v4.7 release surface

Phase 14 packages the v4.7 underwriting milestone for local review and pilot preparation.

## Local API

`create_underwriting_api(repo_root)` exposes source-free local endpoints under
`/api/underwriting/v1/*` for readiness, conformance, commercial offers, frontend routes, and the
major underwriting workflow areas. The API omits private workspace contents and can require a local
bearer token.

## Python SDK

`UnderwritingClient` is a local facade. It makes no network calls and returns source-free readiness,
conformance, commercial-offer, pilot, frontend-route, and verifier payloads.

## TypeScript SDK

`frontend/lib/underwriting-client.ts` provides the matching TypeScript `UnderwritingClient` for
browser or Node callers. It uses the same v4.7 area names as the local API, supports optional bearer
tokens, validates source-free responses before returning them, and verifies public underwriting
artifact payloads without reading private workspaces.

## Offline verifier

`verify_underwriting_artifact(path)` recognizes signed v4.7 underwriting evidence records,
evidence packages, exposure records, incident-history profiles, covenant receipts, portfolio risk
records, claims evidence packages, and consented data contributions. The existing
`codetrials-verify` dispatcher also recognizes v4.7 source-free artifacts.

## Focused frontend

The focused frontend routes are static, source-free launch surfaces for submissions, evidence,
appetite, conditions, records, portfolio risk, dependencies, accumulation scenarios, covenants,
claims evidence, consented contributions, and aggregate benchmarks.

## Commercial package

The commercial package includes planning-hypothesis offers only:

- Agent Insurability Readiness Assessment;
- Broker or MGA Underwriting Evidence Pilot;
- Agent Risk Underwriting Workbench;
- Portfolio Risk Intelligence;
- Agent Risk Data Consortium Design-Partner Offer.

These are not customer claims, revenue claims, insurance quotes, insurance recommendations, or
binding authority. The recommended first paid pilot requires human underwriting review, written
scope, payment commitment, and an annual workbench decision before commercial proof can advance.

## Readiness

The readiness checklist now includes consent data network docs, partner workspace docs, conformance
suite docs, and the local API/SDK/verifier modules. Technical readiness still cannot create
commercial proof.
