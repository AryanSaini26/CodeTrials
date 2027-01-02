# What changed when both suites passed?

[Compare the runs](https://aryansaini.dev/validation/#codetrials) · [Recorded counts](releases.json) · [Reproduction script](reproduce.py)

All three more-itertools versions passed their own non-skipped tests. Keeping the 10.6.0 suite fixed and replacing the library with 10.8.0 produced two failing subtests inside one parent, `OneTests.test_too_short`. Reversing the experiment produced 24 failing parents. This is a behavior difference across releases. New tests can exercise new APIs and old expectations can change intentionally.

Pytest 9.2.0 includes successful subtests in the suite total but can put several failure markers under one testcase. CodeTrials verifies the declared total against the parent count plus the event count from a separate pytest hook. It checks the uncollapsed failure count first. A parent with two failures counts once. In nine runs all 6,111 parent outcomes matched both junitparser 5.0.3 and a separate pytest hook that recorded outcomes before reading any XML. The hook checks the collection against parent IDs observed by the runner. It uses the node naming conventions of these particular upstream suites.

| Fixed tests | 10.6.0 failures | 10.7.0 failures | 10.8.0 failures |
| --- | ---: | ---: | ---: |
| 10.6.0 | 0 | 1 | 1 |
| 10.7.0 | 1 | 0 | 0 |
| 10.8.0 | 24 | 23 | 0 |

Each cell has one skipped parent. The same tests appear in multiple runs. This comparison measures parser agreement, not independence of the underlying test suite or user adoption.

## Repeat with Python 3.12

Run in a disposable environment. The script executes upstream test and package code from the three pinned Git commits listed in the script. Only use a trusted clone. It prints counts and removes temporary reports. The comparison uses the common stdlib-compatible pytest XML subset exercised here.

```sh
git clone https://github.com/more-itertools/more-itertools.git ../more-itertools
uv run --no-project --python 3.12 --with pytest==9.2.0 --with junitparser==5.0.3 python examples/junit/reproduce.py ../more-itertools
```

For your own two runs, count all `SubtestReport` events, including failed ones, using the hook in the script. Use the default pytest suite name. Never infer the counts by subtracting XML nodes, since missing tests would then look like subtests.

```sh
codetrials review-junit old.xml new.xml --pytest-subtests 12034 12034 --require-same-tests --fail-on-loss --counts-only
```

These example counts apply only to the two runs on the 10.6.0 suite. The CLI still rejects mismatched totals, duplicate test IDs, unsupported marker combinations and nested input in this mode. Keep an independent manifest when the same shard might be absent from both sides. Only parent IDs are compared. Use strict default mode for ordinary reports. Counts-only output omits names from successful JSON reports. Diagnostics on stderr may contain local names.

## Check an upgrade and a rollback together

Run both suites on both code versions in disposable environments. Keep the same runner configuration within each row. Supply the XML files in row order.

| Tests | Old package | New package |
| --- | --- | --- |
| Old | aa.xml (control) | ab.xml (upgrade) |
| New | ba.xml (rollback) | bb.xml (control) |

```sh
uv run --frozen codetrials crossover aa.xml ab.xml ba.xml bb.xml --fail-on-loss
```

Add `--pytest-subtests AA AB BA BB` with four integer event counts when using pytest subtests. The command reads files without running either package. It rejects unstable control runs, controls with no clean passes and changes to test identities within a row. Test names may change between suites. A matching ID does not prove identical test code. Save the revision, runner and suite separately. Collection omissions shared by both columns can escape this check.

A lost clean pass means failure, error, skip or retry-only success. The report breaks these down and counts affected IDs absent from the other suite. Failures on previously skipped tests are visible separately. Exit 1 signals a lost pass with the flag enabled. Exit 2 signals invalid evidence. With `--counts-only`, JSON omits findings and report or manifest validation errors identify only the failing stage. Rerun locally without the flag for details. This does not hide command arguments from shell logs.

The [live comparison](https://aryansaini.dev/validation/#codetrials) accepts that JSON. If you run it on your own project, [report an unexpected or useful result](https://github.com/AryanSaini26/CodeTrials/issues/new?template=reproduction.md) with aggregate counts only. Include a public run link if available.
