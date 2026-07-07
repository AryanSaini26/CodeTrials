# ADR SOC/SIEM exports

`src/codetrials/adr/export.py` renders an ADR alert in common security formats so findings flow into
your SOC/SIEM.

## Formats

```bash
codetrials adr export alert latest --format generic-json --out adr-alert.json
codetrials adr export alert latest --format splunk-hec   --out splunk-alert.json
codetrials adr export alert latest --format elastic      --out elastic-alert.json
codetrials adr export alert latest --format sigma        --out adr-rule.sigma.yaml
codetrials adr export alert latest --format markdown     --out adr-alert.md
```

- **generic-json** — the raw ADR alert object.
- **splunk-hec** — a `{ sourcetype, source, event }` envelope shaped for Splunk HTTP Event
  Collector.
- **elastic** — an ECS-flavored document (`event.kind`, `event.module`, `event.category`).
- **sigma** — a Sigma-style detection rule (title, logsource, detection, level, tags).
- **markdown** — a human-readable summary table.

## Export boundary

Exports carry only categories, buckets, hashes, reason codes, and signatures. They never contain raw
logs, payloads, prompts, file paths, repo names, usernames, emails, or secret values. Every export
passes the forbidden-key check, and demo alerts are labeled `local_demo`.
