# Migrating from v4.7 to v4.8

v4.8 does not change v4.7 underwriting artifacts, records, data-network controls, or source-free
privacy constraints. It adds a separate local `.codetrials/attestation/` workspace and optional
runtime bindings to existing Passport and Action Permit flows.

Existing permits and Passports remain compatible. A relying-party policy opts into runtime binding;
when enabled, unavailable or invalid evidence fails closed rather than silently weakening existing
authorization checks.
