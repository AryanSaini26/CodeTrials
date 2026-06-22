# Running CodeTrials in GitHub Actions

Copy [`examples/github-actions/codetrials.yml`](../examples/github-actions/codetrials.yml)
to `.github/workflows/codetrials.yml` in the repository being evaluated.

The workflow installs the locked Python environment, runs the deterministic comparison suite,
and uploads `.codetrials/runs` with `actions/upload-artifact@v4` even when the evaluation fails.
That `if: always()` is important: a failed or blocked agent should fail the CI gate without hiding
the evidence needed to understand why.

The included multi-agent suite intentionally returns a nonzero exit status because it contains
bad and unsafe agents. For a production gate, select only approved agents with repeated `--agent`
options or accept that the job should remain red until every evaluated agent passes.

CodeTrials does not require GitHub tokens or write permissions for local evaluation and artifact
upload. Provider CLIs may require their own secrets; pass only the minimum required environment
and follow each provider's CI security guidance.
