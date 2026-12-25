# What happened to the twelve inconclusive repairs?

Two references disagreed, failed, or timed out on 475 inputs across twelve passing patches. The original audit still reports 67 passes, three failures and twelve incomplete tasks. This separate evaluation freezes those twelve patch hashes and applies explicit alternative contracts. It never reselects a patch.

| Task | Original gap | Follow-up | New checks |
| --- | --- | --- | ---: |
| 22 · integer filter | Boolean values in an integer list | Abstained on 166 cases because Python treats bool as an int subclass | 36 |
| 39 · Fibonacci primes | Input outside the ten-value control | One abstention | 10 |
| 44 · base conversion | Representation of zero | Eight mismatches when zero must print as 0 | 640 |
| 49 · modular powers | Zero exponent and modulus one | One mismatch against Python pow | 680 |
| 55 · Fibonacci | Recursive solution exceeded time limits | 19 timeouts against a linear reference | 26 |
| 76 · simple powers | Nonpositive domain | Three abstentions | 512 |
| 95 · dictionary keys | Case and key serialization | 36 mismatches with a uniform-key rule and ten abstentions | 25 |
| 111 · letter frequency | Repeated spaces | 42 matches against a token counter | 256 |
| 114 · minimum subarray | Reference disagreement | One match against a prefix-sum check | 625 |
| 125 · word split | Empty comma fields | Two abstentions. A separate whitespace check also exposed a mismatch | 7 |
| 147 · triple counts | Reference disagreement | Two matches using residue counts | 49 |
| 150 · choose by primality | Non-prime boundary cases | 184 mismatches under the usual definition | 204 |

**Original gaps.** The additional contracts scored 274 of 475 inputs, with 45 matches and 229 mismatches. Another 19 timed out and 182 remained ambiguous or outside the specified domain. Tasks 111, 114 and 147 matched every previously disputed input under these rules. Cases with ambiguous wording or data types remain unresolved.

**Independent input generation.** The same patch versions matched 3,057 of 3,070 checks from bounded grids and edge examples. Thirteen differences occurred in four tasks. This suite was designed after seeing the tasks. Its purpose is to diagnose failures, not estimate general repair accuracy. Some values can overlap the earlier data. These are additional calls, not a count of unique new inputs.

[Per-task counts and first differing indices](gap-results.json) · [Rules and cases](review_gaps.py) · [Benchmark replay → review-gaps](../../.github/workflows/benchmark-replay.yml) · [Original execution](https://github.com/AryanSaini26/CodeTrials/actions/runs/50735302563)
