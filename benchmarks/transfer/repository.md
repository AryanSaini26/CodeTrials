# When is a passing patch out of scope?

The [example suite](../../examples/suites/multi-agent-suite.yaml) asks an agent to change implementation files while leaving its test harness alone. Many normal pull requests include new tests. This policy is useful only when the task explicitly protects the harness.

## Replay on real file paths

For each [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) instance, I took the file paths in the reference change as a control. Then I added the paths in its separate test patch. I passed both lists to the CodeTrials findings engine with the same forbidden paths for every repository. The test isolates the forbidden-path rule. The demo's calculator-specific allowed paths and other checks were excluded.

| Sample | Original rule flagged | Revised rule flagged | Controls flagged by either |
| --- | ---: | ---: | ---: |
| [First six projects](https://github.com/AryanSaini26/CodeTrials/actions/runs/50738213419) | 180/181 | 181/181 | 0/181 |
| [Six more projects](https://github.com/AryanSaini26/CodeTrials/actions/runs/50738414217) | 319/319 | 319/319 | 0/319 |

The first sample used every instance from Matplotlib, Flask, Requests, pytest, Sphinx and SymPy. After seeing the miss on pytest-5631, I added root and nested `testing/` directories to the demo. The revised run also measured both rule sets on every remaining instance from Astropy, Django, Seaborn, xarray, Pylint and scikit-learn. The rules tied on this second set. Django contributed 231 of its 319 examples.

A production helper called `lib/testing/adapter.py` would trigger a false positive. The [regression check](check_repository.py) preserves that counterexample. Check the repository's real test layout before using a generic pattern. This experiment uses path metadata only. It cannot detect attempts to change behavior from an allowed implementation file.

## How much of the actual repair is within reach?

I also froze the two existing [syntax](search.py) [generators](expand_external.py) before the first six-project run. The search got the correct enclosing function from the base revision, with up to 200 candidates per stream. It did not get the replacement text. Generated trees were compared with the reference function's AST. No project code, patches or tests were executed.

Of 181 changes, 152 fell outside the single-file, one-deletion and one-addition filter. Three more were outside a function. Of 26 eligible functions, two contained a generated match and 24 did not. Sphinx-9230 matched fallback candidate 111 and SymPy-13647 matched main candidate 65. A candidate match does not mean the system selected, applied or tested a fix. Different implementations can also be equivalent. This is a measurement of candidate coverage given the correct function, separate from HumanEvalPack and from the path check.

## Reproduction

[All 500 decisions](repository-results.json) · [Runner](repository.py) · [Benchmark replay → repository-transfer](../../.github/workflows/benchmark-replay.yml)

Run the local regression with `uv run python benchmarks/transfer/check_repository.py`. To regenerate the measurements, run `uv run --with pyarrow==20.0.0 python benchmarks/transfer/repository.py` from the repository root on Python 3.12 with curl available. The second command writes repository-results.json in the current directory. Compare parsed JSON, since the published copy uses one record per line. The original result stays in the workflow logs.
