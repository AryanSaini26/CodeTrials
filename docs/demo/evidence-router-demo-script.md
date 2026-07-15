# Evidence Router demo script

A source-free, `local_demo` walkthrough. It makes no external calls and stores no private data.

## 3-minute demo

```
uv run codetrials evidence-router init --out .codetrials/evidence-router/latest
uv run codetrials evidence-router finding ingest-fixture \
  --from fixtures/evidence_router/findings/control-tower-critical.json \
  --out .codetrials/evidence-router/latest/finding.json
uv run codetrials evidence-router finding normalize \
  --from .codetrials/evidence-router/latest/finding.json \
  --out .codetrials/evidence-router/latest/normalized-finding.json
uv run codetrials evidence-router evidence link --out .codetrials/evidence-router/latest/routing-evidence.json
uv run codetrials evidence-router route decide --profile slack-security \
  --out .codetrials/evidence-router/latest/routing-decision.json
uv run codetrials evidence-router preview slack --profile security-team \
  --out .codetrials/evidence-router/latest/slack-alert-preview.json
uv run codetrials evidence-router export-proof latest \
  --out .codetrials/evidence-router/latest/export-proof.json
uv run codetrials evidence-router export-proof verify .codetrials/evidence-router/latest/export-proof.json
```

## 10-minute demo

Walk the full pipeline: finding → evidence → OCSF/ECS normalization →
Slack/Jira/Linear/GitHub/PagerDuty/Splunk/Elastic/Datadog/webhook previews → signed export proof →
bundle → report → integration health. Show the Integration Center at `/integrations`.

Show that every export is preview-first and dry-run/confirm-gated, and that the privacy guard rejects
raw destinations, tokens, and fake claims.

## Guarantees

- Source-free: categories, buckets, and hashes only.
- `local_demo` labels are visible on every artifact and page.
- No external calls; the demo is fully deterministic and offline.
- No fake customers, revenue, production, or compliance claims.

The demo pack (`codetrials evidence-router demo-pack`) writes every artifact plus 3-minute and
10-minute scripts and a screenshot checklist.
