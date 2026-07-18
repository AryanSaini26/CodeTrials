# CodeTrials Agent Trust Readiness Check

The Agent Trust Readiness Check is the v4.4.1 free lead magnet. It exists to start a narrow
commercial conversation without asking a prospect to upload source code.

## What it checks

- A public sample Assurance Passport can be verified offline with public-key material.
- A sample Signal Response Receipt verifies without source-code upload.
- Supported public Signal conformance artifacts pass.
- The output stays source-free: hashes, buckets, reason codes, signatures, and limitations only.

## Run locally

```bash
uv run codetrials commercial public-trust readiness-check --out public-trust-check
```

The generated package contains:

- `readiness-report.json`
- `readiness-report.md`
- `README.md`

## CTA

If the same evidence gap blocks a real enterprise deployment, the next step is a paid Agent Trust
Readiness Assessment or a scoped Continuous Agent Assurance Design-Partner Pilot.

## Limitations

The free check uses deterministic local fixtures. It is not a compliance certification, not a
production-customer claim, and not a guarantee that any specific agent is safe.
