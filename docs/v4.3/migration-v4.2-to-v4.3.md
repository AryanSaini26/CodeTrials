# Migrating v4.2 → v4.3

v4.3 is additive. All v4.2 exchange artifacts, the `/api/exchange/v1/*` API, the v4.2 demo/attack
suite, and the HMAC signing path keep working.

## What changed

- **Signing:** v4.2 uses a shared HMAC secret. v4.3 adds public-key (Ed25519) signing behind a
  signing-provider interface (`exchange/signing.py`). HMAC remains for backward compatibility but is
  labelled *not independently verifiable*.
- **Envelope:** v4.3 introduces Envelope v2 (type-bound, `exchange/envelope.py`). Legacy inline-
  signature artifacts remain readable; new artifacts use the envelope.
- **Passport:** Passport v2 (`exchange/passport_v2.py`) is public-key-signed and evidence-bound.
  `passport_v2.migrate_v1()` adapts a legacy v1 passport into a v2-shaped reading marked
  `migrated_from: v1` / `provenance: migrated_local` — it is **not** silently re-signed; re-mint with
  a private key to sign it.
- **Admission/permits/receipts:** v2 modules (`admission_v2`, `permits_v2`, `receipts_v2`) supersede
  the v4.2 versions; the v4.2 modules remain for compatibility.

## Steps

1. Generate a development keypair: `codetrials exchange keys generate --development` (Phase 8) or use
   the bilateral fixtures.
2. Publish issuer metadata; import it into the enterprise Trust Bundle.
3. Re-mint passports with Passport v2, or migrate v1 passports for reading.
4. Author a Relying-Party Policy v2 and run admission via the v2 evaluator.
5. Verify with the upgraded standalone verifier (Phase 8).
