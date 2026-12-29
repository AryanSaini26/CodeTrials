# Compare two fixes

The [comparison viewer](https://aryansaini.dev/codetrials/compare/) accepts pasted outcomes and local CLI reports. [compare-fixes](examples/compare/) finds the first divergent field, checks dated review guidance and replays missing approved inputs through trusted Python adapters. Save a private test after choosing an expectation. The Sentence Transformers and pytest examples are source-based. The synthetic cart includes a measured replay.

# Check an agent tool

Compare direct controls, admission, approved and restored arguments, invocation counts and returned outcomes using `agent-check`. Export a private pytest reproducer or inspect redacted results in the [interactive viewer](https://aryansaini.dev/agent-check/). [Recorded SDK comparisons](benchmarks/agent-check/) cover OpenAI Agents and FastMCP, plus a same-version Stratum search control.

# Rehearse a rollback

[`rollback`](CLI_REFERENCE.md#check-a-rollback) compares decisions across independently launched local Python releases. It checks same-version controls, direct reads and re-saves, verifies optional package pins, repeats observations in fresh processes and can export a reduced fixture with a pytest test. [Recorded checks](benchmarks/rollback/) include two pairs of real SDK releases and a separate controlled comparison.

# Gate selector changes by group

[`freeze-rollout` and `review-rollout`](CLI_REFERENCE.md#review-a-selector-rollout) pin job matrices before execution and recheck raw evidence for every planned change. Separate gates protect affected changes and individual test warnings. [Replay the study](examples/jobs/rollout.md) to see a group fail the recall target even when the pooled result clears it.

# Compare test shortlists on one patch

[`compare-selectors`](CLI_REFERENCE.md#compare-two-shortlists) rechecks the baseline and two candidate job sets. It reports which new failures each shortlist catches, flags unstable observations and can block a lost detection even at equal recall. A [checkout example](examples/jobs/review_selectors.py) reproduces the tradeoff.

# Distinguish existing failures from candidate regressions

[`compare-jobs`](CLI_REFERENCE.md#compare-two-verified-runs) verifies two raw job directories and reports new failures, unresolved baseline failures, lost clean passes and early misses. The [paired cart example](examples/jobs/paired.py) reproduces a missed regression at an unchanged final pass count. `verify-jobs` now requires all scheduled attempts before labeling a test recovered.

# Verify planned pytest jobs

Added [test selection and job verification](examples/jobs/) for Stratum plans. CodeTrials now checks each shard, attempt, artifact and observed pytest phase against a predeclared matrix. The full run stays independent and a later pass preserves an earlier failure.

# Compare existing JUnit reports

[`review-junit`](CLI_REFERENCE.md#compare-junit-reports) checks paired test results offline, separating assertion failures, errors, retries, skips and test-set changes. Optional gates can protect existing clean passes even when the final pass count rises.

# Paired comparisons by repository

The CLI and composite Action can check both result files against an independent task manifest. The CLI adds repository-level counts, paired evidence coverage and optional gates for repository losses and unscored tasks. [Ten comparisons](benchmarks/agents/PAIRS.md) reproduce the effect of missing decisions and repository weighting on published submissions.

# Test evidence and matched trials

Added advisory test attribution, matched success estimates and estimated cost per distinct verified task. Partial price data no longer earns a cost ranking. The composite Action now accepts an explicit suite or two recorded result files and writes a job summary. Replace the old comment, policy and artifact flags using the [Action guide](action/).

# Evaluator cleanup

Added offline evidence reconciliation for independent agent submissions. The active package and source CLI now expose the same commands. See [migration instructions](ARCHIVE.md) for the historical research catalog.

[Full pre-split changelog](https://github.com/AryanSaini26/CodeTrials/blob/f7700eeb68d11e1ac3bb5eea20e344957500e40a/CHANGELOG.md)
