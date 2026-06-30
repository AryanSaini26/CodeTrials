# GitHub Release Assurance

CodeTrials renders GitHub-native release assurance artifacts from the gate result and release
plan, using only public-safe data.

## Artifacts

```bash
codetrials release-assurance pr-check latest --out release-check-run.json
codetrials release-assurance pr-comment latest --out release-comment.md
codetrials release-assurance deployment-check latest --out deployment-check.json
```

- **PR comment** (`pr-comment`): a markdown comment with the decision, why, required controls,
  release strategy, required monitor categories, rollback trigger, and the offline verification
  command. Carries a stable marker (`codetrials-release-assurance-comment:v1`).
- **Check run** (`pr-check`): a check-run payload whose conclusion is `success` for allowed /
  allowed-with-monitoring, `action_required` for requires-approval / hold, and `failure` for
  blocked.
- **Deployment check** (`deployment-check`): a payload with `deployment_allowed`, strategy,
  required monitors, and `rollback_required` — suitable as a deployment gate.

## API and SDK

Run the control plane as a service and drive it from CI:

```bash
codetrials release-assurance api --host 127.0.0.1 --port 8092
```

- `POST /api/release-assurance/v1/collect`
- `POST /api/release-assurance/v1/candidates/{id}/risk-profile`
- `POST /api/release-assurance/v1/candidates/{id}/plan`
- `POST /api/release-assurance/v1/candidates/{id}/gate`
- `POST /api/release-assurance/v1/candidates/{id}/attest`
- `POST /api/release-assurance/v1/attestations/{id}/verify`

Python: `from codetrials_release import ReleaseClient`. TypeScript:
`import { ReleaseClient } from "@codetrials/runtime"`.

## Safety

These artifacts only ever carry categories, decisions, reason codes, strategy, and hashes —
never source, paths, logs, or production identifiers. CodeTrials never auto-deploys. See
[release-redaction-boundaries.md](../security/release-redaction-boundaries.md).
