# GitLab and Bitbucket Firewall Adapters

CodeTrials includes fixture-driven adapter support for GitLab merge requests and
Bitbucket pull requests. These adapters share the same local PR Firewall engine
used by GitHub.

Install plans are dry-run and do not call provider APIs:

```bash
codetrials firewall install gitlab --project group/project
codetrials firewall install bitbucket --repo workspace/repo
```

Evaluate captured or fixture diffs:

```bash
codetrials firewall evaluate-merge-request \
  --project fixture/gitlab \
  --mr 1

codetrials firewall evaluate-pull-request \
  --repo fixture/bitbucket \
  --pr 1
```

For non-fixture projects, provide `--diff-file` today. Live API-backed fetching
is intentionally deferred; missing `GITLAB_TOKEN` or `BITBUCKET_TOKEN` produces
a friendly error explaining that local diff evaluation is currently supported.
