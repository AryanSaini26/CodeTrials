# Verification Badges and Local Registry

CodeTrials can generate portable verification badges and local registry records
for Agent Change Verification artifacts.

## Standard badge

```bash
codetrials standard badge latest --out badge.svg
codetrials standard badge verify badge.svg
```

The SVG includes embedded CodeTrials metadata:

- suite/report ID;
- verification token;
- suite status and score.

Verification recomputes the token from local suite history.

## Registry publish

Dry-run is the safe default:

```bash
codetrials registry publish latest --dry-run
```

Write a local private registry record:

```bash
codetrials registry publish latest --no-dry-run
```

Verify it:

```bash
codetrials registry verify acv-<suite-run-id>
```

Registry records live under `.codetrials/registry/` and contain only public-safe
metadata: package ID, visibility, status, category labels, creation time,
ACV-package hash, and optional public report URL.

Public registry records require an explicit `--public-report-url`; private is
the default.
