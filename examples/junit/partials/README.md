# Three JUnit counting cases

The java-junit column records dorny/test-reporter at 41e9d36. CodeTrials requires named rows to compare identities. These are synthetic fixtures.

| File | Declared | Visible rows | java-junit | CodeTrials |
| --- | --- | --- | --- | --- |
| partial.xml | 3 tests, 1 failure | 1 failure | 1 failed | Invalid totals |
| conflict.xml | 1 test, 1 failure | 1 pass | 1 passed, success | Invalid totals |
| nested.xml | Parent totals include the child | 1 pass, 1 failure | 2 total, 1 failed | 2 total, 1 failed |

The second case rules out checking just the total number of testcases. The third shows why summing ancestor and descendant totals double counts. For a partial report, two missing details cannot identify which tests passed.

From the CodeTrials root, run `PYTHONPATH=src python3.12 -S examples/junit/partials/check.py`. Run `node examples/junit/partials/reporter.mjs /path/to/test-reporter` against a checkout built with `npm ci --ignore-scripts` and `npm run build`. The [public workflow](../../../.github/workflows/junit-totals.yml) pins the exact revision.
