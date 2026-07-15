# CodeTrials Paid Pilot Appliance (self-hosted)

A source-free, self-hosted Docker Compose pilot package. Run CodeTrials in your own environment; no
hosted SaaS, no data leaves your infrastructure, and every artifact is source-free.

## Quick start

```bash
cp .env.example .env      # fill in env variable NAMES/paths — never commit secret values
./scripts/pilot-doctor.sh # check prerequisites
./scripts/pilot-up.sh     # start (dry-run by default; pass --confirm to actually run)
./scripts/pilot-logs.sh
./scripts/pilot-down.sh
```

## Boundaries

- No secrets are embedded in `compose.yaml`; values come from `.env` (names only).
- Lifecycle scripts wrap `codetrials pilot-appliance start|stop|logs|reset`, which are dry-run by
  default and confirm-gated. No Docker daemon calls happen in CodeTrials' tests.
- The `codetrials-artifacts` volume keeps all artifacts local.
- See `security-review/README.md` for the buyer security review package.
