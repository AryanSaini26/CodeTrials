# v4.5 evidence graph

The TrustOps evidence graph links requirement IDs to evidence categories and content hashes. It does
not duplicate raw evidence. Each edge records source system, freshness bucket, verification result,
limitations, and conflict status.

Freshness and conflicts are conservative:

- stale evidence worsens answer support;
- conflicting evidence worsens answer support;
- invalid signatures block verification;
- absent evidence produces `unsupported`.

