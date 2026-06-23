# Running CodeTrials in GitHub Actions

Generate the canonical workflow directly:

```bash
uv run codetrials init github-actions
```

The command defaults to `.github/workflows/codetrials.yml`, refuses to replace an existing file,
and accepts `--force` only when replacement is intentional. The generated content is identical to
the checked-in example below.

Copy [`examples/github-actions/codetrials.yml`](../examples/github-actions/codetrials.yml)
to `.github/workflows/codetrials.yml` in the repository being evaluated.

The workflow uses read-only repository permissions, installs the locked Python environment, runs
three traced attempts, generates PR-ready Markdown, and uploads reports even when evaluation fails.
The evaluation step is temporarily allowed to continue so evidence can be generated; a final gate
step restores its failure outcome after the unconditional upload.

The included multi-agent suite intentionally returns a nonzero exit status because it contains
bad and unsafe agents. For a production gate, select only approved agents with repeated `--agent`
options or accept that the job should remain red until every evaluated agent passes.

CodeTrials does not require GitHub write permissions for local evaluation, Markdown generation, or
artifact upload. Provider CLIs may require their own secrets; pass only the minimum required
environment and follow each provider's CI security guidance.
