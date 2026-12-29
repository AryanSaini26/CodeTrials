# Does the second fix need the first?

[Explore the measurements](https://aryansaini.dev/codetrials/pair/) or put [weighted_test.go](weighted_test.go) in the `ddsketch/` directory of a trusted sketches-go checkout. This one file runs independently of CodeTrials.

```sh
go test ./ddsketch -run '^TestWeightedRoundTrip$' -count=1
```

The sketch starts with −3 counted twice, 0 counted half a time and 7 counted once. Scale each value by −2 while changing the mapping from 1% to 2% accuracy. The total should stay at 3.5. The negative, zero and positive buckets should hold 1, 0.5 and 2. Encode the exact sketch and read it as a plain one.

| Revision | Exact summary | Stored weight | Plain reader | Correct inputs |
| --- | ---: | ---: | ---: | ---: |
| [Base](https://github.com/DataDog/sketches-go/commit/5e1fce3d0df8ec9e77918c9a2c43c5c3936fbc0e) | 3.5 | 0.5 | Decode error | 2/12 |
| [#105](https://github.com/DataDog/sketches-go/commit/be6500702aafdc91b14ec1477335dafbb4032b03) | 3.5 | 0.5 | 0.5 | 6/12 |
| [#106](https://github.com/DataDog/sketches-go/commit/6cbc7481cdcd11a0fd025be3867fd53d3c8a8361) | 3.5 | 3.5 | Decode error | 4/12 |
| Both | 3.5 | 3.5 | 3.5 | 12/12 |

The three measurements in each row describe the −2 / 0.5 input. The last column covers scale factors −2, 0, 1 and 2 crossed with zero weights 0.5, 1 and π. Each input repeated three times with the same result. We compared the totals and each sign bucket with absolute tolerance 1e−12. The four inputs with scale −2 or 0 and weight 0.5 or 1 required both changes.

[The decoding fix](https://github.com/DataDog/sketches-go/pull/105) reads a variable-length count correctly, even if the underlying distribution already lost weight. [The scaling fix](https://github.com/DataDog/sketches-go/pull/106) preserves that distribution, but the reader can still fail. A successful decode alone misses the first problem.

## Reproduce the comparison

We measured disposable copies of the base with the published patches applied separately and together on Linux x86-64, Go 1.26.12. We also replayed local branches reconstructed from these source files and checked every observation against the original runs. The [browser data](../../frontend/public/pair/data.js) contains the four implementation file hashes and one copy of each stable result. The [plan](plan.json) pins the upstream commit IDs and SHA-256 of both injected test files.

Start from a **trusted local clone** of sketches-go with both PR commits available. The following optional fetch reads the two PR refs into local tracking refs. Check that their IDs match the plan before running anything. If a PR has moved, use a clone retaining the pinned objects. The tool never fetches a missing commit for you.

```sh
git -C ../sketches-go fetch origin \
  refs/pull/105/head:refs/remotes/origin/review-105 \
  refs/pull/106/head:refs/remotes/origin/review-106
git -C ../sketches-go rev-parse origin/review-105 origin/review-106
git -C ../sketches-go merge-base origin/review-105 origin/review-106
```

From the CodeTrials root, use Git 2.38+, Go compatible with the checkout and Python 3.12 or 3.13. Review the Go sources, dependencies, commands and both probes. **The build and observation commands run unsandboxed.** For an offline run, populate the Go module cache first and set `GOPROXY=off`. The runner disables Go workspace discovery and automatic Go toolchain selection.

```sh
uv run --frozen codetrials replay-pair examples/pair/plan.json \
  --repo ../sketches-go --out .codetrials/sketch-review --trust-local-code
```

The output directory must be new. Share `review.md` after checking the case names. Keep `report.json` private if inputs, observed values or command arguments are sensitive. It includes the complete plan, its normalized SHA-256, the four Git tree IDs and each complete observation set. The browser offers the standalone Go test and a Markdown note for whichever input you select.

## Define your own obligation

Choose an operation whose output feeds the next step. In this example the exact summary, stored distribution and plain reader can disagree. Inspect the first divergent step and the later results before concluding that changes depend on one another.

1. Set `base`, `a` and `b` to distinct full commit IDs in a `codetrials.pair.v1` plan. The base must be the unique Git merge base. CodeTrials creates a temporary shared clone and uses `git merge-tree --write-tree` for the fourth tree. Each revision gets a fresh directory containing tracked files, without the source checkout's dirty files, Git metadata or initialized submodules.
2. List any helper files in `files`. Each `file` is a leaf name beside the plan. Supply its `sha256` and a new `target` path inside an existing directory in each tree. Set `build` to an argument array or `null`. Set `run` to an argument array. The commands run directly from each exported root. A build runs once per revision, then observations repeat in fresh processes in that same directory. Keep probes deterministic and reset mutable state.
3. Give each of 1–256 distinct inputs an `id`, a nonempty `inputs` object and an ordered `steps` list of expected operations and values. Names use letters, digits, underscores, dots or hyphens and start with a letter or digit. Values can be numbers, booleans, strings or flat lists of these. Use 1–10 repeats and a nonnegative absolute tolerance. Numeric tolerance applies to observations only. Booleans are distinct from numbers.
4. Print one tagged JSON object per input to standard output, using the same shape as the expected case. For example, the decoder patch alone produced this observation.

```text
CODETRIALS {"id":"scale-2-half","inputs":{"scale":-2,"zero":0.5},"steps":[{"operation":"summary","value":3.5},{"operation":"stored","value":0.5},{"operation":"plain","value":[0.5,0,0.5,0]}]}
```

The accompanying [observation test](observations_test.go) emits a list containing the total followed by negative, zero and positive weights, or a reader error string. The collector exits successfully when it captured an outcome, even a wrong one. CodeTrials compares that outcome to the reviewed plan. Use the standalone test to enforce the same expectation in Go.

## Interpret the result

| Result | Meaning |
| --- | --- |
| `passed` | All operations matched on all distinct inputs. |
| `mismatch` | Complete, stable observations violated at least one expectation. |
| `conflict` | Git could not merge the revisions cleanly. The three other trees still run. |
| `build_failed` | The build command returned a nonzero exit code. |
| `incomplete` | Missing or inconsistent observations, timeout, failed collector or unavailable probe. |

Each plan, probe and command output is limited to 256 KiB. Missing, duplicated, out-of-order or inconsistent evidence never counts as a pass. Use a new output directory for each run. Exit 2 signals setup or evidence problems. With four complete comparisons, exit 1 means the merged tree failed and exit 0 means it passed. Conclusions apply only to the selected inputs.
