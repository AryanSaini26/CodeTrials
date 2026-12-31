# What changed when both suites passed?

[Compare the runs](https://aryansaini.dev/validation/#codetrials) · [Recorded counts](releases.json) · [Reproduction script](reproduce.py)

Both more-itertools versions passed their own non-skipped tests. Keeping the 10.6.0 suite fixed and replacing the library with 10.8.0 produced two failing subtests inside one parent, `OneTests.test_too_short`. Reversing the experiment produced 24 failing parents. This is a behavior difference across releases. New tests can exercise new APIs and old expectations can change intentionally.

Pytest 9.2.0 includes successful subtests in the suite total but can put several failure markers under one testcase. CodeTrials verifies the declared total against the parent count plus the event count from a separate pytest hook. It checks the uncollapsed failure count first. A parent with two failures counts once. In four runs all 2,732 parent outcomes matched junitparser 5.0.3 by classname and name. The same tests appear in multiple runs. This comparison measures parser agreement, not independence of the underlying test suite or user adoption.

## Repeat with Python 3.12

Run in a disposable environment. The script executes upstream test and package code from the two pinned Git commits listed in the script. Only use a trusted clone. It prints counts and removes temporary reports. The comparison uses the common stdlib-compatible pytest XML subset exercised here.

```sh
git clone https://github.com/more-itertools/more-itertools.git ../more-itertools
uv run --no-project --python 3.12 --with pytest==9.2.0 --with junitparser==5.0.3 python examples/junit/reproduce.py ../more-itertools
```

For your own two runs, count all `SubtestReport` events, including failed ones, using the hook in the script. Use the default pytest suite name. Never infer the counts by subtracting XML nodes, since missing tests would then look like subtests.

```sh
codetrials review-junit old.xml new.xml --pytest-subtests 12034 12034 --require-same-tests --fail-on-loss --counts-only
```

These example counts apply only to the two runs on the 10.6.0 suite. The CLI still rejects mismatched totals, duplicate test IDs, unsupported marker combinations and nested input in this mode. Keep an independent manifest when the same shard might be absent from both sides. Only parent IDs are compared. Use strict default mode for ordinary reports. Counts-only output omits names from successful JSON reports. Diagnostics on stderr may contain local names.
