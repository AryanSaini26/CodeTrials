# Run CodeTrials in another repository

The composite Action installs its own locked environment and accepts files from your checkout. Pin the tested `action` subdirectory to its full revision. The consumer needs no Python project, package installation or model key for a comparison.

```yaml
name: Compare repair outcomes
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: AryanSaini26/CodeTrials/action@6c315437097a9b8f7e460f1e41dc8123a32e8e6d
        with:
          baseline: results/before.json
          candidate: results/after.json
```

Use [paired JSON](../examples/review/) to compare matching task sets without running proposed code. The Action writes a table to the job summary. Each invocation produces `verdict` and `run_id` outputs. A setup error can leave the ID unavailable.

| Verdict | Meaning | Job |
|---|---|---|
| pass | No observed regression or incomplete evidence, or all suite attempts passed | Continues |
| warn | A recorded decision is absent or incomplete without a confirmed regression | Continues |
| block | Previously passing task now fails, or a suite attempt fails or is blocked | Fails |
| error | Input, setup or execution error | Fails |

When using a revision that includes manifest support, add `manifest: results/manifest.json` alongside the two result paths. The example above pins an earlier revision. Fetch your [task list](../examples/review/manifest.json) from a trusted revision independent of the proposed results. An invalid task set produces `error`, even if both runs omit the same task. The summary counts repositories with a net loss. The verdict rules above still apply, so a lost pass caused only by missing evidence produces a warning. Use the [CLI gates](../CLI_REFERENCE.md#pin-the-evaluation-set) for stricter policies.

For trusted workloads, replace both JSON inputs with `suite: path/to/suite.yaml`. CodeTrials executes the configured commands. Optional inputs are `attempts` (default 3), `parallel` (default 1, up to 64) and `sandbox` (defaults to the suite setting). Use a clean checkout, ignore `.codetrials/`, and declare the suite's dependencies. A [minimal example](../examples/action/suite.yaml) expects a committed answer.txt containing 0 in the same directory. The [CI consumer job](../.github/workflows/ci.yml) creates this separate repository from scratch.

The previous `policy`, `comment` and `upload-artifacts` flags are retired. The Action preserves the suite's verdict, produces a job summary without writing PR comments, and leaves suite reports in the current run directory. Upload selected reports explicitly if needed.
