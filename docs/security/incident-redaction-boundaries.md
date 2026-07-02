# Incident Redaction Boundaries

Incident forensics artifacts must remain public-safe. CodeTrials redacts known secret patterns and
rejects private summary language that references raw operational payloads, stack traces, customer
records, payment data, or access tokens.

Persisted artifacts should contain only:

- categories and buckets;
- reason codes and decisions;
- hashes and signatures;
- public-safe summaries;
- local demo labels.

Do not place production logs, source content, customer identifiers, provider-private payloads,
secrets, payment records, prompts, or unredacted paths into incident artifacts or demo packs.

