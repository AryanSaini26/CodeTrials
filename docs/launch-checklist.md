# Launch checklist

Run before showing CodeTrials to users or announcing.

## Automated

```bash
uv run ruff check .
uv run pyright
uv run pytest
uv run codetrials release check
uv run codetrials self-test
uv run codetrials doctor
```

`codetrials release check` validates: redaction safety, the demo flow, the
GitHub Action sample, the self-hosted compose config, the example suite, the
README CTA, and self-test health.

## Manual

- [ ] `codetrials quickstart` reads well and the commands work.
- [ ] `codetrials demo run --scenario risky-pr && codetrials demo open` shows
      value in under a minute.
- [ ] `codetrials onboarding` scaffolds a working config on a sample repo.
- [ ] `codetrials cloud upload latest --dry-run` shows a redacted payload.
- [ ] `docker compose -f deploy/self-hosted/docker-compose.yml config` is valid.
- [ ] `codetrials github-app replay fixtures/pull_request.json` works.
- [ ] Private benchmark report renders and the anonymized export is clean.
- [ ] README quickstart is accurate and the private-benchmark CTA is present.
- [ ] CHANGELOG updated and version bumped.
- [ ] Security package (`codetrials security package`) reviewed.

## Definition of pilot-ready

A team can install CodeTrials, evaluate an agent-generated PR, receive a
trustworthy report, and understand whether the agent should be trusted.
