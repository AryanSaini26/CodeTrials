# AppSec Digital Twin — Demo Script

A reviewer-ready walkthrough of building a digital twin and safely validating an IDOR finding.
Generate a polished pack from real local output with
`codetrials appsec-twin demo-pack --scenario idor --out appsec-twin-demo/`.

## 3-minute version

1. **(0:00) Generate a vulnerable demo repo.**
   `codetrials appsec-twin demo-repo create --template fastapi-idor --out app/`
2. **(0:30) Build the twin.** `codetrials appsec-twin discover` then `compose` — routes and
   authorization boundaries are reconstructed from source into a local-sim twin.
3. **(1:10) Run a validation campaign.** `codetrials validation run --category idor` — the lab
   reproduces the missing ownership check against the twin only.
4. **(2:00) Show the exploit graph and validated path.**
   `codetrials validation exploit-graph latest --out graph.dot`
5. **(2:30) Verify the proof and build a regression pack.**
   `codetrials validation proof latest --out proof.json && codetrials validation proof verify
   proof.json` then `codetrials validation regression create latest`.

## 10-minute version

Walk the dashboard at `/app/appsec-twin`: surface, auth boundaries, campaigns, runs, the
exploit graph for the run, signed proofs, regression packs, and metrics. Then show the PR gate
blocking a security-weakening change, and verify the signed validation proof offline.

## What to emphasize

- The twin is a **local simulation**; no real or third-party target is ever touched.
- A finding is labeled exploitable **only** after a safe local reproduction; otherwise it is
  `EXPLOITABILITY_NOT_REPRODUCED`.
- Every public artifact carries only categories, hashes, buckets, decisions, and reason codes.
- The validation proof verifies fully offline.
