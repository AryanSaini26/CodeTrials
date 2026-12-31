# Does this dependency change the output?

[Public run with both jobs](https://github.com/AryanSaini26/CodeTrials/actions/runs/53045848003) · [Workflow source](../../.github/workflows/dependency-trials.yml) · [Use your own two reports](../../action/junit/)

CodeTrials ran these paired checks in its own repository on Linux with Python 3.12. The inputs are two real third-party dependency PRs. Neither project needs to install this tool or approve the findings. The links below preserve the exact aggregate JSON emitted by the jobs, including both Git revisions and digests of the sorted test identities.

| Upstream change | Same tests on each revision | Outcome | Evidence |
| --- | ---: | --- | --- |
| [Black #5819](https://github.com/psf/black/pull/5819) · wcwidth 0.2.14 → 0.9.6 | 697 selected Black tests | All passed after each regeneration | [Job](https://github.com/AryanSaini26/CodeTrials/actions/runs/53045848003/job/164256156035) · [JSON](black.json) |
| [pytest-asyncio #1676](https://github.com/pytest-dev/pytest-asyncio/pull/1676) · Hypothesis 6.177.0 → 6.177.3 | 290 collected tests | The same 287 passed and three skipped, including five passes in Hypothesis tests | [Job](https://github.com/AryanSaini26/CodeTrials/actions/runs/53045848003/job/164256156404) · [JSON](asyncio.json) |

## The pin and the generated table are separate changes

Black checks in its Unicode width table. The PR changes a development dependency. It leaves the current table alone. The [release checklist](https://github.com/psf/black/blob/3fd1330544a23d1b4d5e51f5e62a307dd9639db9/docs/contributing/release_process.md#L73) calls for regenerating it for a major release.

[Six extra checks](flag_probe.py) compare two ASCII letters and a Canadian flag next to strings of length 58, 59 and 60. These boundary cases were chosen after observing the difference. They measure a specific behavior and give no estimate of how often it occurs in the wild.

| Configuration | Original one-line outputs retained | Black columns for 60 x's and 🇨🇦 | wcwidth.wcswidth | Output lines |
| --- | ---: | ---: | ---: | ---: |
| Old pin, reproduced table | 6/6 | 88 | 88 | 1 |
| New pin, unchanged table | 6/6 | 88 | 88 | 1 |
| New pin, regenerated table | 4/6 | 90 | 88 | 3 |

The new table counts two regional indicators separately. The two longer flag inputs now wrap. The ASCII controls still fit. Whether to keep the old formatting is a style decision. [Minimal example in the upstream discussion](https://github.com/psf/black/pull/5819#issuecomment-8266588911).

**Why is the workflow green?** The CLI returned exit status 1 for the regenerated probes. This reproduction requires exactly those two lost passes and verifies that advisory mode also reports them. Unexpected losses, an incomplete suite, changed test IDs or a missing effect fail the reproduction. The 697 Black tests are a subset across four modules. None of the six extra inputs are counted as Black tests.

## Reproduce both comparisons

Use a clean Linux environment with Git, Python 3.12, uv and network access. The script installs and runs third-party software at fixed commits. Inspect the sources first and run in a disposable environment without credentials. Do not run unreviewed revisions on a privileged runner.

```sh
# From a checkout of CodeTrials
uv run --frozen --no-dev python examples/dependencies/replay.py black --extended --out black-result.json
uv run --frozen --no-dev python examples/dependencies/replay.py asyncio --out asyncio-result.json
diff -u examples/dependencies/black.json black-result.json
diff -u examples/dependencies/asyncio.json asyncio-result.json
```

The script checks each parent and changed path, uses paired worktrees, compares installed package versions and rejects extra dependency changes. Black uses the PR's generator group, an editable install with shared [constraints](black-constraints.txt) and a fixed local build version. The old generator must reproduce the original file byte for byte. pytest-asyncio uses its frozen test group and a non-editable install. Toolchains, runner images and package availability can still change.

Without `--extended` the Black run selects 430 tests and its result will differ. Supply `--reports fresh-directory` to retain private JUnit reports locally. The public jobs only upload counts and digests. A failed test may still print diagnostics in a log. The workflow is for these public inputs only.

## Run it independently

Fork the repository, review the workflow, enable Actions in your fork and run **Downstream dependency trials** from the Actions tab. Compare the job summaries and aggregate files with the two JSON files above. If you tried it, [report a match, mismatch or setup failure](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md). An optional link to a public run helps distinguish a reproduction from a run on another project. Keep private reports and test names local.
