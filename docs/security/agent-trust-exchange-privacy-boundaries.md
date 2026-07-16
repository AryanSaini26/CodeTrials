# Agent Trust Exchange — privacy & security boundaries

The Agent Trust Exchange is **source-free**. This document states the boundaries that every exchange
artifact and API response must respect, and how they are enforced.

## What public artifacts may contain

Categories, buckets, hashes, reason codes, signatures, and short-lived timestamps only. Concretely:
capability categories, protected-surface names, posture buckets, freshness buckets, delegation-depth
buckets, trust tiers, decision outcomes, and subject/issuer/audience **hashes**.

## What they must never contain

Raw prompts, completions, tool arguments, tool output, source code, diffs, raw traces, logs,
terminal output, raw credentials or tokens (OIDC/JWT/SPIFFE/DID material), private keys, client
secrets, webhook URLs, real names, emails, usernames, organization/repository/branch names,
hostnames, URLs, cloud account IDs, IAM principals, or file paths.

Enforcement lives in [`privacy.py`](../../src/codetrials/exchange/privacy.py):

- `find_raw_exchange_keys` rejects raw/private **keys** (e.g. `raw_credential`, `access_token`,
  `spiffe_id`, `did`, `repo_name`, `email`).
- `FORBIDDEN_SUBSTRINGS` rejects credential/secret **values** (e.g. `eyj` JWT prefix, `spiffe://`,
  `ghp_`, `-----begin `, `bearer ey`).
- `FAKE_CLAIM_SUBSTRINGS` rejects unsupported **claims** (e.g. "safe agent score", "guarantees
  security", "certified compliant", "trusted by").
- `_DESTINATION_PATTERNS` rejects raw destinations (`https://`, `spiffe://`, `did:web:`, AWS ARNs,
  `AKIA…`).
- `assert_exchange_public_artifact` runs all of the above plus the shared secret scanner before any
  artifact is persisted or served; `check_public_artifact_tree` scans a whole output tree.

## Credentials are verified, never stored

Adapters accept an already-parsed **presented credential** (a source-free claim summary), never a
raw token. Fixture/CodeTrials credentials are HMAC-signature-verified with the shared helpers;
external formats (OIDC/JWT/SPIFFE/DID) **delegate** signature verification and are labelled honestly
(`external_signature_delegated`). The exchange never mints, stores, or forwards a raw credential.

## Fail-closed guarantees

- Protected actions require a valid Assurance Passport; the default relying-party decision is
  `deny`, and a policy whose default is `allow` is rejected.
- Admission narrows only: no gate can widen a decision.
- Short-Lived Action Permits are single-use and minutes-long; a missing permit at a protected
  surface is a bypass.
- Posture degradation revokes outstanding permits when posture drops below the allow threshold.

## No live calls, no daemons, no system changes

No exchange operation issues a real credential, makes a live external network call, changes a
customer system, or runs a background daemon. Config forbids background daemons and live issuer
registration. Tests never make live external calls.
