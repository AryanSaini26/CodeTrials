# Bilateral two-organization pilot lab

The proof that v4.3 works: a vendor and an enterprise operate as **separate trust domains with no
shared signing secret** (`exchange/bilateral.py`).

## Two organizations (Tickets 031-032)

- **VendorOrg** holds a private Ed25519 seed, publishes only public issuer metadata, and mints
  Assurance Passports. It never sees enterprise private material.
- **EnterpriseOrg** holds its own signing key (for receipts/permits), imports the vendor's *public*
  key into a Trust Bundle, and runs its own policy. It never sees the vendor's private seed and can
  independently refuse a vendor-approved agent. The vendor cannot mint an enterprise permit.

## End-to-end trusted demo (Ticket 033)

`run_bilateral_demo` runs: build vendor → publish public metadata → mint passport → build enterprise
→ import metadata → MCP read-only admission → issue + consume permit → GitHub PR-write admission →
independently verify the passport and receipt with public material only. `no_shared_signing_secret`
is asserted (`vendor.key_id() != enterprise.key_id()`). Deterministic and offline.

```console
codetrials exchange bilateral-demo run --scenario trusted
codetrials exchange attack-suite-v43
codetrials exchange performance   # observed vs. target, separately
codetrials exchange reliability
codetrials exchange recovery
```

## Attack suite (Ticket 034)

`run_attack_suite` runs adversarial scenarios that must every one fail closed: spoofed vendor key,
unknown issuer, revoked issuer/key, passport signature tamper, evidence-manifest tamper, expired
passport, authority excessive depth/expansion, action-profile-not-in-passport, posture-degradation
revoke, permit replay, receipt-used-as-permit, and algorithm substitution. Outputs are safe
fixtures; no working exploit against a real system is included.

## Performance / reliability / recovery (Ticket 035)

Reports label **targets separately from observed values** and never fabricate metrics. The vendored
pure-Python Ed25519 is not fast (observed verify p95 is well above the 50 ms engineering target) —
this is reported honestly; a hardened backend can be swapped behind the signing-provider interface.
Reliability checks determinism, single-use enforcement, and no permissive fallback; recovery checks
the replay ledger survives a simulated restart.
