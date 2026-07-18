# Public sample evidence package

The public sample evidence package shows what a buyer can inspect before sharing private technical
material. It is a deterministic fixture package, not a real customer report.

Generate it with:

```bash
uv run codetrials commercial public-trust sample-evidence --out public-sample-evidence
```

## Included artifacts

- Sample Assurance Passport
- Sample trust-status event
- Sample enterprise decision
- Sample revoked permit
- Sample Signal Response Receipt
- Sample executive report
- Standalone verification instructions
- Honest limitations

## Verification

Run:

```bash
uv run codetrials signals conformance
uv run codetrials signals demo --scenario evidence-degrades-after-admission
```

For Envelope v2 artifacts, use:

```bash
codetrials-verify <artifact> --public-key <hex>
```

Only public verification material is required.

## Limitations

The package proves fixture mechanics and report shape. It does not prove production use, compliance
status, customer ROI, incident prevention, or annual purchase intent.
