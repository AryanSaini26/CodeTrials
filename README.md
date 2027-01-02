# CodeTrials

**[Review a dependency upgrade →](https://aryansaini.dev/codetrials/upgrade-review/)** View a single JUnit XML report or compare two runs locally, copy a Markdown summary without test names or [install CodeTrials JUnit Diff from GitHub Marketplace](https://github.com/marketplace/actions/codetrials-junit-diff). No account or report upload.

CodeTrials checks whether a proposed change breaks behavior that already worked. Compare patch outcomes, recover missing tests and replay MCP releases against clients that keep an older tool list.

**[Try CodeTrials and Stratum together](integrations/copilot/)** on two test reports and a Python traceback. From a Git checkout, run `python3 -I -B -S integrations/copilot/verify.py` with Python 3.12+ and Git. The six fictional comparisons and one source lookup need no account or package installation. [See the proposed Copilot integration](https://github.com/github/awesome-copilot/issues/7741).

**[Try the merged HTTP Release Gate example](https://github.com/ppsudipta/HTTP-Release-Gate/tree/9a1aa7352a2f6f6381a873afc881a135db3e8817/examples/junit-inventory)**. Two checks still pass after a payment test is replaced by a help page test. The optional CodeTrials comparison flags the replacement, but misses a route change that preserves the name. [How to reproduce all three controls](integrations/copilot/#repeat-the-upstream-example).

**[Would you clear this upgrade?](https://github.com/AryanSaini26/CodeTrials/issues/51)** Try a real review in your browser, then reveal the result. [See the proposed dependency split](https://github.com/neul-labs/rpytest/pull/175#issuecomment-8310154885) and [the comparison run](https://github.com/AryanSaini26/CodeTrials/actions/runs/53317137070). The maintainer decides whether to take the change.

**[Try one dependency update in advisory mode](action/junit/)**. Already have before and after JUnit files? Compare them in one step, keep your existing checks required and [report a false alarm or decision](https://github.com/AryanSaini26/CodeTrials/issues/new?template=junit-pilot.md) without uploading XML. In a [public rpytest replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/53309815781), all 290 recorded outcomes matched, yet the runner failed. Passing the step outcome caught the discrepancy.

**[Did the test disappear or did it run and fail?](https://github.com/Devesh-Yadav10/SuiteSentry/pull/143)** SuiteSentry merged an optional comparison with CodeTrials. Its [maintainer ran it on the default branch](https://github.com/Devesh-Yadav10/SuiteSentry/pull/143#issuecomment-8299242007) and [verified three synthetic cases](https://github.com/Devesh-Yadav10/SuiteSentry/actions/runs/53250677491). Four added tests, four removed tests and one executed failure produced distinct results. [Try the same example](https://github.com/Devesh-Yadav10/SuiteSentry/tree/43937d27052751cca20201f6e9c41fed2c3d9ede/examples/codetrials) or [report a different outcome](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md). The workflow is manual and makes no release decision.

**[What changed in Black's wcwidth upgrade?](examples/dependencies/)** All 697 selected Black tests passed on both revisions. The pin alone preserved six extra examples. Regenerating the width table wrapped two flag examples. [Inspect the public CI jobs](https://github.com/AryanSaini26/CodeTrials/actions/runs/53045848003) or [compare two JUnit files in your own workflow](action/junit/).

**[Would the upgrade or the rollback break a test?](https://aryansaini.dev/validation/#codetrials)** Run `codetrials crossover aa.xml ab.xml ba.xml bb.xml` to compare both directions. Three more-itertools releases passed their own non-skipped tests. Changing only the installed release exposed up to 24 failing parent tests. Across nine runs, 6,111 outcomes matched both pytest events and junitparser. [Reproduce it or check your own XML](examples/junit/RELEASES.md).

**Start here** · [Compare two patches](https://aryansaini.dev/demo/codetrials/) · [Run locally](#try-it-locally) · [Inspect the evaluation](#what-happened-on-real-upstream-issues) · [CLI reference](CLI_REFERENCE.md)

For an MCP release, run this from a checkout with Python 3.12 and uv.

```sh
uv run --frozen --extra mcp codetrials check-release --session-history examples/rollout/cache.json
```

Look for `verdict: block` in the report. One saved catalog rejects the rollback. The `refresh_plans` section shows that a single refresh at the bridge covers the recorded rollback and that recovery needs none. The gate stays blocked until you control which sessions can remain open.

## Why did two healthy releases fail during a rollback?

[Refresh a cached client](https://aryansaini.dev/codetrials/rollout/?case=cache) · [Check a release locally or in CI](examples/rollout/CACHE.md)

The same Python function returns 16 on FastMCP 1.10.0 and 1.9.4. A client that saved the first tool list rejects the second reply. Replay nine combinations of captured outputs and cached catalogs, inspect a staged fix or open a redacted file from your own tool.

## Could a valid reply break an upgrade?

[Compare two tool lists](https://aryansaini.dev/codetrials/rollout/?case=bridge) · [Run the reply planner in CI](examples/rollout/#find-a-reply-that-breaks-a-release)

CodeTrials generates a reply with the fewest fields needed to expose a contract change. Try an alternative that both clients accept, then replay either fixture locally. Across 42 synthetic Python MCP transitions, generated replies exposed five rejections the original samples missed. The planner checks flat object contracts and flags unsupported schemas for review.

## What if a tool succeeds but its client rejects the reply?

A fake job queue received one entry in each of 200 in-memory Python MCP sessions. Moving the catalog refresh into a pending call led to 20 rejections in 40 runs. The other four schedules accepted all 160 replies. Change the timing or the required fields and inspect each event.

[Compare upgrades and rollbacks](https://aryansaini.dev/codetrials/rollout/?case=direction) · [Run the local CLI or GitHub Action](examples/rollout/#check-a-release)

The optional MCP check tests each sample reply in both release directions. In 210 controlled sessions, seven of 21 version pairs failed in one direction only during a mid-call refresh. Inspect the matching catalog against two protocol definitions and the installed parser. The check runs without an AI API or live server.

[Replay the measured sessions](https://aryansaini.dev/codetrials/rollout/) · [Check two local tool formats](examples/rollout/)

## Which test did a later fix leave out?

One more-itertools fix passed all 18 tests in its class. An earlier proposal contained a rewind check that raised `StopIteration` against that fix. Compare four historical revisions or use `codetrials recover-tests` with your own JUnit reports.

[Compare rewind results](https://aryansaini.dev/codetrials/rollout/?case=preserve) · [Review earlier tests locally](examples/rollout/#earlier-tests)

## Which fix does this behavior need?

A sketch reports 3.5 but a reader gets 0.5. In a local replay of Datadog sketches-go, one patch fixed decoding and the other preserved the distribution during scaling. Only their combination passed all 12 inputs. Inspect the first difference on each branch and take the Go test with you.

[Compare the four revisions](https://aryansaini.dev/codetrials/pair/) · [Run the pinned plan](examples/pair/) · [Keep the Go test](examples/pair/weighted_test.go)

Use `codetrials replay-pair` with a trusted checkout and a reviewer-defined observation plan. It records separate outcomes for Git conflicts, failed builds, incomplete evidence and observed differences.

## Would a reviewer need to repeat the same advice?

Transfer a reviewed expectation from a summary to a timer. The timer counts four events but puts only two into the histogram. Switch registries to see how a passing test can hide the gap, then export a pytest regression.

[Replay the rule](https://aryansaini.dev/codetrials/rules/) · [Compare local implementations and minimize a failure](examples/rules/) · [Follow a lost chat result](https://aryansaini.dev/codetrials/rules/#chat)

The examples are simulations informed by public reviews. The CLI can inspect your own reports offline or explicitly run two trusted Python adapters.

## Did the client honor the approval?

A user approves a fictional message. The callback returns Cancel. Trace the decision to the outbox, distinguish retries from duplicate writes and export a reviewed pytest or Vitest regression.

[Open the decision trace](https://aryansaini.dev/codetrials/trace/) · [Compare trusted local drivers](examples/decision-trace/) · [Try an upgrade across a pause](examples/decision-trace/#try-a-pause-across-releases)

```sh
uv run --frozen codetrials decision-trace examples/decision-trace/approval.json
```

The fixture exits 1 at the first changed step. The browser accepts your own redacted observations and optional Stratum origin summary locally.

## What does the second fix change?

Two Sentence Transformers proposals repair the same ranking failure. Ask for mean reciprocal rank alone and they disagree. One requires a second metric. The other returns a score.

[Compare two fixes](https://aryansaini.dev/codetrials/compare/) · [Try your own adapters](examples/compare/) · [Find related proposals](tools/PROPOSALS.md)

Paste your own outcomes in the browser or inspect the source-based example from a checkout.

```sh
uv run --frozen codetrials compare-fixes examples/compare/retrieval.json
```

Search open and closed proposals with the GitHub CLI.

```sh
python tools/find_proposals.py --repo huggingface/sentence-transformers --search InformationRetrievalEvaluator --term ndcg
```

For measured results, run two trusted adapters against the same inputs. CodeTrials can replay an earlier review case that the new tests omit, remove irrelevant fields and export pytest after you select an expectation. The browser runs entirely on your device.

## Did the agent run what you approved?

You approve two uncategorized expenses. After a restart the tool returns four. Find the first changed argument, compare the repair, and keep a local pytest test.

[Try the interactive example](https://aryansaini.dev/agent-check/) · [Wrap an existing test](examples/agent-check/) · [Inspect the pinned SDK runs](benchmarks/agent-check/)

From a trusted checkout with Python 3.12 and uv, run the synthetic failure (exit 1) and repair (exit 0).

```sh
d=examples/agent-check
uv run --frozen codetrials agent-check "$d/expenses.json" --old "$d/preserve.py" --new "$d/drop_null.py"
uv run --frozen codetrials agent-check "$d/expenses.json" --old "$d/drop_null.py" --new "$d/preserve.py"
```

The local SDK comparisons separately reproduce historical strict argument handling in OpenAI Agents and required-field loss in FastMCP. Each pair ran five times per side using local tools. The browser also opens your completed `--json` report locally.

**One rollout decision.** An Agents SDK 0.29.0 worker can finish the sample report. Can 0.28.0 take over a pending approval if you roll back? Keeping strict conversion off allowed both handoffs. Enabling it produced a newer checkpoint that the older worker explicitly refused. [Compare the two runs](benchmarks/agent-check/#when-can-this-app-turn-strict-conversion-back-on).

## Can the old worker finish a new job?

Both workers read the ticket successfully. After a retry, **urgent becomes normal**. The old worker dropped the priority field when saving, so the new one supplied a default.

[Step through the recorded check](https://aryansaini.dev/rollback/) · [Use your own Python adapters](examples/rollback/) · [See the measurements](benchmarks/rollback/)

From a trusted checkout with Python 3.12 and uv, replay this controlled failure. The first command exits 1. The repair exits 0.

```sh
d=examples/rollback
uv run --frozen codetrials rollback "$d/priority.json" --old "$d/old_job.py" --new "$d/new_job.py"
uv run --frozen codetrials rollback "$d/priority.json" --old "$d/preserving_job.py" --new "$d/new_job.py"
```

The checker runs trusted local code and prints the failed path, operation and rule. It can reduce the input and save a private pytest test. [Real SDK examples](examples/rollback/#replay-pinned-releases) check one saved conversation and one persisted result in separate environments.

## Compare coding-agent patches

[Compare two patches](https://aryansaini.dev/demo/codetrials/) · [Reproduce the analysis](benchmarks/official/README.md) · [Test a SQL counterexample](https://aryansaini.dev/break/)

## Which tests should run first?

[Review paired runs across 108 revisions](examples/window/README.md). The original test subsets all passed. Restoring parent implementations exposed 47 reproducible failures. Putting new pytest IDs first caught 44 at a five-test budget, up from two. It displaced seven individual failure signals and cost more worker time. The option stays off by default.

## Would you roll out a selector that caught 83% of changes?

A one-test shortlist caught **55 of 66** seeded changes with a reproducible failure. It caught just **6 of 15** conditional changes. A single 80% cut-off would hide the weaker group.

[Replay the decision on 820 recorded jobs](examples/jobs/rollout.md) or [review your own batches](CLI_REFERENCE.md#review-a-selector-rollout). The offline reviewer counts lost warnings, checks early worker time and can write a Markdown job summary. The evidence covers two Python test subsets and deliberately inserted faults.

## Which early warning did the new shortlist lose?

Two shortlists catch **2 of 3 new failures** each. Both catch shipping. The proposed shortlist catches tax but misses discount. Looking only at the percentage would hide the swap.

```sh
uv run python examples/jobs/review_selectors.py "$(mktemp -d)/quote"
```

This synthetic checkout runs ten pytest jobs. [Compare the two shortlists](CLI_REFERENCE.md#compare-two-shortlists) to inspect each attempt, see where the full runs disagree and set a test budget. The example deliberately exits 1 because it lost the discount warning.

## Did the shortlist catch a new failure?

Two commits each finish with **3 of 5 tests passing**. The early test fails on the candidate. Should it get credit for catching a regression?

```sh
uv run python examples/jobs/paired.py "$(mktemp -d)/cart"
```

This synthetic example runs six real pytest jobs. Quantity already failed on the baseline. The shortlist missed the new discount failure. The refund fix and a snapshot that passed on retry mask a drop from three clean passes to two. The command exits 1 because the regression gate caught the discount failure.

Use [`compare-jobs`](CLI_REFERENCE.md#compare-two-verified-runs) to recheck the raw evidence for both commits offline. It separates failures on new or edited tests from failures on previously passing, unchanged tests.

## Did the suggested tests run on the reviewed commit?

In the [Stratum handoff](examples/jobs/), an early batch finds a broken discount calculation. A separate full run catches a quantity bug that the shortlist misses. CodeTrials preserves both outcomes, including failed attempts that later pass.

Freeze expected pytest IDs, shards and attempts before dispatch. Then [verify each job](CLI_REFERENCE.md#verify-pytest-jobs) against the reviewed commit. Exit 1 flags test outcomes that need attention. Exit 2 means the evidence itself is incomplete or inconsistent.

## Did the patch keep yesterday’s passing tests?

Compare two existing JUnit XML reports without running the patch. The [synthetic checkout example](examples/junit/) goes from 5 to 7 final passes. **Four previously clean passes disappear** when a test fails, another needs a retry, a third skips and a fourth vanishes. Four new passing tests and a fix hide the losses.

```sh
uv run codetrials review-junit examples/junit/before.xml examples/junit/after.xml --fail-on-loss
```

Expect JSON and exit 1. [Compare your own reports](CLI_REFERENCE.md#compare-junit-reports) or omit the gate for a report only.

If both reports drop the same test shard, comparing them to each other misses the gap. [Pin the expected test IDs](CLI_REFERENCE.md#catch-a-test-shard-missing-from-both-reports) with `--manifest` to check both runs independently.

## What did a higher pass count hide?

Across 164 Python repair tasks, switching from the first qualifying candidate to a model-ranked candidate raised full passes from 61 to 67. **Eight tasks improved and two regressed.** One lost pass failed the standard tests. The other passed those tests but returned 49 wrong answers on extra inputs.

The search generated syntax edits and Qwen ranked them. [Study design and frozen results](benchmarks/transfer/external.md) explain exclusions, incomplete evidence and reference disagreements.

### What happened beyond the original tests?

[Extra checks](benchmarks/transfer/external.md) covered **82 passing repairs** and **60,913 extra inputs** with usable references. Three repairs produced all **723 wrong answers**. The comparison excludes 484 inputs with unresolved references.

## When does the headline result reverse?

On 500 SWE-bench Verified issues, the archived Warp and Bloop submissions resolved **355 and 356** respectively. Restrict the comparison to the 494 issues with a decision from both and Bloop gained 23 but lost 25. Three passes on issues missing Warp logs explain the reversal. Pytest, Sphinx and SymPy each lost ground.

[Replay all ten comparisons](benchmarks/agents/PAIRS.md) across five public submissions and twelve repositories. This analysis uses published labels. It runs no submitted patches.

## Which tests added evidence?

In a [20-change historical pilot](examples/test-evidence/), 11 added examples reproduced an assertion failure on the parent and passed after the fix. In a separate mutation check, one added example caught a seeded defect that its existing control missed. Nine changes had no supported mutation.

Use [audit-tests](CLI_REFERENCE.md#attribute-test-behavior) for a trusted standalone Python function. [Matched suite reports](CLI_REFERENCE.md#read-a-matched-trial-report) compare repeated success and estimated cost per distinct verified fix. The [GitHub Action](action/) also compares recorded outcomes without running a model.

## Try it locally

Use Git, uv and Python 3.12 or 3.13.

```sh
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --frozen
uv run codetrials review-pair examples/review/before.json examples/review/after.json --manifest examples/review/manifest.json
uv run codetrials audit-harness benchmarks/official/comparison.json benchmarks/official/controls.csv
```

The first command shows checkout gaining two passes and coupons losing one. The [manifest](CLI_REFERENCE.md#review-a-pair) catches tasks omitted from both runs. Add `--fail-on-repository-loss` to block a net loss in any repository or `--fail-on-regression` to block even one observed pass turning into a failure.

## What happened on real upstream issues?

The second command checks recorded SWE-bench Verified results from five independent agent submissions on the same ten SymPy issues. Each issue has a failing baseline and a passing reference. **43 of 50 patches resolved their issue.** Seven failed a repair check. All 50 outcomes agreed with the published labels.

The audit checks candidate hashes against a separate manifest, reconciles pass counts and rejects missing cells, duplicates and mismatched evaluation environments. This small, selected sample measures evaluator agreement. Running the command reads the records without executing candidate code. Use **Benchmark replay → official** for the containerized replay.

## Run your own suite

```sh
uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

The sample deliberately includes failing agents. Expect a nonzero status. Inspect the results with `uv run codetrials compare latest` and `uv run codetrials timeline latest`. Git worktrees isolate file changes only. Use trusted fixtures or a disposable environment.

[CLI reference](CLI_REFERENCE.md) · [Execution](src/codetrials/commands/execution.py) · [Recorded outcomes](src/codetrials/paired_review.py) · [Contributing](CONTRIBUTING.md) · [Historical experiments](ARCHIVE.md)
