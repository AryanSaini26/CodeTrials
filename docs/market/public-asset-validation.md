# Public Asset Validation

CodeTrials validates public launch artifacts before they are used in demos or market reports.

Public asset validation checks launch material for private data and unsupported public claims.

Run it:

```bash
codetrials market validate-public-assets --path site --out public-asset-validation.json
codetrials market validate-public-assets explain public-asset-validation.json
```

## Checked categories

- Emails, URLs, IP addresses, and private placeholders.
- Secret-like values.
- Unsupported customer, testimonial, commercial-outcome, production-adoption, compliance, or proof
  claims.
- Missing local_demo/sample labels.

## How to pass

Use source-free language, category labels, buckets, hashes, proof status, and local paths. Keep
private buyer details, source artifacts, raw telemetry, and secrets outside public assets.
